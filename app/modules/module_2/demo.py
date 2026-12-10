import os
import sys
import tempfile
from datetime import datetime, timedelta

# Doğrudan dosya çalıştırıldığında proje kökünü import yoluna ekler
PROJE_KOKU = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from app.modules.module_2.error import BakiyeHatasi, GecersizParametreHatasi, OturumDurumHatasi
from app.modules.module_2.repository import Authentication_System, SessionRepository
from app.modules.module_2.Servis import BillingService, Server
from app.modules.module_2.session import game_session_base
from app.modules.module_2.session.game_session_base import GameSessionBase
from app.modules.module_2.session.sub_sessions import (
    HighQualitySession,
    LowLatencySession,
    StandardSession,
)


# Çok biçimlilik örneği 1: Farklı oturum sınıflarının toplam maliyetini tek arayüzden hesaplar
def toplam_oturum_maliyeti_hesapla(oturumlar: list[GameSessionBase]) -> float:
    toplam = 0
    for oturum in oturumlar:
        # Her alt sınıf kendi tarife kuralına göre maliyet() metodunu çalıştırır
        toplam += oturum.maliyet()
    return toplam


# Çok biçimlilik örneği 2: Farklı oturum türlerinin veri ve CPU tüketimini tek döngüde raporlar
def kaynak_tuketimi_raporla(oturumlar: list[GameSessionBase]) -> list[str]:
    raporlar = []
    for oturum in oturumlar:
        veri_gb, cpu_yuzde = oturum.kaynak_tuketimi()
        sure_metni = GameSessionBase.sure_formatla(oturum.duration_minutes)
        satir = (
            f"[{oturum.__class__.__name__}] ID:{oturum.session_id} | "
            f"Süre:{sure_metni} | Veri:{veri_gb} GB | CPU:%{cpu_yuzde} | "
            f"Ücret:{BillingService.tutar_formatla(oturum.maliyet())}"
        )
        raporlar.append(satir)
    return raporlar


# Modül 2'nin tüm akışlarını (kayıt, cüzdan, sunucu, oturum, kuyruk, çok biçimlilik, hata) çalıştırır
def demo_calistir():
    Server.aktif_sunucular.clear()
    GameSessionBase.session_id_katalog.clear()

    eski_veritabani = game_session_base.veritabani
    with tempfile.TemporaryDirectory() as gecici_dizin:
        try:
            auth_dosya = os.path.join(gecici_dizin, "auth_demo.json")
            cuzdan_dosya = os.path.join(gecici_dizin, "cuzdan_demo.json")
            session_dosya = os.path.join(gecici_dizin, "session_demo.json")

            # Demo sırasında gerçek JSON dosyalarına dokunmamak için geçici depo bağla
            game_session_base.veritabani = SessionRepository(json_dosya=session_dosya)
            auth = Authentication_System(db_path=auth_dosya)
            billing = BillingService(dosya_yolu=cuzdan_dosya)

            print("=== 1. KULLANICI KAYIT VE GİRİŞ ===")
            oyuncu1 = auth.register_player("emre", "sifre123", "sifre123")
            oyuncu2 = auth.register_player("zeynep", "parola456", "parola456")
            oyuncu3 = auth.register_player("kerem", "gizli789", "gizli789")
            oyuncu4 = auth.register_player("ayse", "pass321", "pass321")
            giris_yapan = auth.login_player("emre", "sifre123")
            print(f"Giriş başarılı: {giris_yapan.nick_name} (ID: {giris_yapan.id})")

            print("\n=== 2. CÜZDAN BAKİYE YÜKLEME VE ÖN KONTROL ===")
            # 200 TL üzeri yüklemede %10 bonus uygulanır
            print("Emre yeni bakiye:", BillingService.tutar_formatla(billing.bakiye_yukle(oyuncu1.id, 300)))
            print("Zeynep yeni bakiye:", BillingService.tutar_formatla(billing.bakiye_yukle(oyuncu2.id, 250)))
            print("Kerem yeni bakiye:", BillingService.tutar_formatla(billing.bakiye_yukle(oyuncu3.id, 150)))
            print("Ayşe bakiye (yüklenmedi):", BillingService.tutar_formatla(billing.bakiye_sorgula(oyuncu4.id)))

            print("\n=== 3. SUNUCU KURULUMU ===")
            tr_sunucu = Server("tr", kapasite=4, baz_ping=12)
            eu_sunucu = Server("eu", kapasite=4, baz_ping=22)
            print(f"TR Ping: {tr_sunucu.anlik_ping} ms ({Server.ping_kalite_sinifi(tr_sunucu.anlik_ping)})")
            print(f"EU Ping: {eu_sunucu.anlik_ping} ms ({Server.ping_kalite_sinifi(eu_sunucu.anlik_ping)})")

            print("\n=== 4. YETERSİZ BAKİYE HATASI TESTİ ===")
            try:
                StandardSession(oyuncu4.id, 554120, billing, server="TR")
            except BakiyeHatasi as hata:
                print(f"Beklenen hata yakalandı: {hata}")

            print("\n=== 5. FARKLI OTURUM TÜRLERİNİN BAŞLATILMASI ===")
            std_oturum = StandardSession(oyuncu1.id, 554120, billing, server="TR")
            hq_oturum = HighQualitySession(oyuncu2.id, 661230, bitrate=60, billing_service=billing, server="EU")
            ll_oturum = LowLatencySession(oyuncu3.id, 772340, billing, target_latency=25)
            print(f"Eş zamanlı aktif oturum (Server): {Server.es_zamanli_oturum_sayisi()}")
            print(f"Eş zamanlı aktif oturum (Repo): {game_session_base.veritabani.es_zamanli_oturum_sayisi()}")

            # Aynı oyuncunun ikinci oturum açma denemesi
            try:
                StandardSession(oyuncu1.id, 554120, billing, server="TR")
            except OturumDurumHatasi as hata:
                print(f"Çift oturum engellendi: {hata}")

            print("\n=== 6. SÜRE SİMÜLASYONU, DURAKLATMA VE BİTRATE DEĞİŞİMİ ===")
            # Süreleri simüle etmek için başlangıç zamanlarını geriye al
            tr_sunucu.start_time[oyuncu1.id] = datetime.now() - timedelta(minutes=25)
            eu_sunucu.start_time[oyuncu2.id] = datetime.now() - timedelta(minutes=10)
            tr_sunucu.start_time[oyuncu3.id] = datetime.now() - timedelta(minutes=15)

            std_oturum.pause()
            print(f"Emre duraklatıldı -> durum: {std_oturum.status}, süre: {std_oturum.duration_minutes} dk")
            std_oturum.resume()
            print(f"Emre devam etti -> durum: {std_oturum.status}")

            # HighQualitySession 10 dk 4K oynadıktan sonra 2K bitrate'e geçiş yapıyor
            hq_oturum.bitrate = 35
            eu_sunucu.start_time[oyuncu2.id] = datetime.now() - timedelta(minutes=10)

            print("\n=== 7. OTURUMLARI SONLANDIRMA VE ÇOK BİÇİMLİLİK RAPORU ===")
            oturum_listesi = [std_oturum, hq_oturum, ll_oturum]
            for oturum in oturum_listesi:
                oturum.finished()

            for satir in kaynak_tuketimi_raporla(oturum_listesi):
                print(satir)

            genel_maliyet = toplam_oturum_maliyeti_hesapla(oturum_listesi)
            print("Çok biçimli toplam maliyet:", BillingService.tutar_formatla(genel_maliyet))
            print("Depo toplam gelir:", BillingService.tutar_formatla(game_session_base.veritabani.toplam_gelir()))
            print("Emre kalan bakiye:", BillingService.tutar_formatla(billing.bakiye_sorgula(oyuncu1.id)))

            print("\n=== 8. GEÇMİŞ FİLTRELEME VE KAYIT SİLME ===")
            eu_gecmis = game_session_base.veritabani.gecmis_filtrele(bolge="eu")
            print(f"EU bölgesi geçmiş oyuncu sayısı: {len(eu_gecmis)}")
            game_session_base.veritabani.delete_session(oyuncu3.id, ll_oturum.session_id)
            print("Kerem'in geçmiş oturumu başarıyla silindi.")

            try:
                Server.ping_kalite_sinifi(-5)
            except GecersizParametreHatasi as hata:
                print(f"Geçersiz parametre yakalandı: {hata}")
        finally:
            game_session_base.veritabani = eski_veritabani


if __name__ == "__main__":
    demo_calistir()
