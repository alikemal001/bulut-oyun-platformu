from abc import ABC, abstractmethod


# Basarim siniflari icin soyut temel yapiyi tanimlar
class AchievementBase(ABC):
    VALID_STATUSES = ("locked", "in_progress", "unlocked", "revoked")

    # Disaridan gelen kimlik ve temel basarim verilerini atar
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        status: str = "locked",
    ) -> None:
        self._achievement_id = achievement_id
        self._player_id = str(player_id)
        self._game_id = str(game_id)
        self._points = points
        self._status = status

    # Basarim kimligini dondurur
    @property
    def achievement_id(self) -> str:
        return self._achievement_id

    # Diger modulden gelen oyuncu kimligini dondurur
    @property
    def player_id(self) -> str:
        return self._player_id

    # Diger modulden gelen oyun kimligini dondurur
    @property
    def game_id(self) -> str:
        return self._game_id

    # Basarim puanini dondurur
    @property
    def points(self) -> int:
        return self._points

    # Basarim durumunu dondurur
    @property
    def status(self) -> str:
        return self._status

    # Basarimin acilma kosulunu degerlendirir
    @abstractmethod
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        raise NotImplementedError

    # Basarimin ozet bilgisini dondurur
    @abstractmethod
    def get_summary(self) -> str:
        raise NotImplementedError