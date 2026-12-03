from datetime import datetime, timedelta


# Bulut oyun sunucularını, kuyrukları ve aktif oyuncu oturumlarını yöneten sınıf
class Server:
    # Sistemde oluşturulan tüm aktif sunucuların tutulduğu liste
    aktif_sunucular = []

    # Yeni bir sunucu oluşturur, kuyruk/oyuncu listelerini hazırlar ve aktif sunuculara ekler
    def __init__(self, bolge="TR", kapasite=1000, baz_ping=12):
        self.bolge = bolge
        self.kapasite = kapasite
        self.baz_ping = baz_ping
        self.aktif_oyuncular = []
        self.normal_kuyruk = []
        self.oncelikli_kuyruk = []
        self.duraklatilanlar = []
        # Öncelikli ve normal kuyruktan sırayla oyuncu almak için geçiş bayrağı
        self.sira_onceliklide = True
        # Her aktif oyuncunun mevcut oturum parçasının başlangıç zamanı
        self.start_time = {}
        Server.sunucu_ekle(self)

    # Sunucunun bölge kodunu döndürür
    @property
    def bolge(self):
        return self.__bolge

    # Sunucu bölge kodunu doğrular, büyük harfe çevirir ve aynı bölgede çakışma olmamasını sağlar
    @bolge.setter
    def bolge(self, yeni):
        if not isinstance(yeni, str):
            raise ValueError("Bölge string olmalıdır")
        yeni = yeni.strip().upper()
        if not yeni:
            raise ValueError("Bölge adı boş olamaz")
        # Kendisi hariç başka bir sunucuda aynı bölge adı kullanılıyorsa hata fırlat
        if any(s is not self and s.bolge == yeni for s in Server.aktif_sunucular):
            raise ValueError("Bu bölgede zaten bir sunucu mevcut")
        self.__bolge = yeni

    # Sunucunun eş zamanlı maksimum oyuncu kapasitesini döndürür
    @property
    def kapasite(self):
        return self.__kapasite

    # Kapasitenin pozitif bir tam sayı (bool hariç) olduğunu doğrular
    @kapasite.setter
    def kapasite(self, yeni):
        if isinstance(yeni, bool) or not isinstance(yeni, int):
            raise ValueError("Kapasite integer olmalıdır")
        if yeni <= 0:
            raise ValueError("Kapasite pozitif bir tam sayı olmalıdır")
        self.__kapasite = yeni

    # Sunucunun yüksüz temel ping değerini döndürür
    @property
    def baz_ping(self):
        return self.__baz_ping

    # Baz ping değerinin pozitif bir tam sayı (bool hariç) olduğunu doğrular
    @baz_ping.setter
    def baz_ping(self, yeni):
        if isinstance(yeni, bool) or not isinstance(yeni, int):
            raise ValueError("Baz ping integer olmalıdır")
        if yeni <= 0:
            raise ValueError("Baz ping pozitif bir tam sayı olmalıdır")
        self.__baz_ping = yeni

    # Sunucudaki aktif oyuncuların toplam kapasiteye oranını (0.0 - 1.0) hesaplar
    @property
    def doluluk_orani(self):
        return len(self.aktif_oyuncular) / self.kapasite

    # Aktif oyuncular ve kuyruktaki toplam yüke göre tahmini anlık ping değerini hesaplar
    @property
    def anlik_ping(self):
        toplam_yuk = len(self.aktif_oyuncular) + len(self.normal_kuyruk) + len(self.oncelikli_kuyruk)
        return round(self.__baz_ping + ((toplam_yuk / self.__kapasite) * 30), 2)

    # Yeni bir Server nesnesini sistemdeki aktif sunucular listesine ekler
    @classmethod
    def sunucu_ekle(cls, sunucu):
        if not isinstance(sunucu, Server):
            raise ValueError("Sunucu nesnesi olmalıdır")
        if sunucu in cls.aktif_sunucular:
            raise ValueError("Bu sunucu zaten aktif sunucular listesinde mevcut")
        cls.aktif_sunucular.append(sunucu)

    # Verilen Server nesnesini aktif sunucular listesinden çıkarır
    @classmethod
    def sunucu_sil(cls, sunucu):
        if not isinstance(sunucu, Server):
            raise ValueError("Sunucu nesnesi olmalıdır")
        if sunucu not in cls.aktif_sunucular:
            raise ValueError("Bu sunucu aktif sunucular listesinde mevcut değil")
        cls.aktif_sunucular.remove(sunucu)

    # Sistemdeki tüm aktif sunucuların listesini döndürür
    @classmethod
    def sunucu_listele(cls):
        return cls.aktif_sunucular

    # En düşük ping değerine sahip uygun sunucuyu bulur (gecikme beklentisi varsa %80 doluluk altını filtreler)
    @classmethod
    def sunucu_bul(cls, gecikme_beklentisi=False):
        if not cls.aktif_sunucular:
            raise ValueError("Sistemde aktif sunucu bulunamadı.")
        if not gecikme_beklentisi:
            secilen_sunucu = cls.aktif_sunucular[0]
            en_dusuk_ping = cls.aktif_sunucular[0].anlik_ping
            for sunucu in cls.aktif_sunucular:
                if sunucu.anlik_ping < en_dusuk_ping:
                    en_dusuk_ping = sunucu.anlik_ping
                    secilen_sunucu = sunucu
            return secilen_sunucu

        # Düşük gecikme beklentisinde yalnızca %80 doluluk altındaki sunucular değerlendirilir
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

    # Verilen bölge koduna göre aktif sunucuyu seçer
    @classmethod
    def sunucu_sec(cls, bolge):
        if not isinstance(bolge, str):
            raise ValueError("Bölge adı string olmalıdır.")
        bolge = bolge.strip().upper()
        for sunucu in cls.aktif_sunucular:
            if sunucu.bolge == bolge:
                return sunucu
        raise ValueError("Bu bölgede aktif bir sunucu bulunamadı.")

    # Oyuncu için oturum başlatır; kapasite varsa oyuna alır, yoksa normal kuyruğa ekler
    def oturum_baslat(self, player_id):
        # Oyuncunun herhangi bir sunucuda açık/kuyrukta/duraklatılmış oturumu olmamalı
        for sunucu in Server.aktif_sunucular:
            if (player_id in sunucu.aktif_oyuncular or player_id in sunucu.normal_kuyruk or
                player_id in sunucu.oncelikli_kuyruk or player_id in sunucu.duraklatilanlar):
                raise ValueError("Zaten mevcut bir oturumunuz var.")

        if len(self.aktif_oyuncular) < self.kapasite:
            self.aktif_oyuncular.append(player_id)
            return self.running(player_id)
        self.normal_kuyruk.append(player_id)
        return "queued"

    # Oyuncunun sunucudaki mevcut durumunu ve kuyruktaysa sırasını döndürür
    def sira_bilgisi(self, player_id):
        if player_id in self.aktif_oyuncular:
            return "running", 0
        if player_id in self.oncelikli_kuyruk:
            return "queued", self.oncelikli_kuyruk.index(player_id) + 1
        if player_id in self.normal_kuyruk:
            return "queued", self.normal_kuyruk.index(player_id) + 1
        if player_id in self.duraklatilanlar:
            return "paused", 0
        raise ValueError("Oturum bulunamadı.")

    # Sunucuda yer açıldığında öncelikli ve normal kuyruklardan sırayla oyuncu alıp oyuna dahil eder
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
            # Bir sonraki boş koltuk için diğer kuyruğa sıra ver
            self.sira_onceliklide = not self.sira_onceliklide

    # Aktif oturumu duraklatır, geçen süreyi dakika olarak hesaplar ve boşalan koltuğu kuyruktan doldurur
    def pause(self, player_id):
        if player_id not in self.aktif_oyuncular:
            raise ValueError("Sadece aktif oynayan oturum duraklatılabilir.")
        self.aktif_oyuncular.remove(player_id)
        self.duraklatilanlar.append(player_id)
        gecen_sure_dakika = int((datetime.now() - self.start_time[player_id]).total_seconds() // 60)
        self.start_time[player_id] = None
        self.koltuk_doldur()
        return "paused", gecen_sure_dakika

    # Duraklatılmış oturumu devam ettirir; yer varsa oyuna alır, yoksa öncelikli kuyruğa ekler
    def resume(self, player_id):
        if player_id not in self.duraklatilanlar:
            raise ValueError("Duraklatılmış oturum bulunamadı.")
        self.duraklatilanlar.remove(player_id)

        if len(self.aktif_oyuncular) < self.kapasite:
            self.aktif_oyuncular.append(player_id)
            return self.running(player_id)
        self.oncelikli_kuyruk.append(player_id)
        return "queued"

    # Oyuncunun oturumunu tamamen sonlandırır, listeden temizler ve son aktif parçadaki süreyi döndürür
    def finish(self, player_id):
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
            gecen_sure_dakika = int((datetime.now() - baslangic).total_seconds() // 60)
            return "finished", gecen_sure_dakika
        return "finished", 0

    # Oyuncunun aktif oyun başlangıç zamanını kaydedip durumunu "running" olarak döndürür
    def running(self, player_id):
        self.start_time[player_id] = datetime.now()
        return "running"

    # Aktif oturumda biriken tam dakikaları döndürür; kalan saniyeleri kaybetmeden başlangıç zamanını ilerletir
    def sure_yollama(self, player_id):
        baslangic = self.start_time.get(player_id)
        if baslangic is None:
            return None
        gecen_sure_dakika = int((datetime.now() - baslangic).total_seconds() // 60)
        # Sadece hesaba katılan tam dakikalar kadar başlangıç zamanını ileri al ki artan saniyeler kaybolmasın
        if gecen_sure_dakika > 0:
            self.start_time[player_id] = baslangic + timedelta(minutes=gecen_sure_dakika)
        return gecen_sure_dakika
