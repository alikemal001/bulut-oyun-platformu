import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
from pathlib import Path

# Test dosyası doğrudan çalıştırıldığında proje kökünü import yoluna ekler
PROJE_KOKU = str(Path(__file__).resolve().parents[2])
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from app.main import run_integration
from app.modules.module_4 import (
    AchievementBase,
    AchievementLeaderboard,
    AchievementProgress,
    AchievementRepository,
    AchievementService,
    CollectionAchievement,
    EventAchievement,
    JsonRepositoryBase,
    PlayerAchievementRepository,
    SecretAchievement,
    SkillAchievement,
    SocialAchievement,
    SocialAchievementService,
    StoryAchievement,
    StreakAchievement,
)
from app.modules.module_4.demo import run_demo


# Duck-typing ve sinir durum testleri icin minimum basarim taklit sinifi
class _MinimalDuckAchievement:
    # Taklit basarimi temel ozelliklerle baslatir
    def __init__(self, achievement_id: str, player_id: str, game_id: str, points: int, target: int) -> None:
        self.achievement_id = achievement_id
        self.player_id = player_id
        self.game_id = game_id
        self.points = points
        self.target = target
        self.status = "locked"

    # Hedef sayiya ulasilip ulasilmadigini kontrol eder
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        return progress_value >= self.target


# Basarim olusturma, kapsulleme, statik/sinif metotlari ve yasam dongusu testleri
class TestBasarimOlusturmaVeTemelSinif(unittest.TestCase):
    # Kimlik alanlarinin bosluk temizligi ve int->str donusumunu dogrular
    def test_basarim_olusturma_ve_kimlik_normalizasyonu(self):
        item = StoryAchievement("  100001 ", 101, " game_2 ", 50, target_chapter=3)
        self.assertEqual(item.achievement_id, "100001")
        self.assertEqual(item.player_id, "101")
        self.assertEqual(item.game_id, "game_2")
        self.assertEqual(item.points, 50)
        self.assertEqual(item.status, "locked")
        self.assertEqual(item.get_awarded_points(), 50)
        self.assertFalse(item.is_unlocked())

    # Gecersiz kimlik tiplerinin ValueError firlattigini dogrular
    def test_gecersiz_kimlikler_hata_verir(self):
        for bad in (None, "", "   ", True, False, 1.5, [], {}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    StoryAchievement(bad, "p1", "g1", 10, 1)
                with self.assertRaises(ValueError):
                    StoryAchievement("100001", bad, "g1", 10, 1)
                with self.assertRaises(ValueError):
                    StoryAchievement("100001", "p1", bad, 10, 1)

    # Puan ve durum setter dogrulamalarini sinir degerlerle test eder
    def test_puan_ve_durum_setter_dogrulama(self):
        item = StoryAchievement("100001", "p1", "g1", 0, 1)
        self.assertEqual(item.points, 0)
        item.points = 25
        self.assertEqual(item.points, 25)
        for bad_points in (-1, -100, True, False, "10", 2.5, None):
            with self.subTest(bad_points=bad_points):
                with self.assertRaises(ValueError):
                    item.points = bad_points
        for valid_status in ("locked", "in_progress", "unlocked", "revoked"):
            item.status = valid_status
            self.assertEqual(item.status, valid_status)
        for bad_status in ("pending", "UNLOCKED", "", None, 1, True):
            with self.subTest(bad_status=bad_status):
                with self.assertRaises(ValueError):
                    item.status = bad_status

    # Esitlik, puan birlestirme, allowed_statuses ve ABC kisitlarini test eder
    def test_esitlik_ve_sinif_statik_metotlari(self):
        a = StoryAchievement("100001", "p1", "g1", 10, 1)
        b = SkillAchievement("100001", "p1", "g1", 99, 5)
        c = StoryAchievement("100001", "p2", "g1", 10, 1)
        d = StoryAchievement("100001", "p1", "g2", 10, 1)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertNotEqual(a, d)
        self.assertNotEqual(a, "gecersiz")
        self.assertEqual(AchievementBase.combine_points(10, 20), 30)
        self.assertEqual(AchievementBase.combine_points(-10, 15), 15)
        self.assertEqual(AchievementBase.combine_points(-3, -7), 0)
        for bad in ((True, 1), (1, False), ("5", 1), (None, 2)):
            with self.assertRaises(ValueError):
                AchievementBase.combine_points(*bad)
        self.assertEqual(
            AchievementBase.allowed_statuses(),
            ("locked", "in_progress", "unlocked", "revoked"),
        )
        with self.assertRaises(TypeError):
            AchievementBase("100001", "p1", "g1", 10)
        with self.assertRaises(TypeError):
            AchievementBase.from_dict(a.to_dict())
        with self.assertRaises(ValueError):
            StoryAchievement.from_dict(["liste_gecersiz"])
        with self.assertRaises(KeyError):
            StoryAchievement.from_dict({"achievement_id": "100001"})


# Durum gecisi kurallari ve tum alt siniflarin davranis testleri
class TestDurumGecisiVeAltSiniflar(unittest.TestCase):
    # locked -> in_progress -> unlocked -> revoked gecislerini ve engelleri test eder
    def test_durum_gecisi_yasam_dongusu(self):
        item = StoryAchievement("100001", "p1", "g1", 10, 1)
        item.mark_in_progress()
        self.assertEqual(item.status, "in_progress")
        with self.assertRaises(ValueError):
            item.mark_in_progress()
        with self.assertRaises(ValueError):
            item.revoke()
        item.unlock()
        self.assertTrue(item.is_unlocked())
        with self.assertRaises(ValueError):
            item.unlock()
        item.revoke()
        self.assertEqual(item.status, "revoked")
        self.assertFalse(item.is_unlocked())
        with self.assertRaises(ValueError):
            item.unlock()
        with self.assertRaises(ValueError):
            item.mark_in_progress()
        with self.assertRaises(ValueError):
            item.revoke()

    # StoryAchievement bolum kosulu, kalan bolum hesabi ve hata kontrollerini test eder
    def test_story_achievement(self):
        ach = StoryAchievement("100002", "p1", "g1", 20, target_chapter=5)
        self.assertEqual(ach.target_chapter, 5)
        self.assertFalse(ach.evaluate_unlock_condition(4))
        self.assertTrue(ach.evaluate_unlock_condition(5))
        self.assertEqual(ach.remaining_chapters(2), 3)
        self.assertEqual(ach.remaining_chapters(7), 0)
        self.assertEqual(ach.get_summary(), "Story #100002 | Ch.5 | locked")
        self.assertEqual(StoryAchievement.from_dict(ach.to_dict()).to_dict(), ach.to_dict())
        for bad in (0, -2, True, "5", 1.5):
            with self.assertRaises(ValueError):
                StoryAchievement("100002", "p1", "g1", 20, target_chapter=bad)
        for bad_prog in (True, False, "5", None):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_prog)
            with self.assertRaises(ValueError):
                ach.remaining_chapters(bad_prog)

    # SkillAchievement hedef sayi, ozet ve tum hata dallarini test eder
    def test_skill_achievement(self):
        ach = SkillAchievement("100003", "p1", "g1", 30, required_count=10)
        self.assertFalse(ach.evaluate_unlock_condition(9))
        self.assertTrue(ach.evaluate_unlock_condition(10))
        self.assertEqual(ach.remaining_actions(4), 6)
        self.assertEqual(ach.remaining_actions(12), 0)
        self.assertEqual(ach.get_summary(), "Skill #100003 | Target:10 | locked")
        self.assertEqual(SkillAchievement.from_dict(ach.to_dict()).to_dict(), ach.to_dict())
        for bad in (0, -1, True, "10"):
            with self.assertRaises(ValueError):
                ach.required_count = bad
        for bad_prog in (True, "10", None):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_prog)
            with self.assertRaises(ValueError):
                ach.remaining_actions(bad_prog)

    # SocialAchievement arkadas esigi, hata dallari ve serilestirmesini test eder
    def test_social_achievement(self):
        ach = SocialAchievement("100004", "p1", "g1", 15, required_friends=3)
        self.assertFalse(ach.evaluate_unlock_condition(2))
        self.assertTrue(ach.evaluate_unlock_condition(3))
        self.assertEqual(ach.get_summary(), "[Social] 100004 (Arkadas 3) - locked")
        self.assertEqual(SocialAchievement.from_dict(ach.to_dict()).to_dict(), ach.to_dict())
        for bad in (0, -5, False, "3"):
            with self.assertRaises(ValueError):
                ach.required_friends = bad
        with self.assertRaises(ValueError):
            ach.evaluate_unlock_condition(True)

    # SecretAchievement baslik maskeleme, kod eslesmesi ve serilestirmesini test eder
    def test_secret_achievement_baslik_gizleme(self):
        ach = SecretAchievement("100005", "p1", "g1", 40, secret_code="  KONAMI  ", title="Usta Sirri")
        self.assertEqual(ach.secret_code, "KONAMI")
        self.assertEqual(ach.title, "Gizli Basarim")
        self.assertEqual(ach.get_summary(), "[Secret] Gizli Basarim - locked")
        self.assertFalse(ach.evaluate_unlock_condition("WRONG"))
        self.assertTrue(ach.evaluate_unlock_condition(" KONAMI "))
        ach.mark_in_progress()
        self.assertEqual(ach.title, "Gizli Basarim")
        ach.unlock()
        self.assertEqual(ach.title, "Usta Sirri")
        self.assertEqual(ach.get_summary(), "[Secret] Usta Sirri - unlocked")
        self.assertEqual(SecretAchievement.from_dict(ach.to_dict()).to_dict(), ach.to_dict())
        no_title = SecretAchievement("100099", "p1", "g1", 20, secret_code="ABC", status="unlocked")
        self.assertEqual(no_title.title, "100099")
        for bad in ("", "   ", 123, None):
            with self.assertRaises(ValueError):
                ach.secret_code = bad
        for bad_title in ("", "   ", 123, True):
            with self.assertRaises(ValueError):
                ach.title = bad_title
        with self.assertRaises(ValueError):
            ach.evaluate_unlock_condition(123)

    # EventAchievement carpan, etkin puan ve tum dogrulama hatalarini test eder
    def test_event_achievement(self):
        ach = EventAchievement(
            "100006", "p1", "g1", 35, event_code=" WINTER_26 ", required_score=500, bonus_multiplier=1.5
        )
        self.assertEqual(ach.event_code, "WINTER_26")
        self.assertEqual(ach.effective_points(), 52)
        self.assertEqual(ach.get_awarded_points(), 52)
        self.assertFalse(ach.evaluate_unlock_condition(499))
        self.assertTrue(ach.evaluate_unlock_condition(500))
        self.assertEqual(ach.remaining_score(320), 180)
        self.assertEqual(ach.get_summary(), "[Event:WINTER_26] 100006 | Req:500 | locked")
        self.assertEqual(EventAchievement.from_dict(ach.to_dict()).to_dict(), ach.to_dict())
        for bad_code in ("", " ", 123, None):
            with self.assertRaises(ValueError):
                ach.event_code = bad_code
        for bad_score in (0, -10, True, "500"):
            with self.assertRaises(ValueError):
                ach.required_score = bad_score
        for bad_mult in (0, -1.0, True, "1.5"):
            with self.assertRaises(ValueError):
                ach.bonus_multiplier = bad_mult
        with self.assertRaises(ValueError):
            ach.evaluate_unlock_condition(False)
        with self.assertRaises(ValueError):
            ach.remaining_score("500")

    # StreakAchievement en yuksek seri guncellemesi, kalan gun ve hatalarini test eder
    def test_streak_achievement(self):
        ach = StreakAchievement("100007", "p1", "g1", 50, target_streak=7, best_streak=2)
        self.assertEqual(ach.update_best_streak(4), 4)
        self.assertEqual(ach.update_best_streak(3), 4)
        self.assertFalse(ach.evaluate_unlock_condition(5))
        self.assertEqual(ach.best_streak, 5)
        self.assertTrue(ach.evaluate_unlock_condition(7))
        self.assertEqual(ach.remaining_streak(4), 3)
        self.assertEqual(ach.get_summary(), "[Streak] 100007 | 7 days (Best:7) | locked")
        self.assertEqual(StreakAchievement.from_dict(ach.to_dict()).to_dict(), ach.to_dict())
        for bad_target in (0, -1, True):
            with self.assertRaises(ValueError):
                ach.target_streak = bad_target
        for bad_best in (-1, False, "2"):
            with self.assertRaises(ValueError):
                ach.best_streak = bad_best
        for bad_val in (-1, True, "3"):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_val)
            with self.assertRaises(ValueError):
                ach.update_best_streak(bad_val)
        with self.assertRaises(ValueError):
            ach.remaining_streak(True)

    # CollectionAchievement tekillestirme, kopya korumasi ve kosul tiplerini test eder
    def test_collection_achievement(self):
        ach = CollectionAchievement(
            "100008",
            "p1",
            "g1",
            60,
            required_items=[" sword ", "shield", "sword", "helm"],
            collected_items=["shield", "unknown"],
        )
        self.assertEqual(ach.required_items, ["sword", "shield", "helm"])
        self.assertEqual(ach.collected_items, ["shield"])
        req_copy = ach.required_items
        req_copy.append("fake")
        col_copy = ach.collected_items
        col_copy.append("fake")
        self.assertEqual(ach.required_items, ["sword", "shield", "helm"])
        self.assertEqual(ach.collected_items, ["shield"])
        self.assertFalse(ach.add_collected_item("potion"))
        self.assertTrue(ach.add_collected_item(" sword "))
        self.assertTrue(ach.add_collected_item("sword"))
        self.assertEqual(ach.missing_count(), 1)
        self.assertFalse(ach.evaluate_unlock_condition(2))
        self.assertTrue(ach.evaluate_unlock_condition(3))
        self.assertTrue(ach.evaluate_unlock_condition(["sword", " shield ", "helm"]))
        self.assertEqual(ach.get_summary(), "[Collection] 100008 | 2/3 | locked")
        self.assertEqual(CollectionAchievement.from_dict(ach.to_dict()).to_dict(), ach.to_dict())
        for bad_list in ([], "sword", ["", "a"], [123]):
            with self.assertRaises(ValueError):
                CollectionAchievement("100008", "p1", "g1", 10, required_items=bad_list)
        for bad_item in ("", "  ", 42, None):
            with self.assertRaises(ValueError):
                ach.add_collected_item(bad_item)
        for bad_prog in (True, "sword", 3.14, None):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_prog)

    # Tum alt siniflar uzerinden polimorfik metot cagrilarini test eder
    def test_cok_bicimlilik_tum_alt_siniflar(self):
        cases = [
            (StoryAchievement("200001", "u1", "g1", 10, target_chapter=2), 2, 10),
            (SkillAchievement("200002", "u1", "g1", 20, required_count=5), 5, 20),
            (SocialAchievement("200003", "u1", "g1", 30, required_friends=4), 4, 30),
            (SecretAchievement("200004", "u1", "g1", 40, secret_code="OPEN", title="Acik Sir"), "OPEN", 40),
            (EventAchievement("200005", "u1", "g1", 50, event_code="E1", required_score=100, bonus_multiplier=1.5), 100, 75),
            (StreakAchievement("200006", "u1", "g1", 60, target_streak=3), 3, 60),
            (CollectionAchievement("200007", "u1", "g1", 70, required_items=["k1", "k2"]), ["k1", "k2"], 70),
        ]
        for ach, trigger, expected_awarded in cases:
            self.assertIsInstance(ach, AchievementBase)
            self.assertTrue(ach.evaluate_unlock_condition(trigger))
            ach.unlock()
            self.assertEqual(ach.get_awarded_points(), expected_awarded)
            self.assertIn("unlocked", ach.get_summary())
            cloned = type(ach).from_dict(ach.to_dict())
            self.assertEqual(cloned, ach)


# AchievementProgress kapsulleme, sinir degerler ve ilerleme takip testleri
class TestAchievementProgress(unittest.TestCase):
    # Ilerleme ekleme, zaman damgasi, tarihce, yuvarlama ve kapsullemeyi test eder
    def test_progress_yasam_dongusu_ve_kapsulleme(self):
        prog = AchievementProgress("100010", 101, " game_1 ", target=3, points=50)
        self.assertEqual(prog.player_id, "101")
        self.assertEqual(prog.game_id, "game_1")
        self.assertEqual(prog.get_awarded_points(), 50)
        self.assertEqual(prog.completion_rate, 0.0)
        self.assertFalse(prog.add_progress(1))
        self.assertEqual(prog.completion_rate, 33.3)
        self.assertTrue(prog.add_progress(5))
        self.assertEqual(prog.current, 3)
        self.assertTrue(prog.is_unlocked())
        self.assertIsNotNone(datetime.fromisoformat(prog.unlocked_at).tzinfo)
        self.assertFalse(prog.add_progress(3))
        self.assertEqual(prog.history, [1, 5])
        rebuilt = AchievementProgress.from_dict(prog.to_dict())
        self.assertEqual(rebuilt.to_dict(), prog.to_dict())
        with self.assertRaises(ValueError):
            AchievementProgress.from_dict("gecersiz")
        with self.assertRaises(ValueError):
            AchievementProgress("100010", "p1", "g1", target=5, points=10, current=6)
        for bad_val in (0, -1, True, "5"):
            with self.assertRaises(ValueError):
                prog.target = bad_val
        for bad_num in (-1, False, "2"):
            with self.assertRaises(ValueError):
                prog.points = bad_num
            with self.assertRaises(ValueError):
                prog.current = bad_num
        for bad_step in (0, -2, True, False, "1"):
            with self.assertRaises(ValueError):
                prog.add_progress(bad_step)


# Iki JSON veritabani deposunun (game_repository ve player_repository) testleri
class TestRepositoryTestleri(unittest.TestCase):
    # 6 haneli benzersiz ID uretimi, 1. JSON okuma/silme ve hata dallarini test eder
    def test_game_repository_ve_6_haneli_id(self):
        with self.assertRaises(TypeError):
            JsonRepositoryBase("test.json")
        with tempfile.TemporaryDirectory() as tmp_dir:
            game_json = Path(tmp_dir) / "game_achievements.json"
            for bad_path in ("", " ", True, 123):
                with self.assertRaises(ValueError):
                    AchievementRepository(json_path=bad_path)
            repo = AchievementRepository(json_path=game_json)
            with self.assertRaises(ValueError):
                repo.json_path = None
            with self.assertRaises(TypeError):
                repo.create_achievement(dict, "p_0", "g1", 10)
            created_ids = set()
            for idx in range(15):
                ach = repo.create_achievement(
                    StoryAchievement,
                    player_id=f"p_{idx % 3}",
                    game_id="game_alpha" if idx < 10 else "game_beta",
                    points=10 + idx,
                    target_chapter=1,
                )
                self.assertTrue(AchievementRepository.is_six_digit_id(ach.achievement_id))
                self.assertNotIn(ach.achievement_id, created_ids)
                created_ids.add(ach.achievement_id)
            disk_map = json.loads(game_json.read_text(encoding="utf-8"))
            self.assertEqual(len(disk_map["game_alpha"]), 10)
            self.assertEqual(len(disk_map["game_beta"]), 5)
            self.assertEqual(len(repo.read_game_achievements("game_alpha")), 10)
            self.assertEqual(len(repo.get_by_game("game_beta")), 5)
            self.assertEqual(len(repo.get_by_player("p_0")), 5)
            first_id = disk_map["game_alpha"][0]
            found = repo.get_by_id(first_id)
            self.assertIsNotNone(found)
            with self.assertRaises(ValueError):
                repo.add(StoryAchievement(first_id, found.player_id, "game_alpha", 10, target_chapter=1))
            self.assertTrue(repo.remove(first_id, player_id=found.player_id, game_id="game_alpha"))
            self.assertFalse(repo.remove(first_id, player_id=found.player_id, game_id="game_alpha"))
            self.assertNotIn(first_id, repo.read_game_achievements("game_alpha"))
            # Diskten yeniden yuklenen depoda bellek bosken bile remove isleminin calismasi
            repo_reloaded = AchievementRepository(json_path=game_json)
            second_id = disk_map["game_alpha"][1]
            self.assertTrue(repo_reloaded.remove(second_id))
            self.assertNotIn(second_id, repo_reloaded.read_game_achievements("game_alpha"))
            another = repo_reloaded.create_achievement(SkillAchievement, "p_0", "game_alpha", 20, required_count=5)
            self.assertNotIn(another.achievement_id, created_ids)
            for bad_id in ("12345", "abc123"):
                with self.assertRaises(ValueError):
                    repo.add(StoryAchievement(bad_id, "p_0", "game_alpha", 10, target_chapter=1))
            # Bozuk JSON ve yanlis sema kontrolleri
            bad_json = Path(tmp_dir) / "bad_game.json"
            bad_json.write_text("{bozuk", encoding="utf-8")
            with self.assertRaises(ValueError):
                AchievementRepository(json_path=bad_json)
            bad_schema = Path(tmp_dir) / "bad_schema.json"
            bad_schema.write_text(json.dumps({"game_1": "not_a_list"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                AchievementRepository(json_path=bad_schema)

    # 2. JSON (player_id -> {game_id: [kazandigi_basarimlar]}) kaydetme, okuma ve hatalari test eder
    def test_player_repository_kayit_ve_okuma(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            player_json = Path(tmp_dir) / "player_achievements.json"
            p_repo = PlayerAchievementRepository(json_path=player_json)
            p_repo.record_unlocked("usr_1", "game_1", "100101")
            p_repo.record_unlocked("usr_1", "game_1", "100102")
            p_repo.record_unlocked("usr_1", "game_2", "200201")
            p_repo.record_unlocked("usr_2", "game_1", "100101")
            raw_disk = json.loads(player_json.read_text(encoding="utf-8"))
            self.assertEqual(
                raw_disk,
                {
                    "usr_1": {"game_1": ["100101", "100102"], "game_2": ["200201"]},
                    "usr_2": {"game_1": ["100101"]},
                },
            )
            self.assertTrue(p_repo.has_unlocked("usr_1", "game_1", "100101"))
            self.assertFalse(p_repo.has_unlocked("usr_2", "game_2", "200201"))
            self.assertEqual(p_repo.get_player_achievements("usr_1", game_id="game_1"), ["100101", "100102"])
            self.assertEqual(
                p_repo.get_player_achievements("usr_1"),
                {"game_1": ["100101", "100102"], "game_2": ["200201"]},
            )
            self.assertEqual(p_repo.get_player_achievements("unknown"), {})
            self.assertEqual(p_repo.get_unlockers("100101"), ["usr_1", "usr_2"])
            self.assertEqual(p_repo.get_unlockers("200201", game_id="game_2"), ["usr_1"])
            self.assertEqual(p_repo.get_unlockers("200201", game_id="game_1"), [])
            with self.assertRaises(ValueError):
                p_repo.record_unlocked("usr_1", "game_1", "100101")
            self.assertTrue(p_repo.revoke_unlocked("usr_2", "game_1", "100101"))
            self.assertFalse(p_repo.revoke_unlocked("usr_2", "game_1", "100101"))
            reloaded = PlayerAchievementRepository(json_path=player_json)
            self.assertEqual(reloaded.get_unlockers("100101"), ["usr_1"])
            self.assertNotIn("usr_2", reloaded.read_all())
            bad_player_json = Path(tmp_dir) / "bad_player.json"
            bad_player_json.write_text(json.dumps({"usr_1": {"game_1": "not_a_list"}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                PlayerAchievementRepository(json_path=bad_player_json)


# Puan toplama, servis islemleri, arkadas yonetimi ve entegrasyon testleri
class TestPuanToplamaServisVeEntegrasyon(unittest.TestCase):
    # Oyuncu toplam puan hesaplama, geri alma ve liderlik tablosu metotlarini test eder
    def test_puan_toplama_ve_liderlik_tablosu(self):
        with self.assertRaises(TypeError):
            AchievementService("bad_repo", PlayerAchievementRepository(persist=False))
        with self.assertRaises(TypeError):
            AchievementService(AchievementRepository(persist=False), "bad_player_repo")
        with tempfile.TemporaryDirectory() as tmp_dir:
            g_repo = AchievementRepository(json_path=Path(tmp_dir) / "g.json")
            p_repo = PlayerAchievementRepository(json_path=Path(tmp_dir) / "p.json")
            svc = AchievementService(g_repo, p_repo)
            a1 = svc.define_achievement(StoryAchievement, "p1", "g1", 20, target_chapter=1)
            a2 = svc.define_achievement(SkillAchievement, "p1", "g1", 40, required_count=2)
            b1 = svc.define_achievement(
                EventAchievement, "p2", "g1", 30, event_code="E1", required_score=100, bonus_multiplier=2.0
            )
            c1 = svc.define_achievement(StoryAchievement, "p3", "g1", 30, target_chapter=1)
            d1 = svc.define_achievement(StoryAchievement, "p4", "g1", 10, target_chapter=1)
            self.assertFalse(svc.unlock_achievement("999999", 1))
            self.assertFalse(svc.unlock_achievement(a1.achievement_id, 0))
            self.assertTrue(svc.unlock_achievement(a1.achievement_id, 1))
            self.assertTrue(svc.unlock_achievement(a2.achievement_id, 2))
            self.assertTrue(svc.unlock_achievement(b1.achievement_id, 100))
            self.assertTrue(svc.unlock_achievement(c1.achievement_id, 1))
            self.assertTrue(svc.unlock_achievement(d1.achievement_id, 1))
            with self.assertRaises(ValueError):
                svc.unlock_achievement(a1.achievement_id, 1)
            self.assertEqual(svc.calculate_player_points("p1", game_id="g1"), 60)
            self.assertEqual(svc.calculate_player_points("p2"), 60)
            top3 = svc.get_top_players(limit=3, game_id="g1")
            self.assertEqual([r["player_id"] for r in top3], ["p1", "p2", "p3"])
            self.assertEqual([r["rank"] for r in top3], [1, 2, 3])
            self.assertTrue(svc.revoke_achievement(a2.achievement_id))
            self.assertFalse(svc.revoke_achievement("999999"))
            with self.assertRaises(ValueError):
                svc.unlock_achievement(a2.achievement_id, 5)
            self.assertEqual(svc.calculate_player_points("p1", game_id="g1"), 20)
            self.assertFalse(p_repo.has_unlocked("p1", "g1", a2.achievement_id))

            board = AchievementLeaderboard.from_repository(g_repo)
            self.assertEqual(board.top_player("g1")["player_id"], "p2")
            self.assertEqual(board.by_rank(2, game_id="g1")["player_id"], "p3")
            self.assertIsNone(board.by_rank(99))
            stats = board.game_stats("g1")
            self.assertEqual(stats["unlocked_records"], 4)
            self.assertEqual(stats["total_points"], 120)
            empty_board = AchievementLeaderboard([])
            self.assertIsNone(empty_board.top_player())
            self.assertEqual(empty_board.rankings(), [])
            for bad_rank in (0, -1, True, "1"):
                with self.assertRaises(ValueError):
                    board.by_rank(bad_rank)

    # Oturum guncellemesinin sadece hedeflenen ilerlemeleri etkiledigini test eder
    def test_oturum_guncellemesi_yanlis_basarimi_acmaz(self):
        g_repo = AchievementRepository(persist=False)
        p_repo = PlayerAchievementRepository(persist=False)
        svc = AchievementService(g_repo, p_repo)
        story = svc.define_achievement(StoryAchievement, "p1", "g1", 20, target_chapter=1)
        skill = svc.define_achievement(SkillAchievement, "p1", "g1", 30, required_count=5)
        event_dur = svc.define_achievement(
            EventAchievement, "p1", "g1", 25, event_code="PLAY30", required_score=30
        )
        prog = AchievementProgress("100050", "p1", "g1", target=30, points=15)
        with self.assertRaises(ValueError):
            svc.update_progress_from_session("p1", "g1", duration_minutes=0)
        with self.assertRaises(TypeError):
            svc.update_progress_from_session("p1", "g1", duration_minutes=10, progress_records=["bad"])
        unlocked = svc.update_progress_from_session(
            "p1",
            "g1",
            duration_minutes=30,
            progress_records=[prog],
            target_achievement_ids=[event_dur.achievement_id],
        )
        self.assertEqual(unlocked, ["100050", event_dur.achievement_id])
        self.assertFalse(story.is_unlocked())
        self.assertFalse(skill.is_unlocked())
        self.assertTrue(event_dur.is_unlocked())

    # Arkadas ekleme/cikarma, sosyal basarim senkronizasyonu ve akis guvenligini test eder
    def test_arkadas_yonetimi_ve_sosyal_servis(self):
        with self.assertRaises(TypeError):
            SocialAchievementService("bad_repo")
        with self.assertRaises(TypeError):
            SocialAchievementService(AchievementRepository(persist=False), player_repository="bad")
        g_repo = AchievementRepository(persist=False)
        p_repo = PlayerAchievementRepository(persist=False)
        social = SocialAchievementService(g_repo, player_repository=p_repo)
        so_ach = g_repo.create_achievement(SocialAchievement, "p1", "g1", 25, required_friends=2)
        revoked_ach = g_repo.create_achievement(SkillAchievement, "p1", "g1", 10, required_count=1, status="revoked")
        duck = _MinimalDuckAchievement("888001", "p2", "g1", 15, target=3)
        g_repo.add(duck)
        with self.assertRaises(ValueError):
            social.add_friend("p1", "p1")
        self.assertTrue(social.add_friend("p1", "p2"))
        self.assertFalse(social.add_friend("p1", "p2"))
        self.assertTrue(social.are_friends("p1", "p2"))
        self.assertTrue(social.add_friend("p1", "p3"))
        self.assertEqual(social.get_friends("p1"), ["p2", "p3"])
        unlocked = social.sync_social_achievements("p1", game_id="g1")
        self.assertEqual(unlocked, [so_ach.achievement_id])
        self.assertTrue(p_repo.has_unlocked("p1", "g1", so_ach.achievement_id))
        self.assertFalse(social.try_unlock(revoked_ach.achievement_id, 5))
        self.assertFalse(social.try_unlock(so_ach.achievement_id, 5))
        self.assertFalse(social.try_unlock("999999", 1))
        self.assertTrue(social.remove_friend("p1", "p3"))
        self.assertFalse(social.remove_friend("p1", "p3"))
        self.assertEqual(social.get_friends("p1"), ["p2"])
        self.assertTrue(social.try_unlock("888001", 3))
        shared = social.share_achievement(so_ach.achievement_id, note="  Yeni arkadaslar!  ")
        self.assertEqual(shared["note"], "Yeni arkadaslar!")
        shared_non_str = social.share_achievement("888001", note=123)
        self.assertEqual(shared_non_str["note"], "")
        self.assertIsNone(social.share_achievement("999999"))
        self.assertEqual(len(social.get_player_feed("p1")), 2)
        self.assertEqual(len(social.get_feed()), 4)
        for bad_pid in ("", " ", None, True):
            with self.assertRaises(ValueError):
                social.get_player_feed(bad_pid)

    # Oturum entegrasyonu, demo.py ve main.py calisma akislarini test eder
    def test_oturum_entegrasyonu_demo_ve_main(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            g_path = Path(tmp_dir) / "game_achievements.json"
            p_path = Path(tmp_dir) / "player_achievements.json"
            buf = StringIO()
            with redirect_stdout(buf):
                demo_res = run_demo(game_json_path=g_path, player_json_path=p_path)
            self.assertTrue(g_path.exists())
            self.assertTrue(p_path.exists())
            self.assertIn("game_space_ops", demo_res["game_achievements"])
            self.assertIn("usr_101", demo_res["player_achievements"])
            self.assertEqual(len(demo_res["top_three"]), 3)
            self.assertEqual(demo_res["top_three"][0]["points"], 125)
            self.assertEqual(demo_res["top_three"][1]["points"], 70)
            self.assertEqual(demo_res["friends_of_p2"], ["usr_101"])
            self.assertEqual(demo_res["skill_status"], "locked")
            self.assertTrue(AchievementRepository.is_six_digit_id(demo_res["skill_id"]))
        with redirect_stdout(StringIO()):
            board = run_integration()
        self.assertEqual(board[0]["player_id"], "usr_101")
        self.assertEqual(board[0]["points"], 80)
        self.assertEqual(board[1]["player_id"], "usr_202")
        self.assertEqual(board[1]["points"], 0)

    # Sistem sablonlariyla liderlik tablosu, player_achievements senkronizasyonu ve kismi ilerleme kaydini test eder
    def test_sistem_sablonlari_liderlik_ve_kismi_ilerleme_kaliciligi(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            g_path = Path(tmp_dir) / "game_achievements.json"
            p_path = Path(tmp_dir) / "player_achievements.json"

            g_repo = AchievementRepository(json_path=g_path, persist=True)
            p_repo = PlayerAchievementRepository(json_path=p_path, persist=True)
            st = StoryAchievement("601001", "system", "217479", 15, target_chapter=1)
            sr = StreakAchievement("601011", "system", "217479", 45, target_streak=7)
            co = CollectionAchievement("601012", "system", "217479", 55, required_items=["A", "B", "C"])
            g_repo.add(st)
            g_repo.add(sr)
            g_repo.add(co)

            # player_achievements.json uzerinde dogrudan kayitli kazanim liderlik tablosuna yansimali
            p_repo.record_unlocked(
                "739421",
                "217479",
                "601001",
                details={"achievement_id": "601001", "ach_type": "StoryAchievement", "points": 15, "status": "unlocked"},
            )
            svc = AchievementService(g_repo, p_repo)
            board = svc.generate_leaderboard(include_players=["739421", "175347"])
            self.assertEqual(board[0]["player_id"], "739421")
            self.assertEqual(board[0]["points"], 15)
            self.assertEqual(board[0]["unlocked_count"], 1)
            self.assertEqual(board[0]["total_count"], 3)
            self.assertEqual(board[0]["completion_pct"], 33.3)
            self.assertEqual(board[1]["player_id"], "175347")
            self.assertEqual(board[1]["points"], 0)

            # Kismi seri ve koleksiyon ilerlemesi diske kaydedilip yeniden yuklenebilmeli
            self.assertFalse(svc.unlock_achievement("601011", 3, player_id="739421", game_id="217479"))
            self.assertFalse(svc.unlock_achievement("601012", ["A", "B"], player_id="739421", game_id="217479"))

            g_repo2 = AchievementRepository(json_path=g_path, persist=True)
            p_repo2 = PlayerAchievementRepository(json_path=p_path, persist=True)
            svc2 = AchievementService(g_repo2, p_repo2)
            saved_sr = g_repo2.get_by_id("601011", player_id="739421", game_id="217479")
            saved_co = g_repo2.get_by_id("601012", player_id="739421", game_id="217479")
            self.assertIsNotNone(saved_sr)
            self.assertEqual(saved_sr.best_streak, 3)
            self.assertEqual(saved_sr.status, "in_progress")
            self.assertIsNotNone(saved_co)
            self.assertEqual(saved_co.collected_items, ["A", "B"])
            self.assertEqual(saved_co.status, "in_progress")

            # Kalan tek koleksiyon ogesi verilince basarim acilmali ve 3/3 gorunmeli
            self.assertTrue(svc2.unlock_achievement("601012", ["C"], player_id="739421", game_id="217479"))
            self.assertEqual(saved_co.collected_items, ["A", "B", "C"])
            self.assertEqual(saved_co.get_summary(), "[Collection] 601012 | 3/3 | unlocked")
            self.assertTrue(p_repo2.has_unlocked("739421", "217479", "601012"))

    # Arkadas ekleme ve cikarma islemlerinin JSON'da kalici oldugunu test eder
    def test_arkadas_listesi_json_kaliciligi(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            g_path = Path(tmp_dir) / "game_achievements.json"
            p_path = Path(tmp_dir) / "player_achievements.json"

            g_repo = AchievementRepository(json_path=g_path, persist=True)
            p_repo = PlayerAchievementRepository(json_path=p_path, persist=True)
            social = SocialAchievementService(g_repo, player_repository=p_repo)
            self.assertTrue(social.add_friend("739421", "175347"))
            self.assertTrue(social.add_friend("739421", "913556"))

            # Program yeniden acildiginda arkadas listesi diskten yuklenmeli
            g_repo2 = AchievementRepository(json_path=g_path, persist=True)
            p_repo2 = PlayerAchievementRepository(json_path=p_path, persist=True)
            social2 = SocialAchievementService(g_repo2, player_repository=p_repo2)
            self.assertEqual(social2.get_friends("739421"), ["175347", "913556"])
            self.assertEqual(social2.get_friends("175347"), ["739421"])

            # Arkadas cikarildiginda bu degisiklik de diskte kalici olmali
            self.assertTrue(social2.remove_friend("739421", "913556"))
            p_repo3 = PlayerAchievementRepository(json_path=p_path, persist=True)
            social3 = SocialAchievementService(g_repo2, player_repository=p_repo3)
            self.assertEqual(social3.get_friends("739421"), ["175347"])
            self.assertEqual(social3.get_friends("913556"), [])

    # Paylasilan basarimlarin shared_achievements.json'a kaydedilip yeni oturumda gorundugunu test eder
    def test_paylasilan_basarimlar_json_kaliciligi(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            g_path = Path(tmp_dir) / "game_achievements.json"
            p_path = Path(tmp_dir) / "player_achievements.json"
            s_path = Path(tmp_dir) / "shared_achievements.json"

            g_repo = AchievementRepository(json_path=g_path, persist=True)
            p_repo = PlayerAchievementRepository(json_path=p_path, persist=True)
            ach = g_repo.create_achievement(StoryAchievement, "739421", "217479", 20, target_chapter=1)
            social = SocialAchievementService(g_repo, player_repository=p_repo, feed_json_path=s_path)
            olay = social.share_achievement(ach.achievement_id, note="Ilk bolum tamam!", player_id="739421")
            self.assertIsNotNone(olay)
            self.assertTrue(s_path.exists())

            # Baska bir oturum/servis ornegi acildiginda paylasimlar kaybolmamali
            g_repo2 = AchievementRepository(json_path=g_path, persist=True)
            p_repo2 = PlayerAchievementRepository(json_path=p_path, persist=True)
            social2 = SocialAchievementService(g_repo2, player_repository=p_repo2, feed_json_path=s_path)
            feed = social2.get_feed()
            self.assertEqual(len(feed), 1)
            self.assertEqual(feed[0]["achievement_id"], ach.achievement_id)
            self.assertEqual(feed[0]["note"], "Ilk bolum tamam!")
            self.assertEqual(len(social2.get_player_feed("739421")), 1)

    # Klonlanan koleksiyon/seri basarimlarinda ilerleme sizmamasini, only_unlocked paylasimini ve get_game_stats'i test eder
    def test_klon_izolasyonu_sadece_acik_paylasim_ve_oyun_istatistikleri(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            g_path = Path(tmp_dir) / "game_achievements.json"
            p_path = Path(tmp_dir) / "player_achievements.json"
            s_path = Path(tmp_dir) / "shared_achievements.json"

            g_repo = AchievementRepository(json_path=g_path, persist=True)
            p_repo = PlayerAchievementRepository(json_path=p_path, persist=True)
            svc = AchievementService(g_repo, p_repo)
            social = SocialAchievementService(g_repo, player_repository=p_repo, feed_json_path=s_path)

            # Oyuncu 1 koleksiyon ve seri basarimi tanimlayip ilerleme kaydeder
            co = svc.define_achievement(CollectionAchievement, "p1", "g1", 50, required_items=["A", "B", "C"])
            sr = svc.define_achievement(StreakAchievement, "p1", "g1", 40, target_streak=5)
            self.assertFalse(svc.unlock_achievement(co.achievement_id, ["A", "B"], player_id="p1", game_id="g1"))
            self.assertFalse(svc.unlock_achievement(sr.achievement_id, 4, player_id="p1", game_id="g1"))

            # Oyuncu 2 ayni basarimlari klonlarken p1'in ilerlemesi sizmamali
            self.assertFalse(svc.unlock_achievement(co.achievement_id, ["C"], player_id="p2", game_id="g1"))
            p2_co = g_repo.get_by_id(co.achievement_id, player_id="p2", game_id="g1")
            self.assertIsNotNone(p2_co)
            self.assertEqual(p2_co.collected_items, ["C"])
            self.assertEqual(p2_co.missing_count(), 2)

            self.assertFalse(svc.unlock_achievement(sr.achievement_id, 2, player_id="p2", game_id="g1"))
            p2_sr = g_repo.get_by_id(sr.achievement_id, player_id="p2", game_id="g1")
            self.assertIsNotNone(p2_sr)
            self.assertEqual(p2_sr.best_streak, 2)

            # only_unlocked=True iken kilitli veya in_progress basarim paylasilamamali
            with self.assertRaises(ValueError):
                social.share_achievement(co.achievement_id, note="Kilitli", player_id="p1", only_unlocked=True)

            # Acildiktan sonra only_unlocked=True ile paylasilabilmeli
            self.assertTrue(svc.unlock_achievement(co.achievement_id, ["C"], player_id="p1", game_id="g1"))
            olay = social.share_achievement(co.achievement_id, note="Acildi!", player_id="p1", only_unlocked=True)
            self.assertIsNotNone(olay)
            self.assertEqual(olay["note"], "Acildi!")

            # get_game_stats oyun bazli dogru istatistik dondurmeli
            stats = svc.get_game_stats("g1")
            self.assertEqual(stats["game_id"], "g1")
            self.assertEqual(stats["unlocked_records"], 1)
            self.assertEqual(stats["total_points"], 50)


if __name__ == "__main__":
    unittest.main()
