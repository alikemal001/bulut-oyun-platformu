from datetime import datetime
from pathlib import Path

from app.modules.module_4.models.base import AchievementBase
from app.modules.module_4.repository.game_repository import JsonRepositoryBase


# Oyuncularin kazandigi basarimlari player_id -> {game_id: {basarim_id: detay}} veya [basarim_id] biciminde yonetir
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
        self._friends: dict[str, list[str]] = {}
        self._data: dict[str, dict[str, dict | list[str]]] = (
            self._read_json_dict() if self._persist else {}
        )
        if self._persist:
            self._friends = self._read_friends_from_disk()

    # Oyuncunun belirli bir oyunda kazandigi basarimi (varsa puan/tur detaylariyla) JSON dosyasina kaydeder
    def record_unlocked(
        self,
        player_id: str | int,
        game_id: str | int,
        achievement_id: str,
        details: dict | None = None,
    ) -> None:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        gid = AchievementBase._normalize_id(game_id, "game_id")
        aid = AchievementBase._normalize_id(achievement_id, "achievement_id")
        if self._persist:
            self._data = self._read_json_dict()
        player_games = self._data.setdefault(pid, {})

        if details is not None:
            # Detay bilgisi verildiyse oyuncu_id -> {oyun_id -> {basarim_id: {puan, tur, ...}}} biciminde sakla
            mevcut = player_games.get(gid)
            if isinstance(mevcut, list):
                mevcut = {eski_id: {"achievement_id": eski_id, "status": "unlocked"} for eski_id in mevcut}
                player_games[gid] = mevcut
            elif mevcut is None:
                mevcut = {}
                player_games[gid] = mevcut
            if aid in mevcut:
                raise ValueError(f"Basarim zaten kazanilmis: {aid} ({pid} / {gid})")
            kayit = dict(details)
            kayit.setdefault("achievement_id", aid)
            kayit.setdefault("status", "unlocked")
            kayit.setdefault("unlocked_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            mevcut[aid] = kayit
        else:
            mevcut = player_games.get(gid)
            if isinstance(mevcut, dict):
                if aid in mevcut:
                    raise ValueError(f"Basarim zaten kazanilmis: {aid} ({pid} / {gid})")
                mevcut[aid] = {"achievement_id": aid, "status": "unlocked"}
            else:
                unlocked_list = player_games.setdefault(gid, [])
                if aid in unlocked_list:
                    raise ValueError(f"Basarim zaten kazanilmis: {aid} ({pid} / {gid})")
                unlocked_list.append(aid)

        if self._persist:
            self._write_json_dict(self._build_disk_payload())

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
        if isinstance(player_games[gid], dict):
            del player_games[gid][aid]
        else:
            player_games[gid].remove(aid)
        if not player_games[gid]:
            del player_games[gid]
        if not player_games:
            del self._data[pid]
        if self._persist:
            self._write_json_dict(self._build_disk_payload())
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

    # Belirli bir oyuncunun (veya oyuncunun belirli bir oyundaki) kazandigi basarim ID'lerini okur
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

    # Oyuncunun kazandigi basarimlarin puan/tur detaylarini ham sozluk yapisiyla dondurur
    def get_player_achievement_details(
        self,
        player_id: str | int,
        game_id: str | int | None = None,
    ) -> dict:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        source = self._read_json_dict() if self._persist else self._data
        player_games = source.get(pid, {})
        if game_id is not None:
            gid = AchievementBase._normalize_id(game_id, "game_id")
            kayit = player_games.get(gid, {})
            if isinstance(kayit, dict):
                return {aid: dict(detay) for aid, detay in kayit.items()}
            return {aid: {"achievement_id": aid, "status": "unlocked"} for aid in kayit}
        sonuc = {}
        for gid, kayit in player_games.items():
            if isinstance(kayit, dict):
                sonuc[gid] = {aid: dict(detay) for aid, detay in kayit.items()}
            else:
                sonuc[gid] = {aid: {"achievement_id": aid, "status": "unlocked"} for aid in kayit}
        return sonuc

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
        sonuc: dict[str, dict[str, list[str]]] = {}
        for pid, games in source.items():
            sonuc[pid] = {
                gid: list(kayit.keys()) if isinstance(kayit, dict) else list(kayit)
                for gid, kayit in games.items()
            }
        return sonuc

    # Kayitli arkadas listelerini {player_id: [friend_ids]} biciminde okur
    def get_friends_map(self) -> dict[str, list[str]]:
        source = self._read_friends_from_disk() if self._persist else self._friends
        return {pid: list(fids) for pid, fids in source.items()}

    # Arkadas haritasini dogrulayarak bellege ve (persist=True ise) JSON dosyasina kaydeder
    def save_friends_map(self, friends_map: dict[str, set[str] | list[str]]) -> None:
        if not isinstance(friends_map, dict):
            raise ValueError("friends_map bir sozluk olmalidir.")
        cleaned: dict[str, list[str]] = {}
        for pid, fids in friends_map.items():
            clean_pid = AchievementBase._normalize_id(pid, "player_id")
            clean_fids = sorted({
                AchievementBase._normalize_id(fid, "friend_id")
                for fid in fids
            })
            if clean_fids:
                cleaned[clean_pid] = clean_fids
        if self._persist:
            self._data = self._read_json_dict()
        self._friends = cleaned
        if self._persist:
            self._write_json_dict(self._build_disk_payload())

    # Disk kaydi icin oyuncu kazanimlarini ve varsa _friends blogunu birlestirir
    def _build_disk_payload(self) -> dict:
        payload: dict = dict(self._data)
        if self._friends:
            payload["_friends"] = {pid: list(fids) for pid, fids in self._friends.items()}
        return payload

    # JSON dosyasindaki _friends blogunu okuyup dogrular
    def _read_friends_from_disk(self) -> dict[str, list[str]]:
        import json

        if not self._json_path.exists():
            return {}
        try:
            raw = json.loads(self._json_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{self._json_path.name} gecerli JSON degil.") from exc
        if not isinstance(raw, dict):
            return {}
        raw_friends = raw.get("_friends", {})
        if not isinstance(raw_friends, dict):
            raise ValueError("_friends alani sozluk olmalidir.")
        cleaned: dict[str, list[str]] = {}
        for pid, fids in raw_friends.items():
            if not isinstance(fids, list):
                raise ValueError("Her _friends degeri liste olmalidir.")
            clean_pid = AchievementBase._normalize_id(pid, "player_id")
            cleaned[clean_pid] = sorted({
                AchievementBase._normalize_id(fid, "friend_id") for fid in fids
            })
        return cleaned

    # JSON kok sozlugunu {player_id: {game_id: [ids] veya {id: detay}}} semasina gore dogrular
    def _validate_payload(self, raw: dict) -> dict[str, dict[str, dict | list[str]]]:
        cleaned: dict[str, dict[str, dict | list[str]]] = {}
        for pid, games in raw.items():
            if pid == "_friends":
                if not isinstance(games, dict):
                    raise ValueError("_friends alani sozluk olmalidir.")
                continue
            if not isinstance(games, dict):
                raise ValueError("Her player_id degeri oyun sozlugu olmalidir.")
            clean_pid = AchievementBase._normalize_id(pid, "player_id")
            clean_games: dict[str, dict | list[str]] = {}
            for gid, kayit in games.items():
                clean_gid = AchievementBase._normalize_id(gid, "game_id")
                if isinstance(kayit, list):
                    clean_games[clean_gid] = [
                        AchievementBase._normalize_id(aid, "achievement_id") for aid in kayit
                    ]
                elif isinstance(kayit, dict):
                    clean_detaylar: dict[str, dict] = {}
                    for aid, detay in kayit.items():
                        if not isinstance(detay, dict):
                            raise ValueError("Her basarim detayi sozluk olmalidir.")
                        clean_aid = AchievementBase._normalize_id(aid, "achievement_id")
                        clean_detaylar[clean_aid] = dict(detay)
                    clean_games[clean_gid] = clean_detaylar
                else:
                    raise ValueError("Her game_id degeri basarim ID listesi veya detay sozlugu olmalidir.")
            cleaned[clean_pid] = clean_games
        return cleaned

