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

    def add_progress(self, amount: int = 1) -> bool:
        """İlerleme ekler. Bu çağrıda yeni kilit açıldıysa True döndürür."""
        if amount <= 0:
            raise ValueError("İlerleme miktarı 0'dan büyük olmalıdır.")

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