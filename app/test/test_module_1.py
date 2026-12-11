import os
import sys
import tempfile
import unittest

# Test dosyası doğrudan çalıştırıldığında proje kökünü import yoluna ekler
PROJE_KOKU = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from app.modules.module_1 import (
    DuplicateGameError,
    GameBase,
    GameCatalogService,
    GameNotFoundError,
    GameNotPlayableError,
    GameValidationError,
    InvalidStatusTransitionError,
    Module1Gateway,
    MultiplayerGame,
    Repo,
    SinglePlayerGame,
    VirtualRealityGame,
)


class TestGameModels(unittest.TestCase):
    # Her test öncesinde ortak ID sözlüğünü temizler
    def setUp(self) -> None:
        Repo.oyunlar.clear()

    # Her test sonrasında ortak ID sözlüğünü temizler
    def tearDown(self) -> None:
        Repo.oyunlar.clear()

    # Soyut GameBase sınıfından doğrudan nesne üretilemediğini doğrular
    def test_game_base_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            GameBase("Soyut Oyun", "RPG", "12+")

    # Tek oyunculu oyun oluşturma, bölüm doğrulama ve sözlük dönüşümlerini test eder
    def test_single_player_creation_and_methods(self) -> None:
        game = SinglePlayerGame("Level Devil", "Adventure", "12+", 240, has_offline_save=True)
        self.assertEqual(len(game.game_id), 6)
        self.assertEqual(game.get_game_type(), "Single Player")
        self.assertEqual(game.chapter_count, 240)
        self.assertTrue(game.has_offline_save)
        self.assertTrue(game.is_valid_chapter(1))
        self.assertTrue(game.is_valid_chapter(150))
        self.assertFalse(game.is_valid_chapter(250))
        reqs = game.get_system_requirements()
        self.assertIsInstance(reqs, dict)
        self.assertFalse(reqs["requires_headset"])
        data = game.to_dict()
        restored = SinglePlayerGame.from_dict(data)
        self.assertEqual(restored.title, game.title)
        self.assertEqual(restored.chapter_count, 240)

    # Çok oyunculu ve VR sınıflarının polimorfik metotlarını test eder
    def test_multiplayer_and_vr_polymorphism(self) -> None:
        mp = MultiplayerGame("Counter Strike 2", "FPS", "18+", 10, 5)
        vr = VirtualRealityGame("Siber Uzay", "Action", "12+", "Meta Quest 3")
        self.assertEqual(mp.get_game_type(), "Multiplayer")
        self.assertEqual(vr.get_game_type(), "Virtual Reality")
        self.assertIn("Counter Strike 2", mp.get_summary())
        self.assertIn("Meta Quest 3", vr.get_summary())
        self.assertIsInstance(mp.get_system_requirements(), dict)
        self.assertIsInstance(vr.get_system_requirements(), dict)

    # Hatalı alan değerlerinin GameValidationError fırlattığını doğrular
    def test_invalid_inputs_raise_validation_error(self) -> None:
        with self.assertRaises(GameValidationError):
            SinglePlayerGame("", "RPG", "12+", 5)
        with self.assertRaises(GameValidationError):
            SinglePlayerGame("Geçerli Ad", "RPG", "99+", 5)
        with self.assertRaises(GameValidationError):
            SinglePlayerGame("Geçerli Ad", "RPG", "12+", 0)
        with self.assertRaises(GameValidationError):
            SinglePlayerGame("Geçerli Ad", "RPG", "12+", 5, has_offline_save="evet")

    # Durum geçiş kurallarını ve oynanma sayacı kontrollerini test eder
    def test_status_transitions_and_play_count(self) -> None:
        game = SinglePlayerGame("Hikaye Oyunu", "Adventure", "12+", 8)
        self.assertEqual(game.status, "draft")
        self.assertFalse(game.is_playable())
        with self.assertRaises(GameNotPlayableError):
            game.increment_play_count(1)
        game.change_status("published")
        self.assertTrue(game.is_playable())
        game.increment_play_count(3)
        self.assertEqual(game.play_count, 3)
        game.change_status("maintenance")
        self.assertFalse(game.is_playable())
        game.change_status("removed")
        with self.assertRaises(InvalidStatusTransitionError):
            game.change_status("published")

    # Yaş etiketi erişim kontrollerini test eder
    def test_age_accessibility(self) -> None:
        game = SinglePlayerGame("Yetişkin RPG", "RPG", "16+", 10)
        self.assertFalse(game.is_accessible_for_age(15))
        self.assertTrue(game.is_accessible_for_age(16))
        self.assertTrue(game.is_accessible_for_age(21))


class TestRepo(unittest.TestCase):
    # Her test için temiz depo ve örnek oyunlar hazırlar
    def setUp(self) -> None:
        Repo.oyunlar.clear()
        self.repo = Repo()
        self.sp = SinglePlayerGame("Test SP", "RPG", "16+", 12)
        self.mp = MultiplayerGame("Test MP", "FPS", "18+", 10, 5)
        self.vr = VirtualRealityGame("Test VR", "Action", "12+", "Meta Quest 3")

    # Test sonrası ortak ID sözlüğünü temizler
    def tearDown(self) -> None:
        Repo.oyunlar.clear()

    # Ekleme, bulma, varlık kontrolü ve uzunluk işlemlerini test eder
    def test_add_get_find_and_contains(self) -> None:
        self.repo.add(self.sp)
        self.assertEqual(len(self.repo), 1)
        self.assertEqual(self.repo.count(), 1)
        self.assertTrue(self.repo.exists(self.sp.game_id))
        self.assertIn(self.sp.game_id, self.repo)
        self.assertEqual(self.repo.get_by_id(self.sp.game_id).title, "Test SP")
        self.assertIsNone(self.repo.find_by_id("000000"))

    # Yinelenen kayıt ve bulunamayan ID hatalarını doğrular
    def test_duplicate_and_not_found_errors(self) -> None:
        self.repo.add(self.sp)
        with self.assertRaises(DuplicateGameError):
            self.repo.add(self.sp)
        with self.assertRaises(GameNotFoundError):
            self.repo.get_by_id("999999")
        with self.assertRaises(GameNotFoundError):
            self.repo.delete("999999")
        with self.assertRaises(GameValidationError):
            self.repo.add("gecersiz_nesne")

    # Güncelleme, silme ve depoyu temizleme işlemlerini test eder
    def test_update_delete_and_clear(self) -> None:
        self.repo.add(self.sp)
        self.repo.add(self.mp)
        self.sp.title = "Güncel SP"
        self.repo.update(self.sp)
        self.assertEqual(Repo.id_ile_isim_getir(self.sp.game_id), "Güncel SP")
        deleted = self.repo.delete(self.sp.game_id)
        self.assertEqual(deleted.game_id, self.sp.game_id)
        self.assertFalse(self.repo.exists(self.sp.game_id))
        self.repo.clear()
        self.assertEqual(self.repo.count(), 0)

    # Filtreleme, başlık araması ve en çok oynananlar sıralamasını test eder
    def test_filters_search_and_most_played(self) -> None:
        self.sp.change_status("published")
        self.mp.change_status("published")
        self.sp.increment_play_count(2)
        self.mp.increment_play_count(9)
        self.repo.add(self.sp)
        self.repo.add(self.mp)
        self.repo.add(self.vr)
        self.assertEqual(len(self.repo.filter_by_genre("rpg")), 1)
        self.assertEqual(len(self.repo.filter_by_status("published")), 2)
        self.assertEqual(len(self.repo.filter_by_game_type("virtual reality")), 1)
        self.assertEqual(len(self.repo.filter_by_tier("18+")), 1)
        self.assertEqual(len(self.repo.filter_accessible_for_age(16)), 2)
        self.assertEqual(len(self.repo.get_playable_games()), 2)
        self.assertEqual(len(self.repo.search_by_title("mp")), 1)
        self.assertEqual(self.repo.get_most_played(1)[0].title, "Test MP")

    # JSON dışa aktarma ve geri yükleme bütünlüğünü test eder
    def test_json_save_and_load(self) -> None:
        self.sp.change_status("published")
        self.sp.increment_play_count(4)
        self.repo.add(self.sp)
        self.repo.add(self.mp)
        self.repo.add(self.vr)
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = os.path.join(tmp_dir, "katalog.json")
            self.repo.save_to_json(file_path)
            loaded_repo = Repo()
            loaded_count = loaded_repo.load_from_json(file_path)
            self.assertEqual(loaded_count, 3)
            self.assertEqual(loaded_repo.count(), 3)
            loaded_sp = loaded_repo.get_by_id(self.sp.game_id)
            self.assertIsInstance(loaded_sp, SinglePlayerGame)
            self.assertEqual(loaded_sp.play_count, 4)
            self.assertEqual(loaded_sp.status, "published")


class TestGameCatalogService(unittest.TestCase):
    # Her test için temiz bir katalog servisi başlatır
    def setUp(self) -> None:
        Repo.oyunlar.clear()
        self.service = GameCatalogService()

    # Test sonrası ortak ID sözlüğünü temizler
    def tearDown(self) -> None:
        Repo.oyunlar.clear()

    # Servis üzerinden tüm oyun türlerinin üretimini ve sözlük kaydını test eder
    def test_create_games_and_register_from_dict(self) -> None:
        g1 = self.service.create_single_player_game("SP Oyun", "RPG", "16+", 10)
        g2 = self.service.create_multiplayer_game("MP Oyun", "FPS", "18+", 10, 5)
        g3 = self.service.create_vr_game("VR Oyun", "Action", "12+", "Meta Quest 3")
        g4 = self.service.register_from_dict(
            {
                "game_type": "Single Player",
                "title": "Sözlük Oyunu",
                "genre": "Puzzle",
                "min_tier": "7+",
                "chapter_count": 6,
            }
        )
        self.assertEqual(len(self.service.list_all_games()), 4)
        self.assertEqual(self.service.get_game(g1.game_id).title, "SP Oyun")
        self.assertEqual(self.service.get_game(g2.game_id).get_game_type(), "Multiplayer")
        self.assertEqual(self.service.get_game(g3.game_id).get_game_type(), "Virtual Reality")
        self.assertEqual(g4.title, "Sözlük Oyunu")

    # Oyun bilgisi güncelleme ve silme işlemlerini test eder
    def test_update_and_delete_game(self) -> None:
        game = self.service.create_single_player_game("Eski Ad", "RPG", "12+", 8)
        updated = self.service.update_game_info(game.game_id, title="Yeni Ad", min_tier="16+")
        self.assertEqual(updated.title, "Yeni Ad")
        self.assertEqual(updated.min_tier, "16+")
        with self.assertRaises(GameValidationError):
            self.service.update_game_info(game.game_id)
        self.service.delete_game(game.game_id)
        self.assertIsNone(self.service.find_game(game.game_id))

    # Yayın durumu değişimlerini ve toplu taslak yayınlamayı test eder
    def test_status_methods_and_bulk_publish(self) -> None:
        g1 = self.service.create_single_player_game("Taslak 1", "RPG", "12+", 5)
        g2 = self.service.create_vr_game("Taslak 2", "Action", "12+", "Meta Quest 3")
        published = self.service.bulk_publish_drafts()
        self.assertEqual(len(published), 2)
        self.service.put_game_in_maintenance(g1.game_id)
        self.assertEqual(self.service.get_game(g1.game_id).status, "maintenance")
        self.service.mark_game_removed(g2.game_id)
        self.assertEqual(self.service.get_game(g2.game_id).status, "removed")

    # Oturum uygunluğu denetimini ve oynanma sayacı kaydını test eder
    def test_session_eligibility_and_record_play(self) -> None:
        game = self.service.create_single_player_game("Korku Evi", "Horror", "18+", 7)
        draft_check = self.service.check_session_eligibility(game.game_id, 20)
        self.assertFalse(draft_check["eligible"])
        self.service.publish_game(game.game_id)
        underage_check = self.service.check_session_eligibility(game.game_id, 15)
        self.assertFalse(underage_check["eligible"])
        valid_check = self.service.check_session_eligibility(game.game_id, 20)
        self.assertTrue(valid_check["eligible"])
        self.assertIn("requirements", valid_check)
        plays = self.service.record_game_play(game.game_id, 5)
        self.assertEqual(plays, 5)

    # Hikâye bölümü doğrulamasını ve tür sınırlamasını test eder
    def test_validate_story_chapter(self) -> None:
        sp = self.service.create_single_player_game("Destan", "RPG", "12+", 6)
        mp = self.service.create_multiplayer_game("Takım FPS", "FPS", "16+", 10, 5)
        self.assertTrue(self.service.validate_story_chapter(sp.game_id, 4))
        self.assertFalse(self.service.validate_story_chapter(sp.game_id, 9))
        with self.assertRaises(GameValidationError):
            self.service.validate_story_chapter(mp.game_id, 1)

    # Çoklu filtreleme ve katalog özeti raporlamasını test eder
    def test_multi_filter_and_catalog_summary(self) -> None:
        g1 = self.service.create_single_player_game("Oyun 1", "RPG", "16+", 10)
        g2 = self.service.create_multiplayer_game("Oyun 2", "FPS", "18+", 10, 5)
        self.service.create_vr_game("Oyun 3", "Action", "12+", "Meta Quest 3")
        self.service.publish_game(g1.game_id)
        self.service.publish_game(g2.game_id)
        self.service.record_game_play(g2.game_id, 3)
        filtered = self.service.filter_games(genre="RPG", user_age=18, only_playable=True)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].game_id, g1.game_id)
        summary = self.service.get_catalog_summary()
        self.assertEqual(summary["total_games"], 3)
        self.assertEqual(summary["playable_games"], 2)
        self.assertEqual(summary["total_plays"], 3)

    # Servis üzerinden JSON dışa ve içe aktarımını test eder
    def test_export_and_import_catalog(self) -> None:
        self.service.create_single_player_game("Aktarım SP", "RPG", "12+", 8)
        self.service.create_multiplayer_game("Aktarım MP", "FPS", "18+", 10, 5)
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = os.path.join(tmp_dir, "servis_katalog.json")
            self.service.export_catalog(file_path)
            new_service = GameCatalogService()
            count = new_service.import_catalog(file_path)
            self.assertEqual(count, 2)
            self.assertEqual(len(new_service.list_all_games()), 2)
class TestModule1Gateway(unittest.TestCase):
    # Her test için temiz servis, örnek oyunlar ve entegrasyon köprüsü hazırlar
    def setUp(self) -> None:
        Repo.oyunlar.clear()
        self.service = GameCatalogService()
        self.sp = self.service.create_single_player_game("Minecraft", "Survival", "12+", 12)
        self.mp = self.service.create_multiplayer_game("Counter Strike 2", "FPS", "16+", 10, 5)
        self.service.publish_game(self.sp.game_id)
        self.gateway = Module1Gateway(self.service)

    # Test sonrası ortak ID sözlüğünü temizler
    def tearDown(self) -> None:
        Repo.oyunlar.clear()

    # Ortak ID listesi, oynanabilir oyunlar, varlık kontrolü ve anlık görüntüyü test eder
    def test_gateway_lookup_and_snapshot(self) -> None:
        ids = self.gateway.get_registered_ids()
        self.assertIn(self.sp.game_id, ids)
        self.assertEqual(self.gateway.get_playable_game_ids(), [self.sp.game_id])
        self.assertTrue(self.gateway.game_exists(self.sp.game_id))
        self.assertFalse(self.gateway.game_exists("000000"))
        self.assertFalse(self.gateway.game_exists(""))
        snapshot = self.gateway.get_game_snapshot(self.sp.game_id)
        self.assertEqual(snapshot["title"], "Minecraft")
        self.assertIsInstance(self.gateway.get_stream_requirements(self.sp.game_id), dict)

    # Modül 2 oturum uygunluk kontrolünün hata fırlatmadan yanıt döndürdüğünü test eder
    def test_can_start_session_safe_responses(self) -> None:
        ok_resp = self.gateway.can_start_session(self.sp.game_id, 15)
        self.assertTrue(ok_resp["eligible"])
        age_resp = self.gateway.can_start_session(self.sp.game_id, 10)
        self.assertFalse(age_resp["eligible"])
        draft_resp = self.gateway.can_start_session(self.mp.game_id, 20)
        self.assertFalse(draft_resp["eligible"])
        missing_resp = self.gateway.can_start_session("000000", 20)
        self.assertFalse(missing_resp["eligible"])
        self.assertEqual(missing_resp["requirements"], {})

    # Modül 2 oturum başlangıcı bildiriminde oynanma sayacı artışını ve hata korumasını test eder
    def test_notify_session_started(self) -> None:
        ok_resp = self.gateway.notify_session_started(self.sp.game_id)
        self.assertTrue(ok_resp["recorded"])
        self.assertEqual(ok_resp["play_count"], 1)
        draft_resp = self.gateway.notify_session_started(self.mp.game_id)
        self.assertFalse(draft_resp["recorded"])
        missing_resp = self.gateway.notify_session_started("000000")
        self.assertFalse(missing_resp["recorded"])

    # Modül 4 başarım ve hikâye bölümü doğrulama senaryolarını test eder
    def test_verify_achievement_context(self) -> None:
        self.assertTrue(self.gateway.verify_achievement_context(self.sp.game_id)["valid"])
        self.assertTrue(self.gateway.verify_achievement_context(self.sp.game_id, 6)["valid"])
        self.assertFalse(self.gateway.verify_achievement_context(self.sp.game_id, 99)["valid"])
        self.assertFalse(self.gateway.verify_achievement_context(self.mp.game_id, 1)["valid"])
        missing = self.gateway.verify_achievement_context("000000")
        self.assertFalse(missing["valid"])
        self.assertIsNone(missing["game_type"])


if __name__ == "__main__":
    unittest.main()