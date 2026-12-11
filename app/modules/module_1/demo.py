import os
import sys
import tempfile

# Doğrudan dosya çalıştırıldığında proje kökünü import yoluna ekler
PROJE_KOKU = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from app.modules.module_1 import (
    GameCatalogService,
    GameNotPlayableError,
    GameValidationError,
    InvalidStatusTransitionError,
    Repo,
)


# Demo çıktılarında bölümleri ayırmak için başlık yazdırır
def print_header(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


# Kataloğa farklı türlerde örnek oyunlar ekler ve nesneleri sözlükle döndürür
def seed_sample_games(service: GameCatalogService) -> dict:
    LevelDevil = service.create_single_player_game(
        title="Level Devil",
        genre="Adventura",
        min_tier="12+",
        chapter_count=240,
        has_offline_save=True,
    )
    CS2 = service.create_multiplayer_game(
        title="Counter Strike 2",
        genre="FPS",
        min_tier="16+",
        max_players=10,
        team_size=5,
    )
    vr_action = service.create_vr_game(
        title="Siber Uzay VR",
        genre="Action",
        min_tier="12+",
        required_headset="Meta Quest 3",
    )
    sp_puzzle = service.register_from_dict(
        {
            "game_type": "Single Player",
            "title": "Antik Labirent",
            "genre": "Puzzle",
            "min_tier": "7+",
            "chapter_count": 8,
            "has_offline_save": False,
        }
    )
    return {
        "Level Devil": LevelDevil,
        "CS2": CS2,
        "vr_action": vr_action,
        "sp_puzzle": sp_puzzle,
    }


# Tüm oyunların özetlerini ve polimorfik sistem gereksinimlerini gösterir
def demo_polymorphism_and_listing(service: GameCatalogService) -> None:
    print_header("1. KATALOG LİSTESİ VE POLİMORFİZM")
    for game in service.list_all_games():
        reqs = game.get_system_requirements()
        print(game.get_summary())
        print(f"   Sistem Gereksinimleri: {reqs}")
    print(f"\nOrtak Repo ID Kayıtları (Modül 2 ve 4 erişimi): {Repo.oyunlar}")


# Oyun durum geçişlerini ve kurallara aykırı geçiş hatalarını gösterir
def demo_status_lifecycle(service: GameCatalogService, games: dict) -> None:
    print_header("2. YAYIN DURUMU VE YAŞAM DÖNGÜSÜ")
    LD_id = games["Level Devil"].game_id
    CS_id = games["CS2"].game_id
    vr_id = games["vr_action"].game_id
    puzzle_id = games["sp_puzzle"].game_id

    service.publish_game(LD_id)
    service.publish_game(CS_id)
    service.publish_game(vr_id)
    print(f"Yayınlanan oyun sayısı: {len(service.list_playable_games())}")

    service.put_game_in_maintenance(vr_id)
    print(f"Bakıma alınan oyun durumu ({games['vr_action'].title}): {service.get_game(vr_id).status}")

    service.mark_game_removed(puzzle_id)
    print(f"Kaldırılan oyun durumu ({games['sp_puzzle'].title}): {service.get_game(puzzle_id).status}")

    try:
        service.publish_game(puzzle_id)
    except InvalidStatusTransitionError as exc:
        print(f"Beklenen durum geçiş hatası yakalandı: {exc}")


# Modül 2 oturum uygunluğu ve Modül 4 bölüm doğrulama senaryolarını gösterir
def demo_cross_module_integration(service: GameCatalogService, games: dict) -> None:
    print_header("3. MODÜL 2 VE MODÜL 4 ENTEGRASYON SENARYOLARI")
    LD_id = games["Level Devil"].game_id
    CS_id = games["CS2"].game_id
    vr_id = games["vr_action"].game_id

    for age in (10, 14):
        check = service.check_session_eligibility(LD_id, age)
        print(f"Yaş {age} için '{games['Level Devil'].title}' uygun mu?: {check['eligible']} -> {check['reason']}")

    for age in (14, 17):
        check = service.check_session_eligibility(CS_id, age)
        print(f"Yaş {age} için '{games['CS2'].title}' uygun mu?: {check['eligible']} -> {check['reason']}")

    vr_check = service.check_session_eligibility(vr_id, 20)
    print(f"Bakımdaki '{games['vr_action'].title}' uygun mu?: {vr_check['eligible']} -> {vr_check['reason']}")

    service.record_game_play(LD_id, 4)
    service.record_game_play(CS_id, 9)
    print(
        f"Güncel oynanma sayıları -> {games['Level Devil'].title}: {service.get_game(LD_id).play_count}, "
        f"{games['CS2'].title}: {service.get_game(CS_id).play_count}"
    )

    try:
        service.record_game_play(vr_id, 1)
    except GameNotPlayableError as exc:
        print(f"Beklenen oynanabilirlik hatası yakalandı: {exc}")

    print(f"Bölüm 6 geçerli mi ({games['Level Devil'].title})?: {service.validate_story_chapter(LD_id, 6)}")
    print(f"Bölüm 250 geçerli mi ({games['Level Devil'].title})?: {service.validate_story_chapter(LD_id, 250)}")
    print(f"Ortak ID'den isim çekme ({CS_id}): {Repo.id_ile_isim_getir(CS_id)}")


# Çoklu filtreleme, başlık araması ve en çok oynananlar listesini gösterir
def demo_filtering_and_reporting(service: GameCatalogService) -> None:
    print_header("4. FİLTRELEME, ARAMA VE KATALOG ÖZETİ")
    playable_for_14 = service.filter_games(user_age=14, only_playable=True)
    print("14 yaş için oynanabilir oyunlar:", [g.title for g in playable_for_14])

    search_results = service.search_games("Level Devil")
    print("'Level Devil' arama sonuçları:", [g.title for g in search_results])

    top_games = service.get_most_played_games(limit=2)
    print("En çok oynanan ilk 2 oyun:", [(g.title, g.play_count) for g in top_games])

    summary = service.get_catalog_summary()
    print("Katalog Özeti:", summary)


# Kataloğu JSON dosyasına kaydedip yeni bir servis örneğine geri yükler
def demo_json_persistence(service: GameCatalogService) -> None:
    print_header("5. JSON DIŞA VE İÇE AKTARIM")

    with tempfile.TemporaryDirectory() as tmp_dir:
        json_path = os.path.join(tmp_dir, "demo_katalog.json")
        service.export_catalog(json_path)
        print(f"Katalog geçici JSON dosyasına kaydedildi: {os.path.basename(json_path)}")

        restored_service = GameCatalogService()
        loaded_count = restored_service.import_catalog(json_path)
        print(f"Yeni servise yüklenen oyun sayısı: {loaded_count}")
        for game in restored_service.list_all_games():
            print(f" - [{game.game_id}] {game.title} ({game.get_game_type()} | {game.status})")


# Geçersiz girişlerde özel doğrulama hatalarının yakalandığını gösterir
def demo_validation_checks(service: GameCatalogService) -> None:
    print_header("6. DOĞRULAMA VE HATA YÖNETİMİ")
    try:
        service.create_single_player_game("", "Adventure", "12+", 240)
    except GameValidationError as exc:
        print(f"Geçersiz başlık hatası yakalandı: {exc}")

    try:
        service.filter_games(user_age=-3)
    except GameValidationError as exc:
        print(f"Geçersiz yaş filtresi hatası yakalandı: {exc}")


# Tüm Modül 1 demo senaryolarını sırayla çalıştırır
def run_demo() -> None:
    Repo.oyunlar.clear()
    service = GameCatalogService()
    games = seed_sample_games(service)
    demo_polymorphism_and_listing(service)
    demo_status_lifecycle(service, games)
    demo_cross_module_integration(service, games)
    demo_filtering_and_reporting(service)
    demo_json_persistence(service)
    demo_validation_checks(service)
    print_header("DEMO BAŞARIYLA TAMAMLANDI")


if __name__ == "__main__":
    run_demo()