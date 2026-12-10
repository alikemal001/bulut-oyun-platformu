from pathlib import Path

from app.modules.module_4.models.base import AchievementBase
from app.modules.module_4.repository.game_repository import JsonRepositoryBase


# Oyuncularin kazandigi basarimlari player_id -> {game_id: [basarim_idleri]} biciminde yonetir
class PlayerAchievementRepository(JsonRepositoryBase):
    DEFAULT_JSON_PATH = Path(__file__).resolve().parent / "player_achievements.json"

    # Oyuncu basarim deposunu hedef JSON dosya yoluyla baslatir
    def __init__(
        self,
        json_path: str | Path | None = None,
        persist: bool = True,
    ) -> None:
        super().__init__(
            json_path=json_path if json_path is not None else self.DEFAULT_JSON_PATH,
            persist=persist,
        )
        self._data: dict[str, dict[str, list[str]]] = (
            self._read_json_dict() if self._persist else {}
        )

    # Oyuncunun belirli bir oyunda kazandigi basarimi JSON dosyasina kaydeder
    def record_unlocked(
        self,
        player_id: str | int,
        game_id: str | int,
        achievement_id: str,
    ) -> None:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        gid = AchievementBase._normalize_id(game_id, "game_id")
        aid = AchievementBase._normalize_id(achievement_id, "achievement_id")
        if self._persist:
            self._data = self._read_json_dict()
        player_games = self._data.setdefault(pid, {})
        unlocked_list = player_games.setdefault(gid, [])
        if aid in unlocked_list:
            raise ValueError(f"Basarim zaten kazanilmis: {aid} ({pid} / {gid})")
        unlocked_list.append(aid)
        if self._persist:
            self._write_json_dict(self._data)

    # Geri alinan basarimi oyuncunun kazanilmis kayitlarindan cikarir
    def revoke_unlocked(
        self,
        player_id: str | int,
        game_id: str | int,
        achievement_id: str,
    ) -> bool:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        gid = AchievementBase._normalize_id(game_id, "game_id")
        aid = AchievementBase._normalize_id(achievement_id, "achievement_id")
        if self._persist:
            self._data = self._read_json_dict()
        player_games = self._data.get(pid)
        if not player_games or gid not in player_games or aid not in player_games[gid]:
            return False
        player_games[gid].remove(aid)
        if not player_games[gid]:
            del player_games[gid]
        if not player_games:
            del self._data[pid]
        if self._persist:
            self._write_json_dict(self._data)
        return True

    # Oyuncunun belirtilen oyundaki basarimi daha once kazanip kazanmadigini kontrol eder
    def has_unlocked(
        self,
        player_id: str | int,
        game_id: str | int,
        achievement_id: str,
    ) -> bool:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        gid = AchievementBase._normalize_id(game_id, "game_id")
        aid = AchievementBase._normalize_id(achievement_id, "achievement_id")
        data = self.read_all()
        return aid in data.get(pid, {}).get(gid, [])

    # Belirli bir oyuncunun (veya oyuncunun belirli bir oyundaki) kazandigi basarimlari okur
    def get_player_achievements(
        self,
        player_id: str | int,
        game_id: str | int | None = None,
    ) -> dict[str, list[str]] | list[str]:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        data = self.read_all()
        player_games = data.get(pid, {})
        if game_id is not None:
            gid = AchievementBase._normalize_id(game_id, "game_id")
            return list(player_games.get(gid, []))
        return {gid: list(ids) for gid, ids in player_games.items()}

    # Belirli bir basarim ID'sini kazanan tum oyuncularin sirali listesini dondurur
    def get_unlockers(
        self,
        achievement_id: str,
        game_id: str | int | None = None,
    ) -> list[str]:
        aid = AchievementBase._normalize_id(achievement_id, "achievement_id")
        clean_gid = (
            AchievementBase._normalize_id(game_id, "game_id")
            if game_id is not None
            else None
        )
        data = self.read_all()
        holders: list[str] = []
        for pid, games in data.items():
            for gid, ids in games.items():
                if clean_gid is not None and gid != clean_gid:
                    continue
                if aid in ids and pid not in holders:
                    holders.append(pid)
        return sorted(holders)

    # Tum oyuncularin {player_id: {game_id: [basarim_idleri]}} kayitlarini okur
    def read_all(self) -> dict[str, dict[str, list[str]]]:
        source = self._read_json_dict() if self._persist else self._data
        return {
            pid: {gid: list(ids) for gid, ids in games.items()}
            for pid, games in source.items()
        }

    # JSON kok sozlugunu {player_id: {game_id: [basarim_idleri]}} semasina gore dogrular
    def _validate_payload(self, raw: dict) -> dict[str, dict[str, list[str]]]:
        cleaned: dict[str, dict[str, list[str]]] = {}
        for pid, games in raw.items():
            if not isinstance(games, dict):
                raise ValueError("Her player_id degeri oyun sozlugu olmalidir.")
            clean_pid = AchievementBase._normalize_id(pid, "player_id")
            clean_games: dict[str, list[str]] = {}
            for gid, ids in games.items():
                if not isinstance(ids, list):
                    raise ValueError("Her game_id degeri basarim ID listesi olmalidir.")
                clean_games[AchievementBase._normalize_id(gid, "game_id")] = [
                    AchievementBase._normalize_id(aid, "achievement_id") for aid in ids
                ]
            cleaned[clean_pid] = clean_games
        return cleaned
