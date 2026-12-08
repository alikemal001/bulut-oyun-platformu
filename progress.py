from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class AchievementProgress:
    achievement_id: str
    player_id: str
    game_id: str
    target: int
    points: int
    current: int = 0
    unlocked: bool = False
    unlocked_at: str | None = None
    history: list[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        for attr in ("achievement_id", "player_id", "game_id"):
            val = getattr(self, attr)
            if val is None or isinstance(val, bool) or not isinstance(val, (str, int)):
                raise ValueError(f"{attr} gecersiz.")
            cleaned = str(val).strip()
            if not cleaned:
                raise ValueError(f"{attr} bos olamaz.")
            setattr(self, attr, cleaned)

        if isinstance(self.target, bool) or not isinstance(self.target, int) or self.target <= 0:
            raise ValueError("target 1 veya daha buyuk bir tam sayi olmalidir.")
        if isinstance(self.points, bool) or not isinstance(self.points, int) or self.points < 0:
            raise ValueError("points sifir veya pozitif bir tam sayi olmalidir.")
        if isinstance(self.current, bool) or not isinstance(self.current, int) or self.current < 0:
            raise ValueError("current negatif olmayan bir tam sayi olmalidir.")

    def add_progress(self, amount: int = 1) -> bool:
        """İlerleme ekler. Bu çağrıda yeni kilit açıldıysa True döndürür."""
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise ValueError("İlerleme miktarı 0'dan büyük bir tam sayı olmalıdır.")

        if self.unlocked:
            return False

        self.current = min(self.target, self.current + amount)
        self.history.append(amount)

        if self.current >= self.target:
            self.unlocked = True
            self.unlocked_at = datetime.now(timezone.utc).isoformat()
            return True

        return False

    @property
    def completion_rate(self) -> float:
        if self.target <= 0:
            return 0.0
        return round((self.current / self.target) * 100, 1)