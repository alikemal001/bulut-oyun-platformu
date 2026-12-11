from app.modules.module_4.models.achievement import SocialAchievement
from app.modules.module_4.models.base import AchievementBase
from app.modules.module_4.repository.game_repository import AchievementRepository
from app.modules.module_4.repository.player_repository import PlayerAchievementRepository
from app.modules.module_4.service.achievement_service import AchievementLeaderboard, AchievementService


# Arkadas listesi yonetimi, basarim acma ve sosyal akis paylasimini yoneten servis sinifidir
class SocialAchievementService:
    # Basarim deposu ve istege bagli oyuncu kazanim deposuyla servisi baslatir
    def __init__(
        self,
        repository: AchievementRepository,
        player_repository: PlayerAchievementRepository | None = None,
    ) -> None:
        if not isinstance(repository, AchievementRepository):
            raise TypeError("Gecerli bir AchievementRepository nesnesi bekleniyor.")
        if player_repository is not None and not isinstance(
            player_repository, PlayerAchievementRepository
        ):
            raise TypeError("Gecerli bir PlayerAchievementRepository nesnesi bekleniyor.")
        self._repository = repository
        self._player_repository = player_repository
        self._friends: dict[str, set[str]] = {}
        self._feed: list[dict] = []

    # Iki oyuncu arasinda karsilikli arkadaslik iliskisi ekler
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
        return True

    # Iki oyuncu arasindaki arkadaslik iliskisini kaldirir
    def remove_friend(self, player_id: str | int, friend_id: str | int) -> bool:
        pid = AchievementBase._normalize_id(player_id, "player_id")
        fid = AchievementBase._normalize_id(friend_id, "friend_id")
        if pid not in self._friends or fid not in self._friends[pid]:
            return False
        self._friends[pid].remove(fid)
        if fid in self._friends and pid in self._friends[fid]:
            self._friends[fid].remove(pid)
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
        # Oncelikle oyuncunun mevcut kayitlarini, yoksa oyuna tanimli benzersiz sosyal sablonlari kontrol et
        gorulen_sablonlar: dict[tuple[str, str], SocialAchievement] = {}
        for item in self._repository.get_all():
            if not isinstance(item, SocialAchievement):
                continue
            if clean_gid is not None and item.game_id != clean_gid:
                continue
            anahtar = (item.game_id, item.achievement_id)
            if item.player_id == pid or anahtar not in gorulen_sablonlar:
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

    # Oyuncunun belirli bir basarimini sosyal akista paylasir
    def share_achievement(
        self,
        achievement_id: str,
        note: str = "",
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ) -> dict | None:
        item = self._repository.get_by_id(
            achievement_id, player_id=player_id, game_id=game_id
        )
        if item is None:
            return None
        clean_note = note.strip() if isinstance(note, str) else ""
        return self._append_feed_event(item, action="shared", note=clean_note)

    # Belirli bir oyuncu icin sosyal akis kayitlarini dondurur
    def get_player_feed(self, player_id: str | int) -> list[dict]:
        clean_id = AchievementBase._normalize_id(player_id, "player_id")
        return [entry for entry in self._feed if entry["player_id"] == clean_id]

    # Tum sosyal akis kayitlarini dondurur
    def get_feed(self) -> list[dict]:
        return list(self._feed)

    # Basarim veya paylasim olayini ortak bicimde sosyal akis listesine ekler
    def _append_feed_event(self, item, action: str, **extra) -> dict:
        event = {
            "player_id": str(item.player_id).strip(),
            "game_id": str(item.game_id).strip(),
            "achievement_id": item.achievement_id,
            "action": action,
            **extra,
        }
        self._feed.append(event)
        return event
