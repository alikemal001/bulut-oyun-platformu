# Kimlik degerini metne cevirip bos olmadigini dogrular.
def _normalize_id(value: str | int, field_name: str) -> str:
    if value is None or isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError(f"{field_name} gecersiz.")
    cleaned = str(value).strip()
    if not cleaned:
        raise ValueError(f"{field_name} bos olamaz.")
    return cleaned


# Basarim kayitlarini bellekte saklayan ve sorgulayan depo sinifidir.
class AchievementRepository:
    # Depoyu istege bagli baslangic kayitlariyla olusturur.
    def __init__(self, records: list | None = None) -> None:
        self._records: list = []
        if records is not None:
            for item in records:
                self.add(item)

    # Yeni bir basarim kaydini ayni anahtarla cakismayacak sekilde ekler.
    def add(self, item) -> None:
        key = self._record_key(item)
        if any(self._record_key(existing) == key for existing in self._records):
            raise ValueError(
                f"Kayit zaten mevcut: {key[0]} ({key[1]} / {key[2]})"
            )
        self._records.append(item)

    # Basarim kimligine (ve istege bagli oyuncu/oyun kimligine) gore kayit dondurur.
    def get_by_id(
        self,
        achievement_id: str,
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ):
        clean_ach_id = self._normalize_id(achievement_id, "achievement_id")
        clean_player_id = self._normalize_id(player_id, "player_id") if player_id is not None else None
        clean_game_id = self._normalize_id(game_id, "game_id") if game_id is not None else None

        for item in self._records:
            ach_id, pid, gid = self._record_key(item)
            if ach_id != clean_ach_id:
                continue
            if clean_player_id is not None and pid != clean_player_id:
                continue
            if clean_game_id is not None and gid != clean_game_id:
                continue
            return item
        return None

    # Tum basarim kayitlarinin kopyasini dondurur.
    def get_all(self) -> list:
        return list(self._records)

    # Belirli bir oyuncuya ait tum basarim kayitlarini dondurur.
    def get_by_player(self, player_id: str | int) -> list:
        clean_player_id = self._normalize_id(player_id, "player_id")
        return [
            item
            for item in self._records
            if self._normalize_id(item.player_id, "player_id") == clean_player_id
        ]

    # Belirli bir oyuna ait tum basarim kayitlarini dondurur.
    def get_by_game(self, game_id: str | int) -> list:
        clean_game_id = self._normalize_id(game_id, "game_id")
        return [
            item
            for item in self._records
            if self._normalize_id(item.game_id, "game_id") == clean_game_id
        ]

    # Belirtilen kaydi depodan siler; bulunursa True dondurur.
    def remove(
        self,
        achievement_id: str,
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ) -> bool:
        target = self.get_by_id(achievement_id, player_id=player_id, game_id=game_id)
        if target is None:
            return False
        self._records.remove(target)
        return True

    # Kaydin benzersiz (achievement_id, player_id, game_id) anahtarini uretir.
    @staticmethod
    def _record_key(item) -> tuple[str, str, str]:
        return (
            _normalize_id(item.achievement_id, "achievement_id"),
            _normalize_id(item.player_id, "player_id"),
            _normalize_id(item.game_id, "game_id"),
        )

    _normalize_id = staticmethod(_normalize_id)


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
            if self._normalize_id(item.player_id, "player_id") == clean_player_id
            and (
                clean_game_id is None
                or self._normalize_id(item.game_id, "game_id") == clean_game_id
            )
        ]

        unlocked_items = [item for item in filtered if self._is_unlocked(item)]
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
            self._normalize_id(item.player_id, "player_id")
            for item in self.records
            if clean_game_id is None
            or self._normalize_id(item.game_id, "game_id") == clean_game_id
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
        game_items = [
            item
            for item in self.records
            if self._normalize_id(item.game_id, "game_id") == clean_game_id
        ]
        unlocked_items = [item for item in game_items if self._is_unlocked(item)]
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

    _normalize_id = staticmethod(_normalize_id)

    # Hem AchievementBase (status) hem AchievementProgress (unlocked) icin kilit durumunu kontrol eder.
    @staticmethod
    def _is_unlocked(item) -> bool:
        if hasattr(item, "is_unlocked") and callable(item.is_unlocked):
            return bool(item.is_unlocked())
        if hasattr(item, "status"):
            return getattr(item, "status", None) == "unlocked"
        return bool(getattr(item, "unlocked", False))