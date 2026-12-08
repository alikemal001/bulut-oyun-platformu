from abc import ABC, abstractmethod


# Basarim siniflari icin soyut temel yapiyi tanimlar
class AchievementBase(ABC):
    VALID_STATUSES = ("locked", "in_progress", "unlocked", "revoked")

    # Disaridan gelen kimlik ve temel basarim verilerini dogrulayarak atar
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        status: str = "locked",
    ) -> None:
        self._achievement_id = self._normalize_id(achievement_id, "achievement_id")
        self._player_id = self._normalize_id(player_id, "player_id")
        self._game_id = self._normalize_id(game_id, "game_id")
        self.points = points
        self.status = status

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

    # Basarim puanini negatif olmayan tam sayi olarak ayarlar
    @points.setter
    def points(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError("points sifir veya pozitif bir tam sayi olmalidir.")
        self._points = value

    # Basarim durumunu dondurur
    @property
    def status(self) -> str:
        return self._status

    # Basarim durumunu gecerli durumlara gore gunceller
    @status.setter
    def status(self, value: str) -> None:
        if value not in self.VALID_STATUSES:
            raise ValueError(f"Gecersiz basarim durumu: {value}")
        self._status = value

    # Basarimin acik olup olmadigini dondurur
    def is_unlocked(self) -> bool:
        return self._status == "unlocked"

    # Kilitli basarimi ilerleme surecine (in_progress) alir
    def mark_in_progress(self) -> None:
        if self._status != "locked":
            raise ValueError("Yalnizca kilitli basarim ilerleme durumuna alinabilir.")
        self._status = "in_progress"

    # Basarimi acik duruma gecirir
    def unlock(self) -> None:
        if self._status == "unlocked":
            raise ValueError("Basarim zaten acilmis.")
        if self._status == "revoked":
            raise ValueError("Geri alinmis basarim dogrudan acilamaz.")
        self._status = "unlocked"

    # Acik durumdaki basarimi geri alir
    def revoke(self) -> None:
        if self._status != "unlocked":
            raise ValueError("Yalnizca acik durumdaki basarim geri alinabilir.")
        self._status = "revoked"

    # Basarim alanlarini sozluk yapisina cevirir
    def to_dict(self) -> dict:
        return {
            "achievement_id": self._achievement_id,
            "player_id": self._player_id,
            "game_id": self._game_id,
            "points": self._points,
            "status": self._status,
        }

    # Iki basarimi (achievement_id, player_id, game_id) uzerinden esitlik acisindan karsilastirir
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, AchievementBase):
            return False
        return (
            self._achievement_id == other._achievement_id
            and self._player_id == other._player_id
            and self._game_id == other._game_id
        )

    # Kimlik degerini metne cevirip bos olmadigini dogrular
    @staticmethod
    def _normalize_id(value: str | int, field_name: str) -> str:
        if value is None or isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ValueError(f"{field_name} gecersiz.")
        cleaned = str(value).strip()
        if not cleaned:
            raise ValueError(f"{field_name} bos olamaz.")
        return cleaned

    # Iki puan degerini negatif olmayacak sekilde toplar
    @staticmethod
    def combine_points(first_points: int, second_points: int) -> int:
        if (
            isinstance(first_points, bool)
            or not isinstance(first_points, int)
            or isinstance(second_points, bool)
            or not isinstance(second_points, int)
        ):
            raise ValueError("Puan degerleri tam sayi olmalidir.")
        return max(0, first_points) + max(0, second_points)

    # Sozlukten temel basarim alanlarini dogrulayarak ayiklar
    @staticmethod
    def _base_fields_from_dict(data: dict) -> dict:
        if not isinstance(data, dict):
            raise ValueError("data bir sozluk olmalidir.")
        return {
            "achievement_id": data["achievement_id"],
            "player_id": data["player_id"],
            "game_id": data["game_id"],
            "points": data["points"],
            "status": data.get("status", "locked"),
        }

    # Sozluk verisinden temel dogrulamalarla nesne uretir
    @classmethod
    def from_dict(cls, data: dict):
        return cls(**cls._base_fields_from_dict(data))

    # Kullanilabilir durum listesini dondurur
    @classmethod
    def allowed_statuses(cls) -> tuple[str, ...]:
        return cls.VALID_STATUSES

    # Basarimin acilma kosulunu degerlendirir
    @abstractmethod
    def evaluate_unlock_condition(self, progress_value: int | str | list[str]) -> bool:
        raise NotImplementedError

    # Basarimin ozet bilgisini dondurur
    @abstractmethod
    def get_summary(self) -> str:
        raise NotImplementedError