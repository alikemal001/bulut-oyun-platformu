from base import AchievementBase
from repository import AchievementRepository

# Basarim acma, sosyal paylasim ve bildirim akisini yoneten servis sinifidir
class SocialAchievementService:
    # Repository ve istege bagli sosyal akis listesiyle servisi baslatir
    def __init__(self, repository: AchievementRepository) -> None:
        if not isinstance(repository, AchievementRepository):
            raise TypeError("Gecerli bir AchievementRepository nesnesi bekleniyor.")
        self._repository = repository
        self._feed: list[dict] = []

    # Ilerleme kosulu saglanmissa basarimi acar ve sosyal akisa ekler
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
        if hasattr(item, "unlock"):
            item.unlock()
        else:
            item.status = "unlocked"
        self._record_feed_event(item, action="unlocked")
        return True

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
        event = {
            "player_id": str(item.player_id).strip(),
            "game_id": str(item.game_id).strip(),
            "achievement_id": item.achievement_id,
            "action": "shared",
            "note": note.strip() if isinstance(note, str) else "",
        }
        self._feed.append(event)
        return event

    # Belirli bir oyuncu icin sosyal akis kayitlarini dondurur
    def get_player_feed(self, player_id: str | int) -> list[dict]:
        if player_id is None or isinstance(player_id, bool) or not isinstance(player_id, (str, int)):
            raise ValueError("player_id gecersiz.")
        clean_id = str(player_id).strip()
        if not clean_id:
            raise ValueError("player_id bos olamaz.")
        return [entry for entry in self._feed if entry["player_id"] == clean_id]

    # Tum sosyal akis kayitlarini dondurur
    def get_feed(self) -> list[dict]:
        return list(self._feed)

    # Basarim olayini sosyal akis listesine kaydeder
    def _record_feed_event(self, item: AchievementBase, action: str) -> None:
        self._feed.append({
            "player_id": str(item.player_id).strip(),
            "game_id": str(item.game_id).strip(),
            "achievement_id": item.achievement_id,
            "action": action,
            "points": getattr(item, "points", 0),
        })