import sys
import tempfile
from pathlib import Path

# Doğrudan dosya çalıştırıldığında proje kökünü import yoluna ekler
PROJE_KOKU = str(Path(__file__).resolve().parents[3])
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from app.modules.module_4 import (
    AchievementProgress,
    AchievementRepository,
    AchievementService,
    CollectionAchievement,
    EventAchievement,
    PlayerAchievementRepository,
    SecretAchievement,
    SkillAchievement,
    SocialAchievement,
    SocialAchievementService,
    StoryAchievement,
    StreakAchievement,
)


# Basarim ve sosyal modulunun tum ozelliklerini 2 JSON veritabaniyla calistirir
def run_demo(
    game_json_path: str | Path | None = None,
    player_json_path: str | Path | None = None,
) -> dict:
    # Dosya yolu verilmezse kalici JSON verilerini ezmemek icin gecici dizin kullan
    if game_json_path is None and player_json_path is None:
        with tempfile.TemporaryDirectory() as gecici_dizin:
            return run_demo(
                game_json_path=Path(gecici_dizin) / "game_achievements.json",
                player_json_path=Path(gecici_dizin) / "player_achievements.json",
            )

    repo_dir = Path(__file__).resolve().parent / "repository"
    game_path = Path(game_json_path) if game_json_path is not None else repo_dir / "game_achievements.json"
    player_path = Path(player_json_path) if player_json_path is not None else repo_dir / "player_achievements.json"

    game_path.parent.mkdir(parents=True, exist_ok=True)
    game_path.write_text("{}", encoding="utf-8")
    player_path.write_text("{}", encoding="utf-8")

    # Diger modullerden okunan dis oyun ve oyuncu kimlikleri
    external_games = ["game_space_ops", "game_fantasy"]
    external_players = ["usr_101", "usr_202", "usr_303", "usr_404"]

    game_repo = AchievementRepository(json_path=game_path)
    player_repo = PlayerAchievementRepository(json_path=player_path)
    ach_service = AchievementService(game_repo, player_repo)
    social_service = SocialAchievementService(game_repo, player_repository=player_repo)

    # 6 haneli benzersiz basarim ID'leriyle basarimlarin tanimlanmasi
    st_p1 = ach_service.define_achievement(StoryAchievement, external_players[0], external_games[0], 20, target_chapter=1)
    sk_p1 = ach_service.define_achievement(SkillAchievement, external_players[0], external_games[0], 35, required_count=10)
    se_p1 = ach_service.define_achievement(
        SecretAchievement, external_players[0], external_games[0], 50, secret_code="NEBULA-7", title="Gizli Galaksi"
    )
    co_p1 = ach_service.define_achievement(
        CollectionAchievement, external_players[0], external_games[1], 40, required_items=["core", "blade"]
    )
    so_p2 = ach_service.define_achievement(SocialAchievement, external_players[1], external_games[0], 25, required_friends=1)
    ev_p2 = ach_service.define_achievement(
        EventAchievement, external_players[1], external_games[0], 30, event_code="W26", required_score=200, bonus_multiplier=1.5
    )
    sr_p3 = ach_service.define_achievement(StreakAchievement, external_players[2], external_games[0], 45, target_streak=3)
    st_p4 = ach_service.define_achievement(StoryAchievement, external_players[3], external_games[1], 15, target_chapter=2)

    # Gizli basarimin acilmadan once basliginin gizli oldugunu gosterme
    print("Gizli basarim (kilitli iken):", se_p1.get_summary())

    # Arkadas ekleme, cikarma ve sosyal basarim acma
    social_service.add_friend(external_players[1], external_players[0])
    social_service.add_friend(external_players[1], external_players[2])
    social_service.remove_friend(external_players[1], external_players[2])
    social_service.sync_social_achievements(external_players[1], game_id=external_games[0])

    # Basarim acma, koleksiyon tamamlama ve geri alma islemleri
    co_p1.add_collected_item("core")
    co_p1.add_collected_item("blade")
    ach_service.unlock_achievement(st_p1.achievement_id, 1, player_id=external_players[0], game_id=external_games[0])
    ach_service.unlock_achievement(se_p1.achievement_id, "NEBULA-7", player_id=external_players[0], game_id=external_games[0])
    ach_service.unlock_achievement(co_p1.achievement_id, co_p1.collected_items, player_id=external_players[0], game_id=external_games[1])
    ach_service.unlock_achievement(ev_p2.achievement_id, 250, player_id=external_players[1], game_id=external_games[0])
    ach_service.unlock_achievement(sr_p3.achievement_id, 3, player_id=external_players[2], game_id=external_games[0])
    ach_service.unlock_achievement(st_p4.achievement_id, 2, player_id=external_players[3], game_id=external_games[1])
    ach_service.revoke_achievement(st_p4.achievement_id, player_id=external_players[3], game_id=external_games[1])

    # Oturum ilerleme guncellemesi ornegi
    prog = AchievementProgress("999001", external_players[0], external_games[0], target=30, points=15)
    ach_service.update_progress_from_session(external_players[0], external_games[0], 30, progress_records=[prog])

    # Paylasim ve sosyal akis
    social_service.share_achievement(se_p1.achievement_id, note="Gizli bolum acildi!", player_id=external_players[0], game_id=external_games[0])

    print("\n=== Polimorfik Basarim Ozetleri ===")
    for item in game_repo.get_all():
        print(item.get_summary())

    print("\n=== 1. JSON (game_id -> [6 haneli basarim ID'leri]) ===")
    print(game_repo.read_game_achievements())

    print("\n=== 2. JSON (player_id -> {game_id: [kazanilan basarim ID'leri]}) ===")
    print(player_repo.read_all())

    print("\n=== Oyuncu Toplam Puanlari ve Ilk 3 Liderlik Tablosu ===")
    for pid in external_players:
        print(pid, "toplam puan:", ach_service.calculate_player_points(pid, extra_records=[prog]))
    top_three = ach_service.get_top_players(limit=3, extra_records=[prog])
    for row in top_three:
        print(row)

    return {
        "game_achievements": game_repo.read_game_achievements(),
        "player_achievements": player_repo.read_all(),
        "top_three": top_three,
        "friends_of_p2": social_service.get_friends(external_players[1]),
        "feed_count": len(social_service.get_feed()),
        "skill_id": sk_p1.achievement_id,
        "skill_status": sk_p1.status,
        "social_id": so_p2.achievement_id,
    }


if __name__ == "__main__":
    run_demo()
