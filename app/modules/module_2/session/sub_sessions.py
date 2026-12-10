from .game_session_base import GameSessionBase

# Hem paket içinden (relative) hem de doğrudan module_2 dizininden çalışabilecek import'lar
try:
    from ..Servis import Server
    from ..error import GecersizParametreHatasi, OturumDurumHatasi, SunucuHatasi
except ImportError:
    from Servis import Server
    from error import GecersizParametreHatasi, OturumDurumHatasi, SunucuHatasi


# Sabit 1080p HD çözünürlükle çalışan standart oyun oturumu sınıfı
class StandardSession(GameSessionBase):
    # Standart oturumu başlatır ve sabit çözünürlüğü ayarlar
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
        super().__init__(
            player_id,
            game_id,
            billing_service,
            server=server,
            catalog_gateway=catalog_gateway,
            user_age=user_age,
            achievement_service=achievement_service,
            progress_records=progress_records,
        )
        self._resolution = "1080p HD"

    # Oturum çözünürlüğünü döndürür
    @property
    def resolution(self):
        return self._resolution

    # Standart tarife (dakika başı 10 birim) üzerinden toplam maliyeti hesaplar
    def maliyet(self):
        return self.duration_minutes * 10

    # Toplam veri kullanımını (GB) ve oturum aktifse anlık CPU yüzdesini döndürür
    def kaynak_tuketimi(self):
        toplam_veri_kullanimi = round(0.15 * self.duration_minutes, 2)
        cpu_kullanimi_yuzde = 30
        if self.status == "running":
            return toplam_veri_kullanimi, cpu_kullanimi_yuzde
        return toplam_veri_kullanimi, 0


# Bitrate değerine göre çözünürlüğü (1080p/2K/4K) dinamik değişen yüksek kaliteli oturum sınıfı
class HighQualitySession(GameSessionBase):
    # Bitrate doğrulamasını yapıp yüksek kaliteli oturumu başlatır
    def __init__(
        self,
        player_id,
        game_id,
        bitrate,
        billing_service,
        server=None,
        catalog_gateway=None,
        user_age=18,
        achievement_service=None,
        progress_records=None,
    ):
        # Önce bitrate kontrolü: geçersizse sunucuda hayalet oturum açılmadan patlasın
        if isinstance(bitrate, bool) or not isinstance(bitrate, (int, float)) or not (15 <= bitrate <= 75):
            raise GecersizParametreHatasi("Bitrate 15-75 arasında sayısal bir değer olmalıdır", detay=bitrate)

        super().__init__(
            player_id,
            game_id,
            billing_service,
            server=server,
            catalog_gateway=catalog_gateway,
            user_age=user_age,
            achievement_service=achievement_service,
            progress_records=progress_records,
        )
        # Her çözünürlük seviyesinde geçirilen dakika bilgisini tutan sözlük
        self._bitrate_time = {}
        self._resolution = None
        self._bitrate = None
        self.bitrate = bitrate

    # Mevcut bitrate değerine karşılık gelen çözünürlüğü döndürür
    @property
    def resolution(self):
        return self._resolution

    # Mevcut bitrate (Mbps) değerini döndürür
    @property
    def bitrate(self):
        return self._bitrate

    # Bitrate'i günceller; değişim öncesi geçen süreyi eski çözünürlüğe işleyip yeni çözünürlüğü ayarlar
    @bitrate.setter
    def bitrate(self, yeni):
        if isinstance(yeni, bool) or not isinstance(yeni, (int, float)) or not (15 <= yeni <= 75):
            raise GecersizParametreHatasi("Bitrate 15-75 arasında sayısal bir değer olmalıdır", detay=yeni)
        if self._status == "finished":
            raise OturumDurumHatasi("Bitmiş oturumun bitrate değeri değiştirilemez")

        # İlk kurulum dışında bitrate değiştiğinde mevcut çözünürlükte geçen süreyi kaydet
        if self._resolution is not None:
            self._mevcut_sureyi_kaydet()

        self._bitrate = yeni
        self._cozunurluk_guncelle()
        self._bitrate_time.setdefault(self._resolution, 0)

    # Bitrate aralığına göre çözünürlüğü ("1080p", "2K", "4K") belirler
    def _cozunurluk_guncelle(self):
        if self._bitrate > 50:
            self._resolution = "4K"
        elif self._bitrate > 29:
            self._resolution = "2K"
        else:
            self._resolution = "1080p"

    # Sunucudan o ana kadar geçen dakikaları alıp mevcut çözünürlüğün süresine ekler
    def _mevcut_sureyi_kaydet(self):
        gecen_sure = self._server.sure_yollama(self.player_id)
        if gecen_sure is not None and gecen_sure > 0:
            self._bitrate_time.setdefault(self._resolution, 0)
            self._bitrate_time[self._resolution] += gecen_sure
            self._duration_minutes += gecen_sure

    # Oturumu duraklatır ve geçen süreyi hem toplam süreye hem mevcut çözünürlüğe ekler
    def pause(self):
        self._status, gecen_zaman = self._server.pause(self.player_id)
        self._duration_minutes += gecen_zaman
        self._bitrate_time.setdefault(self._resolution, 0)
        self._bitrate_time[self._resolution] += gecen_zaman

    # Oturumu bitirir, son aktif parçadaki süreyi işler, tahsilat/kayıt/başarım akışını çalıştırır
    def finished(self):
        if self._status == "finished":
            return
        self._status, gecen_zaman = self._server.finish(self.player_id)
        if gecen_zaman is not None:
            self._duration_minutes += gecen_zaman
            self._bitrate_time.setdefault(self._resolution, 0)
            self._bitrate_time[self._resolution] += gecen_zaman
        # Maliyet hesabının güncel kalması için süre/çözünürlük güncellendikten sonra ortak tamamlamayı çağır
        self._tamamlama_islemleri()

    # Her çözünürlükte geçirilen süreye göre ağırlıklı toplam maliyeti hesaplar
    def maliyet(self):
        tarife = {"1080p": 15, "2K": 22, "4K": 25}
        return sum(sure * tarife[coz] for coz, sure in self._bitrate_time.items())

    # Çözünürlük bazlı toplam veri kullanımını ve oturum boyunca ağırlıklı ortalama CPU yüzdesini döndürür
    def kaynak_tuketimi(self):
        veri_tarife = {"1080p": 0.25, "2K": 0.40, "4K": 0.60}
        cpu_tarife = {"1080p": 55, "2K": 70, "4K": 85}

        if self.duration_minutes == 0:
            return 0, 0

        veri_kullanimi = sum(sure * veri_tarife[coz] for coz, sure in self._bitrate_time.items())
        toplam_cpu = sum(sure * cpu_tarife[coz] for coz, sure in self._bitrate_time.items())
        ort_cpu_kullanimi = round(toplam_cpu / self.duration_minutes, 2)
        return round(veri_kullanimi, 2), ort_cpu_kullanimi


# Hedef gecikme (ms) garantisi ile düşük gecikmeli sunucu seçen performans oturumu sınıfı
class LowLatencySession(GameSessionBase):
    # Hedef gecikmeyi doğrular, %80 altı dolulukta uygun sunucu bulup oturumu başlatır
    def __init__(
        self,
        player_id,
        game_id,
        billing_service,
        target_latency=50,
        catalog_gateway=None,
        user_age=18,
        achievement_service=None,
        progress_records=None,
    ):
        if isinstance(target_latency, bool) or not isinstance(target_latency, (int, float)) or not (5 <= target_latency <= 100):
            raise GecersizParametreHatasi("Hedef gecikme 5-100 arasında sayısal bir değer olmalıdır", detay=target_latency)

        secilen_sunucu = Server.sunucu_bul(gecikme_beklentisi=True)
        # +3 ms ek işleme/kodlama gecikmesi hesaba katılır
        if secilen_sunucu.anlik_ping + 3 > target_latency:
            raise SunucuHatasi("Hedeflenen düşük gecikmeyi sağlayacak sunucu bulunamadı.", detay=target_latency)

        self._target_latency = target_latency
        super().__init__(
            player_id,
            game_id,
            billing_service,
            server=secilen_sunucu,
            catalog_gateway=catalog_gateway,
            user_age=user_age,
            achievement_service=achievement_service,
            progress_records=progress_records,
        )
        self._resolution = "1080p Performance"

    # Performans modu çözünürlüğünü döndürür
    @property
    def resolution(self):
        return self._resolution

    # Sunucunun anlık ping değerine +3 ms işlem gecikmesi ekleyerek toplam gecikmeyi döndürür
    @property
    def anlik_toplam_gecikme(self):
        return round(self._server.anlik_ping + 3, 2)

    # Oturum için hedeflenen maksimum gecikme değerini döndürür
    @property
    def target_latency(self):
        return self._target_latency

    # Hedef gecikme kademesine göre (daha düşük gecikme = daha yüksek tarife) maliyeti hesaplar
    def maliyet(self):
        if self._target_latency < 15:
            return self.duration_minutes * 28
        elif self._target_latency < 30:
            return self.duration_minutes * 20
        else:
            return self.duration_minutes * 15

    # Toplam veri kullanımını (GB) ve oturum aktifse anlık CPU yüzdesini döndürür
    def kaynak_tuketimi(self):
        veri_kullanimi = round(0.10 * self.duration_minutes, 2)
        cpu_kullanimi_yuzde = 20
        if self.status == "running":
            return veri_kullanimi, cpu_kullanimi_yuzde
        return veri_kullanimi, 0
