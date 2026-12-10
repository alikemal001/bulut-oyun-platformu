from app.modules.module_4.models.achievement import StoryAchievement
from app.modules.module_4.models.progress import AchievementProgress
from app.modules.module_4.repository.game_repository import AchievementRepository
from app.modules.module_4.repository.player_repository import PlayerAchievementRepository
from app.modules.module_4.service.achievement_service import AchievementService


# Diger modullerden gelen game_id ve player_id ile oturum->basarim entegrasyonunu calistirir
def run_integration() -> list[dict]:
    # Katalog ve oturum modullerinden okundugu varsayilan dis ID'ler
    player_1 = "usr_101"
    player_2 = "usr_202"
    game_1 = "game_space_ops"

    game_repo = AchievementRepository(persist=False)
    player_repo = PlayerAchievementRepository(persist=False)
    service = AchievementService(game_repo, player_repo)

    st_1 = service.define_achievement(StoryAchievement, player_1, game_1, 20, target_chapter=1)
    service.define_achievement(StoryAchievement, player_2, game_1, 20, target_chapter=2)
    service.unlock_achievement(st_1.achievement_id, 1, player_id=player_1, game_id=game_1)

    progress_records = [
        AchievementProgress("100001", player_1, game_1, target=30, points=10),
        AchievementProgress("100002", player_1, game_1, target=60, points=50),
        AchievementProgress("100001", player_2, game_1, target=30, points=10),
    ]

    # Tamamlanan oturum surelerinin basarim ilerlemesini guncellemesi
    service.update_progress_from_session(player_1, game_1, duration_minutes=30, progress_records=progress_records)
    service.update_progress_from_session(player_1, game_1, duration_minutes=30, progress_records=progress_records)
    service.update_progress_from_session(player_2, game_1, duration_minutes=15, progress_records=progress_records)

    print("Oyun basarimlari (game_id -> IDs):", game_repo.read_game_achievements())
    print("Oyuncu kazanimlari (player_id -> {game_id: IDs}):", player_repo.read_all())

    leaderboard = service.generate_leaderboard(game_id=game_1, extra_records=progress_records)
    for row in leaderboard:
        print(row)
    return leaderboard


if __name__ == "__main__":
    run_integration()
