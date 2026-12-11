import json
from datetime import datetime
from pathlib import Path

from app.modules.module_4.models.achievement import SocialAchievement
from app.modules.module_4.models.base import AchievementBase
from app.modules.module_4.repository.game_repository import AchievementRepository
from app.modules.module_4.repository.player_repository import PlayerAchievementRepository
from app.modules.module_4.service.achievement_service import AchievementLeaderboard, AchievementService


# Arkadas listesi yonetimi, basarim acma ve sosyal akis paylasimini yoneten servis sinifidir
class SocialAchievementService:
    DEFAULT_SHARED_JSON_PATH = Path(__file__).resolve().parents[1] / "repository" / "shared_achievements.json"

    # Basarim deposu, oyuncu kazanim deposu ve paylasim JSON yoluyla servisi baslatir
    def __init__(
        self,
        repository: AchievementRepository,
        player_repository: PlayerAchievementRepository | None = None,
        feed_json_path: str | Path | None = None,
        persist_feed: bool | None = None,
    ) -> None:
        if not isinstance(repository, AchievementRepository):
            raise TypeError("Gecerli bir AchievementRepository nesnesi bekleniyor.")
        if player_repository is not None and not isinstance(
            player_repository, PlayerAchievementRepository
        ):
            raise TypeError("Gecerli bir PlayerAchievementRepository nesnesi bekleniyor.")
        self._repository = repository
        self._player_repository = player_repository
        self._persist_feed = (
            bool(persist_feed)
            if persist_feed is not None
            else bool(getattr(repository, "_persist", False))
        )
        if feed_json_path is not None:
            self._feed_json_path = Path(str(feed_json_path).strip())
        else:
            self._feed_json_path = repository.json_path.parent / "shared_achievements.json"
        self._friends: dict[str, set[str]] = {}
        if self._player_repository is not None:
            for pid, fids in self._player_repository.get_friends_map().items():
                self._friends[pid] = set(fids)
        self._feed: list[dict] = self._read_feed_from_disk() if self._persist_feed else []

    # Iki oyuncu arasinda karsilikli arkadaslik iliskisi ekler ve depoya kaydeder
    def add_friend(self, player_id: str | int, friend_id: str | int) -> bool:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        fid = AchievementBase._normalize_id(friend_id, "friend_id")
        if pid == fid:
            raise ValueError("Oyuncu kendisini arkadas olarak ekleyemez.")
        player_friends = self._friends.setdefault(pid, set())
        if fid in player_friends:
            return False
        player_friends.add(fid)
        self._friends.setdefault(fid, set()).add(pid)
        if self._player_repository is not None:
            self._player_repository.save_friends_map(self._friends)
        return True

    # Iki oyuncu arasindaki arkadaslik iliskisini kaldirir ve depoya kaydeder
    def remove_friend(self, player_id: str | int, friend_id: str | int) -> bool:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        fid = AchievementBase._normalize_id(friend_id, "friend_id")
        if pid not in self._friends or fid not in self._friends[pid]:
            return False
        self._friends[pid].remove(fid)
        if fid in self._friends and pid in self._friends[fid]:
            self._friends[fid].remove(pid)
        if self._player_repository is not None:
            self._player_repository.save_friends_map(self._friends)
        return True

    # Belirli bir oyuncunun sirali arkadas listesini dondurur
    def get_friends(self, player_id: str | int) -> list[str]:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        return sorted(self._friends.get(pid, set()))

    # Iki oyuncunun arkadas olup olmadigini kontrol eder
    def are_friends(self, player_id: str | int, friend_id: str | int) -> bool:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        fid = AchievementBase._normalize_id(friend_id, "friend_id")
        return fid in self._friends.get(pid, set())

    # Ilerleme kosulu saglanmissa basarimi acar, JSON'a yazar ve sosyal akisa ekler
    def try_unlock(
        self,
        achievement_id: str,
        progress_value: int | str | list[str],
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ) -> bool:
        item = self._repository.get_by_id(
            achievement_id, player_id=player_id, game_id=game_id
        )
        if item is None or not hasattr(item, "evaluate_unlock_condition"):
            return False
        if getattr(item, "status", None) in ("unlocked", "revoked") or getattr(
            item, "unlocked", False
        ):
            return False
        if not item.evaluate_unlock_condition(progress_value):
            return False
        AchievementService.apply_unlock_and_persist(item, self._player_repository)
        self._repository.save_state()
        self._append_feed_event(
            item, action="unlocked", points=AchievementLeaderboard._awarded_points(item)
        )
        return True

    # Oyuncunun arkadas sayisina gore kendi veya oyuna tanimli sosyal basarimlarini otomatik kontrol edip acar
    def sync_social_achievements(
        self, player_id: str | int, game_id: str | int | None = None
    ) -> list[str]:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        clean_gid = (
            AchievementBase._normalize_id(game_id, "game_id")
            if game_id is not None
            else None
        )
        friend_count = len(self.get_friends(pid))
        unlocked_ids: list[str] = []
        # Oncelikle oyuncunun kendi kaydini, yoksa system sablonunu, yoksa ilk kaydi tercih et
        gorulen_sablonlar: dict[tuple[str, str], SocialAchievement] = {}
        for item in self._repository.get_all():
            if not isinstance(item, SocialAchievement):
                continue
            if clean_gid is not None and item.game_id != clean_gid:
                continue
            anahtar = (item.game_id, item.achievement_id)
            mevcut = gorulen_sablonlar.get(anahtar)
            if item.player_id == pid or mevcut is None:
                gorulen_sablonlar[anahtar] = item
            elif mevcut.player_id != pid and item.player_id == "system":
                gorulen_sablonlar[anahtar] = item

        for item in gorulen_sablonlar.values():
            hedef = item
            if hedef.player_id != pid:
                if self._player_repository is not None and self._player_repository.has_unlocked(
                    pid, hedef.game_id, hedef.achievement_id
                ):
                    continue
                if not hedef.evaluate_unlock_condition(friend_count):
                    continue
                veri = hedef.to_dict()
                veri["player_id"] = pid
                veri["status"] = "locked"
                hedef = SocialAchievement.from_dict(veri)
                self._repository.add(hedef)
            if self.try_unlock(
                hedef.achievement_id, friend_count, player_id=pid, game_id=hedef.game_id
            ):
                unlocked_ids.append(hedef.achievement_id)
        return unlocked_ids

    # Oyuncunun belirli bir basarimini (veya sure hedefini) sosyal akista paylasir ve JSON'a kaydeder
    def share_achievement(
        self,
        achievement_id: str,
        note: str = "",
        player_id: str | int | None = None,
        game_id: str | int | None = None,
        only_unlocked: bool = False,
    ) -> dict | None:
        item = self._repository.get_by_id(
            achievement_id, player_id=player_id, game_id=game_id
        )
        clean_aid = AchievementBase._normalize_id(achievement_id, "achievement_id")
        clean_pid = (
            AchievementBase._normalize_id(player_id, "player_id")
            if player_id is not None
            else None
        )
        clean_gid = (
            AchievementBase._normalize_id(game_id, "game_id")
            if game_id is not None
            else None
        )
        if item is None:
            for prog in self._repository.progress_records:
                if prog.achievement_id != clean_aid:
                    continue
                if clean_pid is not None and prog.player_id != clean_pid:
                    continue
                if clean_gid is not None and prog.game_id != clean_gid:
                    continue
                item = prog
                break
        if item is None and clean_pid is not None and self._player_repository is not None:
            oyuncu_oyunlari = self._player_repository.get_player_achievements(clean_pid)
            for gid, ach_ids in oyuncu_oyunlari.items():
                if clean_gid is not None and gid != clean_gid:
                    continue
                if clean_aid in ach_ids:
                    from app.modules.module_4.service.achievement_service import _PersistedUnlockRecord

                    detaylar = self._player_repository.get_player_achievement_details(
                        clean_pid, game_id=gid
                    )
                    puan = detaylar.get(clean_aid, {}).get("points", 0)
                    item = _PersistedUnlockRecord(clean_aid, clean_pid, gid, puan)
                    break
        if item is None:
            if only_unlocked and self._repository.get_by_id(clean_aid, game_id=clean_gid) is not None:
                raise ValueError("Yalnızca kilidi açılmış başarımlar sosyal akışta paylaşılabilir.")
            return None
        if only_unlocked and not AchievementLeaderboard._is_unlocked(item):
            raise ValueError("Yalnızca kilidi açılmış başarımlar sosyal akışta paylaşılabilir.")
        clean_note = note.strip() if isinstance(note, str) else ""
        return self._append_feed_event(item, action="shared", note=clean_note)

    # Belirli bir oyuncu icin sosyal akis kayitlarini dondurur
    def get_player_feed(self, player_id: str | int) -> list[dict]:
        clean_id = AchievementBase._normalize_id(player_id, "player_id")
        return [entry for entry in self.get_feed() if entry["player_id"] == clean_id]

    # Tum sosyal akis kayitlarini (kaliciysa diskten guncelleyerek) dondurur
    def get_feed(self) -> list[dict]:
        if self._persist_feed:
            self._feed = self._read_feed_from_disk()
        return list(self._feed)

    # Basarim veya paylasim olayini ortak bicimde sosyal akis listesine ekler ve diske yazar
    def _append_feed_event(self, item, action: str, **extra) -> dict:
        if self._persist_feed:
            self._feed = self._read_feed_from_disk()
        event = {
            "player_id": str(item.player_id).strip(),
            "game_id": str(item.game_id).strip(),
            "achievement_id": item.achievement_id,
            "action": action,
            "shared_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **extra,
        }
        self._feed.append(event)
        if self._persist_feed:
            self._write_feed_to_disk()
        return event

    # shared_achievements.json dosyasindan kayitli paylasim/akis olaylarini okur
    def _read_feed_from_disk(self) -> list[dict]:
        if not self._feed_json_path.exists():
            return []
        try:
            raw = json.loads(self._feed_json_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{self._feed_json_path.name} gecerli JSON degil.") from exc
        if not isinstance(raw, list):
            raise ValueError(f"{self._feed_json_path.name} kok yapisi liste olmalidir.")
        return [dict(entry) for entry in raw if isinstance(entry, dict)]

    # Guncel sosyal akis listesini shared_achievements.json dosyasina yazar
    def _write_feed_to_disk(self) -> None:
        self._feed_json_path.parent.mkdir(parents=True, exist_ok=True)
        self._feed_json_path.write_text(
            json.dumps(self._feed, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
