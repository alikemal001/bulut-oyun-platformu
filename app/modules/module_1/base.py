from abc import ABC, abstractmethod
from datetime import datetime
from .exceptions import GameNotPlayableError, GameValidationError, InvalidStatusTransitionError
from .repository.repo import Repo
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

    @game_id.setter
    # Oyun kimliğini boşluksuz ve geçerli uzunlukta olacak şekilde günceller
    def game_id(self, value: str) -> None:
        cleaned = self.validate_text(value, "game_id", min_len=2, max_len=50)
        if " " in cleaned:
            raise GameValidationError("game_id", "Oyun kimliği boşluk içeremez.")
        self._game_id = cleaned
        self._touch()
    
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

    # Örnek metot: Oyun durumunu ALLOWED_TRANSITIONS kurallarına göre değiştirir.
    def change_status(self, new_status: str) -> None: 
        target = self.validate_status_name(new_status)  
        if target == self._status:
            return
        if target not in self.ALLOWED_TRANSITIONS[self._status]:
            raise InvalidStatusTransitionError(self._status, target)
        self._status = target
        self._touch()

    # Oyunu yayına alır
    def publish(self) -> None:
        self.change_status("published")

    # Oyunu bakım moduna alır
    def set_maintenance(self) -> None:
        self.change_status("maintenance")

    # Oyunu katalogdan kaldırılmış duruma geçirir
    def remove(self) -> None:
        self.change_status("removed")

    # Yayındaki oyunun oynanma sayısını belirtilen miktar kadar artırır
    def increment_play_count(self, amount: int = 1) -> int:
        if not self.is_playable():
            raise GameNotPlayableError(self._game_id, self._status)
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise GameValidationError("amount", "Artış miktarı pozitif tam sayı olmalıdır.")
        self._play_count += amount
        self._touch()
        return self._play_count

    # Oyunun şu an yayında ve oynanabilir olup olmadığını döndürür
    def is_playable(self) -> bool:
        return self._status == "published"

    # Verilen kullanıcı yaşının bu oyun için yeterli olup olmadığını kontrol eder
    def is_accessible_for_age(self, user_age: int) -> bool:
        if isinstance(user_age, bool) or not isinstance(user_age, int) or user_age < 0:
            raise GameValidationError("user_age", "Kullanıcı yaşı negatif olmayan tam sayı olmalıdır.")
        return user_age >= self.TIER_LEVELS[self._min_tier]

    # Oyunun temel özelliklerini sözlük formatında döndürür
    def to_dict(self) -> dict:
        return {
            "game_id": self._game_id,
            "title": self._title,
            "genre": self._genre,
            "min_tier": self._min_tier,
            "play_count": self._play_count,
            "status": self._status,
            "game_type": self.get_game_type(),
            "created_at": self._created_at,
            "updated_at": self._updated_at,
        }

    # Oyun hakkında tek satırlık özet metni oluşturur
    def get_summary(self) -> str:
        return f"[{self._game_id}] {self._title} ({self.get_game_type()} | {self._genre}) - Durum: {self._status} | Yaş: {self._min_tier} | Oynanma: {self._play_count}"

    # Son güncellenme zamanını şimdiki zamana çeker
    def _touch(self) -> None:
        self._updated_at = datetime.now().isoformat(timespec="seconds")

    @classmethod
    # Geçerli tüm oyun durumlarını döndürür
    def get_valid_statuses(cls) -> tuple:
        return cls.VALID_STATUS

    @classmethod
    # Geçerli tüm yaş seviyelerini döndürür
    def get_valid_tiers(cls) -> tuple:
        return tuple(cls.TIER_LEVELS.keys())

    @classmethod
    # Şimdiye kadar oluşturulan toplam oyun nesnesi sayısını döndürür
    def get_total_created_games(cls) -> int:
        return cls._total_created_games

    @classmethod
    # Oluşturulan oyun sayacını test amaçlı sıfırlar
    def reset_created_counter(cls) -> None:
        cls._total_created_games = 0

    @staticmethod
    # Metin alanlarının boş olmamasını ve uzunluk sınırlarını doğrular
    def validate_text(value: str, field_name: str, min_len: int = 2, max_len: int = 120) -> str:
        if not isinstance(value, str):
            raise GameValidationError(field_name, "Metin türünde olmalıdır.")
        cleaned = value.strip()
        if len(cleaned) < min_len or len(cleaned) > max_len:
            raise GameValidationError(field_name, f"Uzunluk {min_len} ile {max_len} karakter arasında olmalıdır.")
        return cleaned

    @staticmethod
    # Yaş seviyesi etiketini doğrular
    def validate_tier_name(tier: str) -> str:
        if not isinstance(tier, str):
            raise GameValidationError("min_tier", "Yaş seviyesi metin olmalıdır.")
        normalized = tier.strip().lower()
        if normalized not in GameBase.TIER_LEVELS:
            raise GameValidationError("min_tier", f"Geçerli yaş seviyeleri: {', '.join(GameBase.TIER_LEVELS.keys())}")
        return normalized

    @staticmethod
    # Oyun durum adını doğrular ve küçük harfe çevirir
    def validate_status_name(status: str) -> str:
        if not isinstance(status, str):
            raise GameValidationError("status", "Durum metin olmalıdır.")
        normalized = status.strip().lower()
        if normalized not in GameBase.VALID_STATUS:
            raise GameValidationError("status", f"Geçerli durumlar: {', '.join(GameBase.VALID_STATUS)}")
        return normalized

    @staticmethod
    # İki yaş seviyesini karşılaştırarak ilkinin diğerine yetip yetmediğini döndürür
    def compare_tiers(user_tier: str, required_tier: str) -> bool:
        user_age_limit = GameBase.TIER_LEVELS[GameBase.validate_tier_name(user_tier)]
        req_age_limit = GameBase.TIER_LEVELS[GameBase.validate_tier_name(required_tier)]
        return user_age_limit >= req_age_limit

    # Oyunun okunabilir metin temsilini döndürür
    def __str__(self) -> str:
        return self.get_summary()

    # Oyunun geliştirici odaklı metin temsilini döndürür
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(game_id={self._game_id!r}, title={self._title!r}, status={self._status!r})"

    # İki oyun nesnesini oyun kimliğine göre karşılaştırır
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GameBase):
            return False
        return self._game_id == other._game_id