class CloudGamingError(Exception):
    """Sistemdeki tüm özel hataların türediği ana taban sınıf."""
    def __init__(self, mesaj, detay=None):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.detay = detay

    def __str__(self):
        if self.detay is not None:
            return f"{self.mesaj} (Detay: {self.detay})"
        return self.mesaj


class GecersizParametreHatasi(CloudGamingError):
    """ID, bitrate, hedef ping veya bölge gibi parametrelerin aralık/tip hataları."""
    pass


class SunucuHatasi(CloudGamingError):
    """Uygun sunucu bulunamaması, kapasite doluluğu veya hedef pingin sağlanamaması."""
    pass


class OturumDurumHatasi(CloudGamingError):
    """Oturumun mevcut durumuna (running/paused/finished) aykırı işlem denemeleri."""
    pass


class KayitBulunamadiHatasi(CloudGamingError):
    """Sunucuda veya depoda (Repository) aranan oturum/oyuncu kaydının olmaması."""
    pass


class BakiyeHatasi(CloudGamingError):
    """Cüzdan bakiyesinin oturum başlatmak veya ödemeyi tamamlamak için yetersiz olması."""
    pass


class YetkiHatasi(CloudGamingError):
    """Yalnızca admin yetkisine sahip kullanıcıların yapabileceği işlem denemeleri."""
    pass