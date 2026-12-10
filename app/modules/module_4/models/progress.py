from datetime import datetime, timezone

from app.modules.module_4.models.base import AchievementBase


# Oyuncunun sayaca dayali basarim ilerlemesini kapsulleyerek takip eder
class AchievementProgress:
    # Ilerleme kaydini dogrulanmis alanlarla baslatir
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        target: int,
        points: int,
        current: int = 0,
        unlocked: bool = False,
        unlocked_at: str | None = None,
        history: list[int] | None = None,
    ) -> None:
        self._achievement_id = AchievementBase._normalize_id(achievement_id, "achievement_id")
        self._player_id = AchievementBase._normalize_id(player_id, "player_id")
        self._game_id = AchievementBase._normalize_id(game_id, "game_id")
        self.target = target
        self.points = points
        self.current = current
        self._unlocked = bool(unlocked)
        self._unlocked_at = unlocked_at
        self._history = list(history) if history is not None else []

    # Basarim kimligini dondurur
    @property
    def achievement_id(self) -> str:
        return self._achievement_id

    # Oyuncu kimligini dondurur
    @property
    def player_id(self) -> str:
        return self._player_id

    # Oyun kimligini dondurur
    @property
    def game_id(self) -> str:
        return self._game_id

    # Hedef degeri dondurur
    @property
    def target(self) -> int:
        return self._target

    # Hedef degeri pozitif tam sayi olarak dogrulayip atar
    @target.setter
    def target(self, value: int) -> None:
        self._target = AchievementBase._require_int(value, "target", min_value=1)

    # Puan degerini dondurur
    @property
    def points(self) -> int:
        return self._points

    # Puan degerini negatif olmayan tam sayi olarak dogrulayip atar
    @points.setter
    def points(self, value: int) -> None:
        self._points = AchievementBase._require_int(value, "points", min_value=0)

    # Mevcut ilerleme degerini dondurur
    @property
    def current(self) -> int:
        return self._current

    # Mevcut ilerlemeyi 0 ile target araliginda tam sayi olarak ayarlar
    @current.setter
    def current(self, value: int) -> None:
        val = AchievementBase._require_int(value, "current", min_value=0)
        if val > self._target:
            raise ValueError("current hedef degeri asamaz.")
        self._current = val

    # Basarimin acilip acilmadigini dondurur
    @property
    def unlocked(self) -> bool:
        return self._unlocked

    # Acilma zaman damgasini dondurur
    @property
    def unlocked_at(self) -> str | None:
        return self._unlocked_at

    # Ilerleme gecmisinin kopyasini dondurur
    @property
    def history(self) -> list[int]:
        return list(self._history)

    # Basarimin acik olup olmadigini ortak arayuzle dondurur
    def is_unlocked(self) -> bool:
        return self._unlocked

    # Kazanilan puani liderlik tablosuyla uyumlu bicimde dondurur
    def get_awarded_points(self) -> int:
        return self._points

    # Ilerleme ekler ve bu adimda kilit acildiysa True dondurur
    def add_progress(self, amount: int = 1) -> bool:
        step = AchievementBase._require_int(amount, "amount", min_value=1)
        if self._unlocked:
            return False
        self._current = min(self._target, self._current + step)
        self._history.append(step)
        if self._current >= self._target:
            self._unlocked = True
            self._unlocked_at = datetime.now(timezone.utc).isoformat()
            return True
        return False

    # Tamamlanma yuzdesini ondalikli olarak hesaplar
    @property
    def completion_rate(self) -> float:
        if self._target <= 0:
            return 0.0
        return round((self._current / self._target) * 100, 1)

    # Ilerleme kaydini sozluk yapisina donusturur
    def to_dict(self) -> dict:
        return {
            "achievement_id": self._achievement_id,
            "player_id": self._player_id,
            "game_id": self._game_id,
            "target": self._target,
            "points": self._points,
            "current": self._current,
            "unlocked": self._unlocked,
            "unlocked_at": self._unlocked_at,
            "history": list(self._history),
        }

    # Sozluk verisinden AchievementProgress nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "AchievementProgress":
        if not isinstance(data, dict):
            raise ValueError("data bir sozluk olmalidir.")
        return cls(
            achievement_id=data["achievement_id"],
            player_id=data["player_id"],
            game_id=data["game_id"],
            target=data["target"],
            points=data["points"],
            current=data.get("current", 0),
            unlocked=bool(data.get("unlocked", False)),
            unlocked_at=data.get("unlocked_at"),
            history=list(data.get("history", [])),
        )
