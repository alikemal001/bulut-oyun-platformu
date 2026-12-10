from abc import ABC, abstractmethod
import random
from datetime import datetime
# Hem paket içinden (relative) hem de doğrudan module_2 dizininden çalışabilecek import'lar
try:
    from ..repository import sessionRepository
    from ..Servis import BillingService, Server
    from ..error import GecersizParametreHatasi, OturumDurumHatasi
except ImportError:
    from repository import sessionRepository
    from Servis import BillingService, Server
    from error import GecersizParametreHatasi, OturumDurumHatasi

veritabani = sessionRepository.SessionRepository()

# Tüm oyun oturumu türleri için temel özellikleri ve ortak yaşam döngüsünü tanımlayan soyut sınıf
class GameSessionBase(ABC):
    #geçmişte üretilen idlerin listesi
    session_id_katalog = veritabani.session_id_katalog()

    # Oyuncu/oyun ID'lerini, katalog uygunluğunu ve bakiyeyi doğrular, uygun sunucuda oturumu başlatır
    def __init__(
        self,
        player_id,
        game_id,
        billing_service,
        server=None,
        catalog_gateway=None,
        user_age=18,
        achievement_service=None,
        progress_records=None,
    ):
        # player_id'nin bool olmadığını ve 6 haneli tam sayı olduğunu doğrula
        if isinstance(player_id, bool):
            raise GecersizParametreHatasi("Geçersiz kullanıcı id", detay=player_id)
        try:
            player_id_int = int(player_id)
        except (TypeError, ValueError):
            raise GecersizParametreHatasi("Geçersiz kullanıcı id", detay=player_id)
        if player_id_int > 999999 or player_id_int < 100000:
            raise GecersizParametreHatasi("Geçersiz kullanıcı id", detay=player_id)
        self._player_id = player_id_int

        # game_id'nin bool olmadığını ve 6 haneli tam sayı olduğunu doğrula
        if isinstance(game_id, bool):
            raise GecersizParametreHatasi("Geçersiz oyun id", detay=game_id)
        try:
            game_id_int = int(game_id)
        except (TypeError, ValueError):
            raise GecersizParametreHatasi("Geçersiz oyun id", detay=game_id)
        if game_id_int > 999999 or game_id_int < 100000:
            raise GecersizParametreHatasi("Geçersiz oyun id", detay=game_id)
        self._game_id = game_id_int

        # Modül 1 katalog köprüsü verildiyse oyunun yayında ve yaşa uygun olduğunu doğrula
        if catalog_gateway is not None:
            uygunluk = catalog_gateway.can_start_session(str(self._game_id), user_age)
            if not uygunluk.get("eligible", False):
                raise OturumDurumHatasi(
                    uygunluk.get("reason", "Oyun oturum başlatmaya uygun değil."),
                    detay=self._game_id,
                )

        # Dışarıdan verilen ödeme/cüzdan servisini doğrula ve oturum öncesi bakiye kontrolü yap
        if not isinstance(billing_service, BillingService):
            raise GecersizParametreHatasi("Geçerli bir BillingService nesnesi verilmelidir")
        self._billing_service = billing_service
        # Yetersiz bakiyede sunucuda oturum açılmadan BakiyeHatasi fırlatılır
        self._billing_service.on_bakiye_kontrolu(self._player_id)

        self._catalog_gateway = catalog_gateway
        self._achievement_service = achievement_service
        self._progress_records = progress_records
        self._unlocked_achievements = []
        self._duration_minutes = 0
        self._session_id = self.session_id_uretme()

        # Sunucu verilmediyse en uygununu bul; Server nesnesiyse direkt kullan, bölge adıysa seç
        if server is None:
            self._server = Server.sunucu_bul()
        elif isinstance(server, Server):
            self._server = server
        else:
            self._server = Server.sunucu_sec(server)

        self._oturum_turu = self.__class__.__name__

        self._status = self._server.oturum_baslat(self.player_id)
        self.session_id_kaydetme(self.session_id)

        # Modül 1 katalog servisinde oyunun oynanma sayacını otomatik artır
        if self._catalog_gateway is not None:
            self._catalog_gateway.notify_session_started(str(self._game_id))

        self._baslangic_zamani = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        veritabani.aktif_oturumlar[self.player_id] = self

    # Oturumun benzersiz kimliğini döndürür
    @property
    def session_id(self):
        return self._session_id

    # Oturumda şu ana kadar kaydedilmiş toplam süreyi dakika olarak döndürür
    @property
    def duration_minutes(self):
        return self._duration_minutes

    # Oturum bitmediyse sunucudan güncel durumu ("running", "queued", "paused") sorgular
    @property
    def status(self):
        if self._status == "finished":
            return self._status
        self._status, sira = self._server.sira_bilgisi(self.player_id)
        return self._status

    # Oynanan oyunun ID'sini döndürür
    @property
    def game_id(self):
        return self._game_id

    # Oturumu açan oyuncunun ID'sini döndürür
    @property
    def player_id(self):
        return self._player_id

    # Oturum kuyruktaysa güncel sıra numarasını, değilse None döndürür
    @property
    def sira(self):
        if self._status == "finished":
            return None
        self._status, sira = self._server.sira_bilgisi(self.player_id)
        if self._status == "queued":
            return sira
        return None

    # Oturumun bağlı olduğu Server nesnesini döndürür
    @property
    def server(self):
        return self._server

    # Katalogdaki mevcut ID'lerle çakışmayan 6 haneli rastgele bir oturum ID'si üretir
    @classmethod
    def session_id_uretme(cls):
        while True:
            cache_id = random.randint(100000, 999999)
            if cache_id not in cls.session_id_katalog:
                return cache_id

    # Üretilen oturum ID'sini ilgili oyuncunun geçmiş oturum listesine ekler
    @classmethod
    def session_id_kaydetme(cls, session_id):
        cls.session_id_katalog.append(session_id)

    # Alt sınıfların kendi tarifesine göre oturum maliyetini hesaplaması için soyut metot
    @abstractmethod
    def maliyet(self):
        pass

    # Alt sınıfların veri ve CPU kullanımını hesaplaması için soyut metot
    @abstractmethod
    def kaynak_tuketimi(self):
        pass

    # Aktif oturumu duraklatır ve o ana kadar geçen süreyi toplam süreye ekler
    def pause(self):
        self._status, gecen_zaman = self._server.pause(self.player_id)
        self._duration_minutes += gecen_zaman

    # Duraklatılmış oturumu sunucuda tekrar başlatır veya öncelikli kuyruğa alır
    def resume(self):
        self._status = self._server.resume(self.player_id)

    # Oturum bittiğinde yeni açılan başarım ID'lerinin kopyasını döndürür
    @property
    def unlocked_achievements(self):
        return list(self._unlocked_achievements)

    # Oturum sonlanınca cüzdan tahsilatı, veritabanı kaydı ve Modül 4 başarım güncellemesini yürütür
    def _tamamlama_islemleri(self):
        self._billing_service.oturum_tahsil_et(
            self.player_id,
            self.session_id,
            self._duration_minutes,
            self.__class__.__name__,
            self.maliyet(),
        )
        veritabani.save_session(self.to_dict(), self.player_id, self.session_id)
        veritabani.aktif_oturumlar.pop(self.player_id, None)
        if self._achievement_service is not None and self._duration_minutes > 0:
            self._unlocked_achievements = self._achievement_service.update_progress_from_session(
                self.player_id,
                self.game_id,
                self._duration_minutes,
                progress_records=self._progress_records,
            )

    # Oturumu sonlandırır, toplam süreyi günceller, ücreti cüzdandan keser ve entegrasyonları çalıştırır
    def finished(self):
        if self._status == "finished":
            return
        self._status, gecen_zaman = self._server.finish(self.player_id)
        if gecen_zaman is not None:
            self._duration_minutes += gecen_zaman
        self._tamamlama_islemleri()

    # Dakika cinsinden verilen süreyi "SS:DD" (örn. "01:05") biçimine çevirir
    @staticmethod
    def sure_formatla(sure):
        toplam_dakika = int(sure)
        saat = toplam_dakika // 60
        dakika = toplam_dakika % 60
        return f"{saat:02d}:{dakika:02d}"

    # Oturum bilgilerini JSON kaydına uygun sözlük biçimine dönüştürür
    def to_dict(self):
        return {
            "oturum_turu": self.__class__.__name__,
            "game_id": self._game_id,
            "sunucu_bolge": self._server.bolge,
            "baslangic_zamani": self._baslangic_zamani,
            "sure_dakika": self._duration_minutes,
            "maliyet_tl": self.maliyet()
        }

    # Oturum özet bilgilerini okunabilir metin formatında döndürür
    def __str__(self):
        return f"Oturum ID: {self.session_id}, Oyuncu ID: {self.player_id}, Oyun ID: {self.game_id}, Sunucu Bölge: {self._server.bolge}, Başlangıç Zamanı: {self._baslangic_zamani}, Oturum Türü: {self.__class__.__name__}, Durum: {self._status}"