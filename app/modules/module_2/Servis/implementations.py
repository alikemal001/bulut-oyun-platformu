from datetime import time, datetime

class Server:
    aktif_sunucular = []
    def __init__(self,bolge="TR",kapasite=1000,baz_ping=12):
        self.bolge = bolge
        self.kapasite = kapasite
        self.baz_ping = baz_ping
        self.aktif_oyuncular = []
        self.normal_kuyruk = []
        self.oncelikli_kuyruk = []
        self.duraklatilanlar = []
        self.sira_onceliklide = True
        self.start_time = {}
        Server.sunucu_ekle(self)

    @property
    def bolge(self):
        return self.__bolge

    @bolge.setter
    def bolge(self,yeni):
        if not isinstance(yeni,str):
            raise ValueError("Bölge string olmalıdır")
        yeni = yeni.strip().upper()
        if not yeni.strip():
            raise ValueError("Bölge adı boş olamaz")
        if any(s.bolge == yeni for s in Server.aktif_sunucular):
            raise ValueError("Bu bölgede zaten bir sunucu mevcut")
        self.__bolge = yeni

    @property
    def kapasite(self):
        return self.__kapasite

    @kapasite.setter
    def kapasite(self,yeni):
        if not isinstance(yeni,int):
            raise ValueError("Kapasite integer olmalıdır")
        if yeni <= 0:
            raise ValueError("Kapasite pozitif bir tam sayı olmalıdır")
        self.__kapasite = yeni

    @property
    def baz_ping(self):
        return self.__baz_ping

    @baz_ping.setter
    def baz_ping(self,yeni):
        if not isinstance(yeni,int):
            raise ValueError("Baz ping integer olmalıdır")
        if yeni <= 0:
            raise ValueError("Baz ping pozitif bir tam sayı olmalıdır")
        self.__baz_ping = yeni

    @property
    def doluluk_orani(self):
        return len(self.aktif_oyuncular) / self.kapasite

    @property
    def anlik_ping(self):
        toplam_yuk = len(self.aktif_oyuncular) + len(self.normal_kuyruk) + len(self.oncelikli_kuyruk)
        return round(self.__baz_ping + ((toplam_yuk / self.__kapasite) * 30), 2)

    @classmethod
    def sunucu_ekle(cls,sunucu):
        if not isinstance(sunucu,Server):
            raise ValueError("Sunucu nesnesi olmalıdır")
        if sunucu in cls.aktif_sunucular:
            raise ValueError("Bu sunucu zaten aktif sunucular listesinde mevcut")
        cls.aktif_sunucular.append(sunucu)

    @classmethod
    def sunucu_sil(cls,sunucu):
        if not isinstance(sunucu,Server):
            raise ValueError("Sunucu nesnesi olmalıdır")
        if sunucu not in cls.aktif_sunucular:
            raise ValueError("Bu sunucu aktif sunucular listesinde mevcut değil")
        cls.aktif_sunucular.remove(sunucu)

    @classmethod
    def sunucu_listele(cls):
        return cls.aktif_sunucular

    @classmethod
    def sunucu_bul(cls,gecikme_beklentisi=False):
        if not cls.aktif_sunucular:
            raise ValueError("Sistemde aktif sunucu bulunamadı.")
        if gecikme_beklentisi == False:
            secilen_sunucu = cls.aktif_sunucular[0]
            en_dusuk_ping = cls.aktif_sunucular[0].anlik_ping
            for sunucu in cls.aktif_sunucular:
                if sunucu.anlik_ping < en_dusuk_ping:
                    en_dusuk_ping = sunucu.anlik_ping
                    secilen_sunucu = sunucu
            return secilen_sunucu
        
        secilen_sunucu = None
        en_dusuk_ping = None
        for sunucu in cls.aktif_sunucular:
            if sunucu.doluluk_orani < 0.8:
                if secilen_sunucu is None:
                    secilen_sunucu = sunucu
                    en_dusuk_ping = sunucu.anlik_ping
                elif sunucu.anlik_ping < en_dusuk_ping:
                    en_dusuk_ping = sunucu.anlik_ping
                    secilen_sunucu = sunucu
        if secilen_sunucu is None:
            raise ValueError("Tüm sunucular %80 doluluk oranının üzerinde. Lütfen daha sonra tekrar deneyin.")
        return secilen_sunucu

    @classmethod
    def sunucu_sec(cls,bolge):
        bolge = bolge.strip().upper()
        for sunucu in cls.aktif_sunucular:
            if sunucu.bolge == bolge:
                return sunucu
        raise ValueError("Bu bölgede aktif bir sunucu bulunamadı.")

    def oturum_baslat(self, player_id):
        for sunucu in Server.aktif_sunucular:
            if (player_id in sunucu.aktif_oyuncular or player_id in sunucu.normal_kuyruk or
                player_id in sunucu.oncelikli_kuyruk or player_id in sunucu.duraklatilanlar):
                raise ValueError("Zaten mevcut bir oturumunuz var.")

        if len(self.aktif_oyuncular) < self.kapasite:
            self.aktif_oyuncular.append(player_id)
            return self.running(player_id)
        self.normal_kuyruk.append(player_id)
        return "queued"

    def sira_bilgisi(self,player_id):
        if player_id in self.aktif_oyuncular:
            return "running", 0
        if player_id in self.oncelikli_kuyruk:
            return "queued", self.oncelikli_kuyruk.index(player_id) + 1
        if player_id in self.normal_kuyruk:
            return "queued", self.normal_kuyruk.index(player_id) + 1
        if player_id in self.duraklatilanlar:
            return "paused", 0
        raise ValueError("Oturum bulunamadı.")

    def koltuk_doldur(self):
        while len(self.aktif_oyuncular) < self.kapasite and (self.oncelikli_kuyruk or self.normal_kuyruk):
            if self.sira_onceliklide and self.oncelikli_kuyruk:
                alinan = self.oncelikli_kuyruk.pop(0)
                self.aktif_oyuncular.append(alinan)
                self.running(alinan)
            elif not self.sira_onceliklide and self.normal_kuyruk:
                alinan = self.normal_kuyruk.pop(0)
                self.aktif_oyuncular.append(alinan)
                self.running(alinan)
            self.sira_onceliklide = not self.sira_onceliklide

    def pause(self,player_id):
        if player_id not in self.aktif_oyuncular:
            raise ValueError("Sadece aktif oynayan oturum duraklatılabilir.")
        self.aktif_oyuncular.remove(player_id)
        self.duraklatilanlar.append(player_id)
        gecen_sure_dakika = (datetime.now() - self.start_time[player_id]).total_seconds() // 60
        self.start_time[player_id] = None
        self.koltuk_doldur()
        return "paused", gecen_sure_dakika

    def resume(self, player_id):
        if player_id not in self.duraklatilanlar:
            raise ValueError("Duraklatılmış oturum bulunamadı.")
        self.duraklatilanlar.remove(player_id)

        if len(self.aktif_oyuncular) < self.kapasite:
            self.aktif_oyuncular.append(player_id)
            return self.running(player_id)
        self.oncelikli_kuyruk.append(player_id)
        return "queued"

    def finish(self,player_id):
        if player_id in self.aktif_oyuncular:
            self.aktif_oyuncular.remove(player_id)
            self.koltuk_doldur()
        elif player_id in self.normal_kuyruk:
            self.normal_kuyruk.remove(player_id)
        elif player_id in self.oncelikli_kuyruk:
            self.oncelikli_kuyruk.remove(player_id)
        elif player_id in self.duraklatilanlar:
            self.duraklatilanlar.remove(player_id)
        else:
            raise ValueError("Oturum bulunamadı.")
        baslangic = self.start_time.pop(player_id, None)
        if baslangic is not None:
            gecen_sure_dakika = (datetime.now() - baslangic).total_seconds() // 60
            return "finished", gecen_sure_dakika
        return "finished", 0

    def running(self,player_id):
        self.start_time[player_id] = datetime.now()
        return "running"

    def sure_yollama(self,player_id):
        if self.start_time.get(player_id) is None:
            return None
        gecen_sure_dakika = (datetime.now() - self.start_time[player_id]).total_seconds() // 60
        self.start_time[player_id] = datetime.now()
        return gecen_sure_dakika