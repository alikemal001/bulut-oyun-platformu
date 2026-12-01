# Basarim kayitlarina gore oyuncu ozetleri ve siralama uretir.
class AchievementLeaderboard:
    # Basarim kayit listesini saklayarak liderlik tablosu olusturur.
    def __init__(self, records: list) -> None:
        self.records = list(records)

    # Belirli bir oyuncunun puan ve tamamlanma ozetini hesaplar.
    def player_summary(self, player_id: str | int, game_id: str | int | None = None) -> dict:
        clean_player_id = self._normalize_id(player_id, "player_id")
        clean_game_id = self._normalize_id(game_id, "game_id") if game_id is not None else None

        filtered = [
            item
            for item in self.records
            if item.player_id == clean_player_id
            and (clean_game_id is None or item.game_id == clean_game_id)
        ]

        unlocked_items = [item for item in filtered if getattr(item, "status", None) == "unlocked"]
        total_points = sum(item.points for item in unlocked_items)
        total_count = len(filtered)
        unlocked_count = len(unlocked_items)
        completion_pct = round((unlocked_count / total_count) * 100, 1) if total_count else 0.0

        return {
            "player_id": clean_player_id,
            "game_id": clean_game_id,
            "points": total_points,
            "unlocked_count": unlocked_count,
            "total_count": total_count,
            "completion_pct": completion_pct,
        }

    # Oyuncularin puan ve acilan basarim sayisina gore siralamasini dondurur.
    def rankings(self, game_id: str | int | None = None) -> list[dict]:
        clean_game_id = self._normalize_id(game_id, "game_id") if game_id is not None else None
        players = sorted({
            item.player_id
            for item in self.records
            if clean_game_id is None or item.game_id == clean_game_id
        })

        board = [self.player_summary(pid, game_id=clean_game_id) for pid in players]
        board.sort(key=lambda entry: (-entry["points"], -entry["unlocked_count"], entry["player_id"]))

        for rank, entry in enumerate(board, start=1):
            entry["rank"] = rank

        return board

    # Liderlik tablosundaki en yuksek puanli oyuncuyu dondurur.
    def top_player(self, game_id: str | int | None = None) -> dict | None:
        board = self.rankings(game_id=game_id)
        return board[0] if board else None

    # Belirli bir oyun icin toplam basarim ve puan istatistigi dondurur.
    def game_stats(self, game_id: str | int) -> dict:
        clean_game_id = self._normalize_id(game_id, "game_id")
        game_items = [item for item in self.records if item.game_id == clean_game_id]
        unlocked_items = [item for item in game_items if getattr(item, "status", None) == "unlocked"]
        total_points = sum(item.points for item in unlocked_items)

        return {
            "game_id": clean_game_id,
            "total_records": len(game_items),
            "unlocked_records": len(unlocked_items),
            "total_points": total_points,
        }

    # Verilen sira numarasina gore oyuncu kaydini dondurur.
    def by_rank(self, rank: int, game_id: str | int | None = None) -> dict | None:
        if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
            raise ValueError("rank pozitif bir tam sayi olmalidir.")
        board = self.rankings(game_id=game_id)
        for entry in board:
            if entry["rank"] == rank:
                return entry
        return None

    # Verilen repository kayitlarindan liderlik tablosu nesnesi uretir.
    @classmethod
    def from_repository(cls, repository) -> "AchievementLeaderboard":
        return cls(repository.get_all())

    # Kimlik degerini metne cevirip bos olmadigini dogrular.
    @staticmethod
    def _normalize_id(value: str | int, field_name: str) -> str:
        if value is None or isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ValueError(f"{field_name} gecersiz.")
        cleaned = str(value).strip()
        if not cleaned:
            raise ValueError(f"{field_name} bos olamaz.")
        return cleaned