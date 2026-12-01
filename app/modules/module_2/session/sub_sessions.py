from .game_session_base import GameSessionBase
from Servis import Sunucu

class StandardSession(GameSessionBase):

    def __init__(self, player_id, game_id):
        super().__init__(player_id, game_id)
        self.__resolution = "1080p HD"

    @property
    def resolution(self):
        return self.__resolution

    def maliyet(self):
        return self.duration_minutes * 10

    def kaynak_tuketimi(self):
        toplam_veri_kullanimi = 0.15 * self.duration_minutes
        cpu_kullanimi_yuzde = 30
        if self.status == "running":
            return toplam_veri_kullanimi,cpu_kullanimi_yuzde
        return toplam_veri_kullanimi,0

class HighQualitySession(GameSessionBase):
    def __init__(self, player_id, game_id, bitrate):
        super().__init__(player_id, game_id)
        self.__bitrate_time = {}
        self.__resolution = None
        self.__bitrate = None
        self.bitrate = bitrate  # En sonda çağrılmalı ki sözlük hazır olsun

    @property
    def resolution(self):
        return self.__resolution

    @property
    def bitrate(self):
        return self.__bitrate

    @bitrate.setter
    def bitrate(self, yeni):
        if yeni < 15 or yeni > 75:
            raise ValueError("Bitrate 15-75 arasında olmalıdır")
        
        # Önce eski çözünürlükte geçen süreyi mevcut kovaya yaz
        if self.__resolution is not None:
            self._mevcut_sureyi_kaydet()

        # Sonra yeni bitrate ve çözünürlüğe geç
        self.__bitrate = yeni
        self._cozunurluk_guncelle()
        self.__bitrate_time.setdefault(self.__resolution, 0)

    def _cozunurluk_guncelle(self):
        if self.__bitrate > 50:
            self.__resolution = "4K"
        elif self.__bitrate > 29:
            self.__resolution = "2K"
        else:
            self.__resolution = "1080p"

    def _mevcut_sureyi_kaydet(self):
        gecen_sure = Sunucu.sure_yollama(self.player_id)
        if gecen_sure is not None and gecen_sure > 0:
            self.__bitrate_time.setdefault(self.__resolution, 0)
            self.__bitrate_time[self.__resolution] += gecen_sure
            self.sure_ekle(gecen_sure)

    def pause(self):
        status, gecen_zaman = Sunucu.pause(self.player_id)
        self.status_update(status)
        self.sure_ekle(gecen_zaman)
        self.__bitrate_time.setdefault(self.__resolution, 0)
        self.__bitrate_time[self.__resolution] += gecen_zaman

    def finished(self):
        status, gecen_zaman = Sunucu.finish(self.player_id)
        self.status_update(status)
        if gecen_zaman is not None:
            self.sure_ekle(gecen_zaman)
            self.__bitrate_time.setdefault(self.__resolution, 0)
            self.__bitrate_time[self.__resolution] += gecen_zaman

    def maliyet(self):
        tarife = {"1080p": 15, "2K": 22, "4K": 25}
        return sum(sure * tarife[coz] for coz, sure in self.__bitrate_time.items())

    def kaynak_tuketimi(self):
        veri_tarife = {"1080p": 0.25, "2K": 0.40, "4K": 0.60}
        cpu_tarife = {"1080p": 55, "2K": 70, "4K": 85}
        
        veri_kullanimi = sum(sure * veri_tarife[coz] for coz, sure in self.__bitrate_time.items())
        if self.duration_minutes == 0:
            return 0, 0
            
        toplam_cpu = sum(sure * cpu_tarife[coz] for coz, sure in self.__bitrate_time.items())
        ort_cpu_kullanimi = round(toplam_cpu / self.duration_minutes, 2)
        return round(veri_kullanimi, 2), ort_cpu_kullanimi