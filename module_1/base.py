from abc import ABC, abstractmethod
from datetime import datetime
from .exceptions import GameNotPlayableError, GameValidationError, InvalidStatusTransitionError
from repository import Repo
class GameBase(ABC):
    VALID_STATUS = ("draft", "published", "maintenance", "removed")
    TIER_LEVELS = {"3+": 3, "7+": 7, "12+": 12, "16+": 16, "18+": 18}
    ALLOWED_TRANSITIONS = {
        "draft": ("published", "maintenance", "removed"),
        "published": ("maintenance", "removed"),
        "maintenance": ("published", "removed"),
        "removed": (),
    }
    _total_created_games = 0
    # Temel oyun özelliklerini doğrulayıp otomatik ID üreterek nesneyi başlatır
    def __init__(self,title: str, genre: str, min_tier: str, play_count: int = 0, status: str = "draft"):
        now = datetime.now().isoformat(timespec="seconds")
        self._created_at = now
        self._updated_at = now
        self.game_id = Repo.id_uretme()
        self.title = title
        self.genre = genre
        self.min_tier = min_tier
        self.play_count = play_count
        self._status = self.validate_status_name(status)
        Repo.id_kaydetme(self.title,self.game_id)
        GameBase._total_created_games += 1
    @property
    # Oyun kimliğini döndürür
    def game_id(self) -> str:
        return self._game_id
    
    @property
    # Oyun başlığını döndürür
    def title(self) -> str:
        return self._title
    
    @title.setter
    # Oyun başlığını doğrulayarak günceller
    def title(self, value: str) -> None:
        self._title = self.validate_text(value, "title", min_len=2, max_len=30)
        self._touch()

    @property
    # Oyun türünü döndürür
    def genre(self) -> str:
        return self._genre

    @genre.setter
    # Oyun türünü doğrulayarak günceller
    def genre(self, value: str) -> None:
        self._genre = self.validate_text(value, "genre", min_len=2, max_len=50)
        self._touch()

    @property
    # Oyunu oynamak için gereken en düşük yaş seviyesini döndürür
    def min_tier(self) -> str:
        return self._min_tier
    
    @min_tier.setter
    # Gereken en düşük yaş seviyesini doğrulayarak günceller
    def min_tier(self, value: str) -> None:
        self._min_tier = self.validate_tier_name(value)
        self._touch()

    @property
    # Oyunun toplam oynanma sayısını döndürür
    def play_count(self) -> int:
        return self._play_count

    @play_count.setter
    # Oynanma sayısını negatif olmayan tam sayı olarak doğrulayıp günceller
    def play_count(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise GameValidationError("play_count", "Oynanma sayısı tam sayı olmalıdır.")
        if value < 0:
            raise GameValidationError("play_count", "Oynanma sayısı negatif olamaz.")
        self._play_count = value
        self._touch()

    @property
    # Oyunun güncel yayın durumunu döndürür
    def status(self) -> str:
        return self._status

    @status.setter
    # Yayın durumunu geçiş kurallarına uygun olarak günceller
    def status(self, value: str) -> None:
        self.change_status(value)

    @property
    # Oyunun oluşturulma zamanını döndürür
    def created_at(self) -> str:
        return self._created_at
    
    @property
    # Oyunun son güncellenme zamanını döndürür
    def updated_at(self) -> str:
        return self._updated_at

    @abstractmethod
    # Alt sınıfın oyun kategorisi adını döndürmesini zorunlu kılar
    def get_game_type(self) -> str:
        pass

    @abstractmethod
    # Alt sınıfın sistem gereksinimlerini sözlük olarak döndürmesini zorunlu kılar
    def get_system_requirements(self) -> dict:
        pass