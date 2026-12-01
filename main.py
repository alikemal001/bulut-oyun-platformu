from progress import AchievementProgress
from NYP.repository import AchievementLeaderboard

# Dış modülden geldiğini varsaydığımız ID'ler
PLAYER_1 = "usr_101"
PLAYER_2 = "usr_202"
GAME_1 = "game_space_ops"

records = [
    AchievementProgress("first_blood", PLAYER_1, GAME_1, target=1, points=10),
    AchievementProgress("hunter_10", PLAYER_1, GAME_1, target=10, points=50),
    AchievementProgress("first_blood", PLAYER_2, GAME_1, target=1, points=10),
    AchievementProgress("hunter_10", PLAYER_2, GAME_1, target=10, points=50),
]

# İlerleme simülasyonu
records[0].add_progress(1)   # PLAYER_1 ilk başarımı açtı (10 puan)
records[1].add_progress(4)   # 4/10 ilerleme
records[1].add_progress(6)   # 10/10 tamamlandı, kilit açıldı (50 puan)
records[1].add_progress(2)   # Zaten açık -> tekrar puan/kilit tetiklemez

records[2].add_progress(1)   # PLAYER_2 ilk başarımı açtı (10 puan)
records[3].add_progress(7)   # 7/10 ilerleme, henüz kilitlenmedi

board = AchievementLeaderboard(records)
for row in board.rankings(game_id=GAME_1):
    print(row)