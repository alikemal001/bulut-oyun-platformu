import math
from .base import GameBase
from .exceptions import GameValidationError

class SinglePlayerGame(GameBase):
    #Tek oyunculu oyun nesnesini bölüm ve süre bilgileriyle başlatır
    def __init__(
        self,
        title : str,
        genre : str,
        min_tier : str,
        chapter_count : int,
        has_offline_save : bool = True,
        play_count : int = 0,
        status : str = "draft"       
    ):
        super().__init__(title=title,genre=genre,min_tier=min_tier,play_count=play_count,status=status)
        self.chapter_count = chapter_count
        self.has_offline_save = has_offline_save

    @property
    #Oyundaki toplam bölüm sayısını döndürür
    def chapter_count(self) -> int:
        return self._chapter_count

    @chapter_count.setter
    #Bölüm sayısını pozitif tam sayı olarak doğrulayıp günceller
    def chapter_count(self,value:int) -> None:
        if isinstance(value,bool) or not isinstance(value,int) or value < 1:
            raise GameValidationError("chapter_count","Bölüm sayısı en az 1 ve tam sayı olmalıdır.")
        self._chapter_count = value
        self._touch()

    @property
    #Çevrimdışı kayıt desteğinin olup olmadığını döndürür
    def has_offline_save(self) -> bool:
        return self._has_offline_save

    @has_offline_save.setter
    #Çevrimdışı kayıt desteğini mantıksal değer olarak günceller
    def has_offline_save(self,value:bool) -> None:
        if not isinstance(value,bool):
            raise GameValidationError("has_offline_save","Çevrimdışı kayıt desteği True veya False olmalıdır.")
        self._has_offline_save = value
        self._touch()

    #Tek oyunculu oyun kategorisi adını döndürür
    def get_game_type(self) -> str:
        return "Single Player"

    #Tek oyunculu oyun için bulut sistem gereksinimlerini döndürür
    def get_system_requirements(self) -> dict:
        return {
            "recommended_resolution": "1920x1080",
            "min_bandwidth_mbps": 15,
            "recommended_bitrate_mbps": 20,
            "max_latency_ms": 100,
            "requires_headset": False,
        }
    def is_valid_chapter(self,chapter_no:int) -> bool:
        if isinstance(chapter_no,bool) or not isinstance(chapter_no,int):
            raise GameValidationError("chapter_no","Bölüm numarası tam sayı olmalıdır")
        return 1 <= chapter_no <= self._chapter_count

    #Tek oyunculu oyunun tüm bilgilerini sözlük formatında döndürür
    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update(
            {
            "chapter_count": self._chapter_count,
            "has_offline_save": self._has_offline_save,
            }
        )
        return data
    # Tek oyunculu oyun için bölüm bilgili özet metni döndürür
    def get_summary(self) -> str:
        return f"{super().get_summary()} | Bölüm: {self._chapter_count}"

    @classmethod
    # Sözlük verisinden yeni bir tek oyunculu oyun nesnesi oluşturur
    def from_dict(cls, data: dict) -> "SinglePlayerGame":
        if not isinstance(data, dict):
            raise GameValidationError("data", "Oyun verisi sözlük türünde olmalıdır.")
        for key in ("title", "genre", "min_tier", "chapter_count"):
            if key not in data:
                raise GameValidationError(key, f"Zorunlu '{key}' alanı eksik.")
        return cls(
            title=data["title"],
            genre=data["genre"],
            min_tier=data["min_tier"],
            chapter_count=data["chapter_count"],
            has_offline_save=data.get("has_offline_save", True),
            play_count=data.get("play_count", 0),
            status=data.get("status", "draft"),
        )
class MultiplayerGame(GameBase):
    # Çok oyunculu oyun nesnesini oyuncu ve takım bilgileriyle başlatır
    def __init__(
        self,
        title: str,
        genre: str,
        min_tier: str,
        max_players: int,
        team_size: int = 1,
        supports_crossplay: bool = True,
        play_count: int = 0,
        status: str = "draft",
    ):
        super().__init__(title=title, genre=genre, min_tier=min_tier, play_count=play_count, status=status)
        self.max_players = max_players
        self.team_size = team_size
        self.supports_crossplay = supports_crossplay

    @property
    # Oyundaki en fazla oyuncu sayısını döndürür
    def max_players(self) -> int:
        return self._max_players

    @max_players.setter
    # En fazla oyuncu sayısını sınırlar içinde doğrulayıp günceller
    def max_players(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 2 or value > 200:
            raise GameValidationError("max_players", "En fazla oyuncu sayısı 2 ile 200 arasında tam sayı olmalıdır.")
        if hasattr(self, "_team_size") and value < self._team_size:
            raise GameValidationError("max_players", "En fazla oyuncu sayısı takım boyutundan küçük olamaz.")
        self._max_players = value
        self._touch()

    @property
    # Oyundaki takım boyutunu döndürür
    def team_size(self) -> int:
        return self._team_size

    @team_size.setter
    # Takım boyutunu oyuncu sınırına uygun olarak doğrulayıp günceller
    def team_size(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > self._max_players:
            raise GameValidationError("team_size", "Takım boyutu 1 ile en fazla oyuncu sayısı arasında olmalıdır.")
        self._team_size = value
        self._touch()

    @property
    # Platformlar arası oyun desteğini döndürür
    def supports_crossplay(self) -> bool:
        return self._supports_crossplay

    @supports_crossplay.setter
    # Platformlar arası oyun desteğini mantıksal değer olarak günceller
    def supports_crossplay(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise GameValidationError("supports_crossplay", "Crossplay desteği True veya False olmalıdır.")
        self._supports_crossplay = value
        self._touch()

    # Çok oyunculu oyun kategorisi adını döndürür
    def get_game_type(self) -> str:
        return "Multiplayer"

    # Oyuncu kapasitesine göre çok oyunculu sistem gereksinimlerini döndürür
    def get_system_requirements(self) -> dict:
        high_scale = self._max_players >= 32
        return {
            "recommended_resolution": "1920x1080",
            "min_bandwidth_mbps": 35 if high_scale else 25,
            "recommended_bitrate_mbps": 40 if high_scale else 30,
            "max_latency_ms": 35 if high_scale else 50,
            "requires_headset": False,
        }

    # Verilen arkadaş grubunun tek takım veya lobi kapasitesine sığıp sığmadığını kontrol eder
    def can_accommodate_party(self, party_size: int) -> bool:
        if isinstance(party_size, bool) or not isinstance(party_size, int) or party_size < 1:
            raise GameValidationError("party_size", "Grup boyutu pozitif tam sayı olmalıdır.")
        limit = self._team_size if self.is_team_based() else self._max_players
        return party_size <= limit

    # Aktif oyuncu sayısına göre gereken lobi sayısını hesaplar
    def calculate_lobby_count(self, active_players: int) -> int:
        if isinstance(active_players, bool) or not isinstance(active_players, int) or active_players < 0:
            raise GameValidationError("active_players", "Aktif oyuncu sayısı negatif olmayan tam sayı olmalıdır.")
        if active_players == 0:
            return 0
        return math.ceil(active_players / self._max_players)

    # Oyunun takım tabanlı olup olmadığını döndürür
    def is_team_based(self) -> bool:
        return self._team_size > 1

    # Çok oyunculu oyunun tüm bilgilerini sözlük formatında döndürür
    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update(
            {
                "max_players": self._max_players,
                "team_size": self._team_size,
                "supports_crossplay": self._supports_crossplay,
            }
        )
        return data

    # Çok oyunculu oyun için kapasite ve takım bilgili özet metni döndürür
    def get_summary(self) -> str:
        return f"{super().get_summary()} | Maks Oyuncu: {self._max_players} | Takım: {self._team_size}"

    @classmethod
    # Sözlük verisinden yeni bir çok oyunculu oyun nesnesi oluşturur
    def from_dict(cls, data: dict) -> "MultiplayerGame":
        if not isinstance(data, dict):
            raise GameValidationError("data", "Oyun verisi sözlük türünde olmalıdır.")
        for key in ("title", "genre", "min_tier", "max_players"):
            if key not in data:
                raise GameValidationError(key, f"Zorunlu '{key}' alanı eksik.")
        return cls(
            title=data["title"],
            genre=data["genre"],
            min_tier=data["min_tier"],
            max_players=data["max_players"],
            team_size=data.get("team_size", 1),
            supports_crossplay=data.get("supports_crossplay", True),
            play_count=data.get("play_count", 0),
            status=data.get("status", "draft"),
        )


class VirtualRealityGame(GameBase):
    VALID_REFRESH_RATES = (72, 90, 120, 144)

    # Sanal gerçeklik oyun nesnesini gözlük ve alan gereksinimleriyle başlatır
    def __init__(
        self,
        title: str,
        genre: str,
        min_tier: str,
        required_headset: str,
        play_area_sqm: float = 2.0,
        refresh_rate_hz: int = 90,
        requires_motion_controllers: bool = True,
        play_count: int = 0,
        status: str = "draft",
    ):
        super().__init__(title=title, genre=genre, min_tier=min_tier, play_count=play_count, status=status)
        self.required_headset = required_headset
        self.play_area_sqm = play_area_sqm
        self.refresh_rate_hz = refresh_rate_hz
        self.requires_motion_controllers = requires_motion_controllers

    @property
    # Oyun için gerekli VR gözlük modelini döndürür
    def required_headset(self) -> str:
        return self._required_headset

    @required_headset.setter
    # Gerekli VR gözlük adını doğrulayıp günceller
    def required_headset(self, value: str) -> None:
        self._required_headset = self.validate_text(value, "required_headset", min_len=2, max_len=80)
        self._touch()

    @property
    # Gereken en az oyun alanını metrekare cinsinden döndürür
    def play_area_sqm(self) -> float:
        return self._play_area_sqm

    @play_area_sqm.setter
    # Oyun alanını en az 1 metrekare olacak şekilde doğrulayıp günceller
    def play_area_sqm(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 1.0:
            raise GameValidationError("play_area_sqm", "Oyun alanı en az 1.0 metrekare olmalıdır.")
        self._play_area_sqm = float(value)
        self._touch()

    @property
    # Hedef ekran yenileme hızını Hz cinsinden döndürür
    def refresh_rate_hz(self) -> int:
        return self._refresh_rate_hz

    @refresh_rate_hz.setter
    # Yenileme hızını desteklenen değerler arasından doğrulayıp günceller
    def refresh_rate_hz(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value not in self.VALID_REFRESH_RATES:
            raise GameValidationError("refresh_rate_hz", f"Geçerli yenileme hızları: {self.VALID_REFRESH_RATES}")
        self._refresh_rate_hz = value
        self._touch()

    @property
    # Hareket kumandası zorunluluğunu döndürür
    def requires_motion_controllers(self) -> bool:
        return self._requires_motion_controllers

    @requires_motion_controllers.setter
    # Hareket kumandası zorunluluğunu mantıksal değer olarak günceller
    def requires_motion_controllers(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise GameValidationError("requires_motion_controllers", "Kumanda zorunluluğu True veya False olmalıdır.")
        self._requires_motion_controllers = value
        self._touch()

    # Sanal gerçeklik oyun kategorisi adını döndürür
    def get_game_type(self) -> str:
        return "Virtual Reality"

    # Yenileme hızı ve donanıma göre VR sistem gereksinimlerini döndürür
    def get_system_requirements(self) -> dict:
        high_refresh = self._refresh_rate_hz >= 120
        return {
            "recommended_resolution": "2560x1440",
            "min_bandwidth_mbps": 50 if high_refresh else 35,
            "recommended_bitrate_mbps": 70 if high_refresh else 50,
            "max_latency_ms": 20,
            "requires_headset": True,
            "required_headset": self._required_headset,
            "refresh_rate_hz": self._refresh_rate_hz,
            "play_area_sqm": self._play_area_sqm,
        }

    # Kullanıcının sahip olduğu gözlüğün oyunla uyumlu olup olmadığını kontrol eder
    def is_headset_compatible(self, user_headset: str) -> bool:
        cleaned = self.validate_text(user_headset, "user_headset", min_len=2, max_len=80)
        return cleaned.lower() == self._required_headset.lower()

    # Kullanıcının fiziksel oda alanının oyun için yeterli olup olmadığını kontrol eder
    def is_room_space_enough(self, available_sqm: float) -> bool:
        if isinstance(available_sqm, bool) or not isinstance(available_sqm, (int, float)) or available_sqm <= 0:
            raise GameValidationError("available_sqm", "Mevcut alan sıfırdan büyük sayı olmalıdır.")
        return float(available_sqm) >= self._play_area_sqm

    # VR oyunu için Modül 2 tarafında önerilen oturum sınıfı adını döndürür
    def get_recommended_session_type(self) -> str:
        return "HighQualitySession" if self._refresh_rate_hz >= 120 else "LowLatencySession"

    # Sanal gerçeklik oyununun tüm bilgilerini sözlük formatında döndürür
    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update(
            {
                "required_headset": self._required_headset,
                "play_area_sqm": self._play_area_sqm,
                "refresh_rate_hz": self._refresh_rate_hz,
                "requires_motion_controllers": self._requires_motion_controllers,
            }
        )
        return data

    # Sanal gerçeklik oyunu için gözlük ve Hz bilgili özet metni döndürür
    def get_summary(self) -> str:
        return f"{super().get_summary()} | Gözlük: {self._required_headset} | {self._refresh_rate_hz}Hz"

    @classmethod
    # Sözlük verisinden yeni bir sanal gerçeklik oyun nesnesi oluşturur
    def from_dict(cls, data: dict) -> "VirtualRealityGame":
        if not isinstance(data, dict):
            raise GameValidationError("data", "Oyun verisi sözlük türünde olmalıdır.")
        for key in ("title", "genre", "min_tier", "required_headset"):
            if key not in data:
                raise GameValidationError(key, f"Zorunlu '{key}' alanı eksik.")
        return cls(
            title=data["title"],
            genre=data["genre"],
            min_tier=data["min_tier"],
            required_headset=data["required_headset"],
            play_area_sqm=data.get("play_area_sqm", 2.0),
            refresh_rate_hz=data.get("refresh_rate_hz", 90),
            requires_motion_controllers=data.get("requires_motion_controllers", True),
            play_count=data.get("play_count", 0),
            status=data.get("status", "draft"),
        )