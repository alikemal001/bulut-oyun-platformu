from .game_session_base import GameSessionBase
from Servis import Server

class StandardSession(GameSessionBase):
    def __init__(self, player_id, game_id, server=None):
        super().__init__(player_id, game_id, server)
        self._resolution = "1080p HD"

    @property
    def resolution(self):
        return self._resolution

    def maliyet(self):
        return self.duration_minutes * 10

    def kaynak_tuketimi(self):
        toplam_veri_kullanimi = round(0.15 * self.duration_minutes, 2)
        cpu_kullanimi_yuzde = 30
        if self.status == "running":
            return toplam_veri_kullanimi, cpu_kullanimi_yuzde
        return toplam_veri_kullanimi, 0


class HighQualitySession(GameSessionBase):
    def __init__(self, player_id, game_id, bitrate, server=None):
        # Önce bitrate kontrolü: geçersizse sunucuda hayalet oturum açılmadan patlasın
        if isinstance(bitrate, bool) or not isinstance(bitrate, (int, float)) or not (15 <= bitrate <= 75):
            raise ValueError("Bitrate 15-75 arasında sayısal bir değer olmalıdır")

        super().__init__(player_id, game_id, server)
        self._bitrate_time = {}
        self._resolution = None
        self._bitrate = None
        self.bitrate = bitrate

    @property
    def resolution(self):
        return self._resolution

    @property
    def bitrate(self):
        return self._bitrate

    @bitrate.setter
    def bitrate(self, yeni):
        if isinstance(yeni, bool) or not isinstance(yeni, (int, float)) or not (15 <= yeni <= 75):
            raise ValueError("Bitrate 15-75 arasında sayısal bir değer olmalıdır")
        if self._status == "finished":
            raise ValueError("Bitmiş oturumun bitrate değeri değiştirilemez")

        if self._resolution is not None:
            self._mevcut_sureyi_kaydet()

        self._bitrate = yeni
        self._cozunurluk_guncelle()
        self._bitrate_time.setdefault(self._resolution, 0)

    def _cozunurluk_guncelle(self):
        if self._bitrate > 50:
            self._resolution = "4K"
        elif self._bitrate > 29:
            self._resolution = "2K"
        else:
            self._resolution = "1080p"

    def _mevcut_sureyi_kaydet(self):
        gecen_sure = self._server.sure_yollama(self.player_id)
        if gecen_sure is not None and gecen_sure > 0:
            self._bitrate_time.setdefault(self._resolution, 0)
            self._bitrate_time[self._resolution] += gecen_sure
            self._duration_minutes += gecen_sure

    def pause(self):
        self._status, gecen_zaman = self._server.pause(self.player_id)
        self._duration_minutes += gecen_zaman
        self._bitrate_time.setdefault(self._resolution, 0)
        self._bitrate_time[self._resolution] += gecen_zaman

    def finished(self):
        self._status, gecen_zaman = self._server.finish(self.player_id)
        if gecen_zaman is not None:
            self._duration_minutes += gecen_zaman
            self._bitrate_time.setdefault(self._resolution, 0)
            self._bitrate_time[self._resolution] += gecen_zaman

    def maliyet(self):
        tarife = {"1080p": 15, "2K": 22, "4K": 25}
        return sum(sure * tarife[coz] for coz, sure in self._bitrate_time.items())

    def kaynak_tuketimi(self):
        veri_tarife = {"1080p": 0.25, "2K": 0.40, "4K": 0.60}
        cpu_tarife = {"1080p": 55, "2K": 70, "4K": 85}

        if self.duration_minutes == 0:
            return 0, 0

        veri_kullanimi = sum(sure * veri_tarife[coz] for coz, sure in self._bitrate_time.items())
        toplam_cpu = sum(sure * cpu_tarife[coz] for coz, sure in self._bitrate_time.items())
        ort_cpu_kullanimi = round(toplam_cpu / self.duration_minutes, 2)
        return round(veri_kullanimi, 2), ort_cpu_kullanimi

class LowLatencySession(GameSessionBase):
    def __init__(self, player_id, game_id, target_latency=50):
        if target_latency<5 or target_latency>100:
            raise ValueError("Hedef gecikme 5-100 arasında olmalıdır")
        secilen_sunucu = Server.sunucu_bul(gecikme_beklentisi=True)
        if secilen_sunucu.anlik_ping + 3 > target_latency:
            raise ValueError(f"Hedeflenen düşük gecikmeyi sağlayacak sunucu bulunamadı.")
        self._target_latency = target_latency
        super().__init__(player_id, game_id, server=secilen_sunucu)
        self._resolution = "1080p Performance"

    @property
    def resolution(self):
        return self._resolution

    @property
    def anlik_toplam_gecikme(self):
        return round(self._server.anlik_ping + 3, 2)

    @property
    def target_latency(self):
        return self._target_latency

    def maliyet(self):
        if self._target_latency < 15:
            return self.duration_minutes * 28
        elif self._target_latency < 30:
            return self.duration_minutes * 20
        else:
            return self.duration_minutes * 15

    def kaynak_tuketimi(self):
        veri_kullanimi = round(0.10 * self.duration_minutes, 2)
        cpu_kullanimi_yuzde = 20
        if self.status == "running":
            return veri_kullanimi, cpu_kullanimi_yuzde
        return veri_kullanimi, 0