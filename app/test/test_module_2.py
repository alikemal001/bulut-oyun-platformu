import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

# Test dosyası doğrudan çalıştırıldığında proje kökünü import yoluna ekler
PROJE_KOKU = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from app.modules.module_2 import (
    Authentication_System,
    BakiyeHatasi,
    BillingService,
    CloudGamingError,
    GameSessionBase,
    GecersizParametreHatasi,
    HighQualitySession,
    KayitBulunamadiHatasi,
    LowLatencySession,
    OturumDurumHatasi,
    Person,
    Server,
    SessionRepository,
    StandardSession,
    SunucuHatasi,
    YetkiHatasi,
)
from app.modules.module_2.demo import kaynak_tuketimi_raporla, toplam_oturum_maliyeti_hesapla
from app.modules.module_2.session import game_session_base


# Tüm test sınıfları için izole geçici JSON ortamı ve temiz sunucu durumu sağlayan taban test sınıfı
class Module2TestBase(unittest.TestCase):
    # Her testten önce sunucu, katalog ve geçici veritabanı dosyalarını sıfırdan hazırlar
    def setUp(self):
        self._gecici_dizin = tempfile.TemporaryDirectory()
        self.auth_path = os.path.join(self._gecici_dizin.name, "test_auth.json")
        self.cuzdan_path = os.path.join(self._gecici_dizin.name, "test_cuzdan.json")
        self.session_path = os.path.join(self._gecici_dizin.name, "test_session.json")

        Server.aktif_sunucular.clear()
        GameSessionBase.session_id_katalog.clear()

        # Gerçek JSON dosyalarının değişmemesi için geçici veritabanı nesneleri bağla
        self._eski_veritabani = game_session_base.veritabani
        self.repo = SessionRepository(json_dosya=self.session_path)
        game_session_base.veritabani = self.repo
        self.billing = BillingService(dosya_yolu=self.cuzdan_path)
        self.auth = Authentication_System(db_path=self.auth_path)

        self.tr_server = Server("TR", kapasite=2, baz_ping=10)
        self.eu_server = Server("EU", kapasite=2, baz_ping=25)

        for pid in (100001, 100002, 100003, 100004):
            self.billing.bakiye_yukle(pid, 500)

    # Her test sonunda geçici dosyaları ve sınıf düzeyindeki listeleri temizler
    def tearDown(self):
        game_session_base.veritabani = self._eski_veritabani
        Server.aktif_sunucular.clear()
        GameSessionBase.session_id_katalog.clear()
        self._gecici_dizin.cleanup()


# 1. Oturum Oluşturma Testleri
class TestOturumOlusturma(Module2TestBase):
    # StandardSession oluşturulduğunda çözünürlük, durum ve kimlik alanlarının doğruluğunu test eder
    def test_standard_session_olusturma(self):
        oturum = StandardSession(100001, 500001, self.billing, server="TR")
        self.assertEqual(oturum.player_id, 100001)
        self.assertEqual(oturum.game_id, 500001)
        self.assertEqual(oturum.resolution, "1080p HD")
        self.assertEqual(oturum.status, "running")
        self.assertIn(oturum.session_id, GameSessionBase.session_id_katalog)

    # HighQualitySession oluşturulduğunda bitrate değerine göre 4K/2K/1080p atanmasını test eder
    def test_high_quality_session_cozunurluk_atama(self):
        s_4k = HighQualitySession(100001, 500001, 65, self.billing, server="TR")
        s_2k = HighQualitySession(100002, 500002, 40, self.billing, server="TR")
        s_hd = HighQualitySession(100003, 500003, 20, self.billing, server="EU")
        self.assertEqual(s_4k.resolution, "4K")
        self.assertEqual(s_2k.resolution, "2K")
        self.assertEqual(s_hd.resolution, "1080p")

    # LowLatencySession oluşturulduğunda en düşük gecikmeli uygun sunucunun seçilmesini test eder
    def test_low_latency_session_olusturma(self):
        oturum = LowLatencySession(100001, 500001, self.billing, target_latency=30)
        self.assertEqual(oturum.server.bolge, "TR")
        self.assertEqual(oturum.resolution, "1080p Performance")
        self.assertEqual(oturum.target_latency, 30)
        self.assertLessEqual(oturum.anlik_toplam_gecikme, 30)

    # Hedef gecikme sağlanamadığında SunucuHatasi fırlatılmasını test eder
    def test_low_latency_hedef_saglanamazsa_hata(self):
        with self.assertRaises(SunucuHatasi):
            LowLatencySession(100001, 500001, self.billing, target_latency=10)

    # Geçersiz oyuncu ID, oyun ID, bitrate ve target_latency değerlerinde GecersizParametreHatasi test eder
    def test_gecersiz_parametrelerle_oturum_acma_reddi(self):
        with self.assertRaises(GecersizParametreHatasi):
            StandardSession(123, 500001, self.billing, server="TR")
        with self.assertRaises(GecersizParametreHatasi):
            StandardSession(True, 500001, self.billing, server="TR")
        with self.assertRaises(GecersizParametreHatasi):
            StandardSession(100001, "abc", self.billing, server="TR")
        with self.assertRaises(GecersizParametreHatasi):
            HighQualitySession(100001, 500001, 90, self.billing, server="TR")
        with self.assertRaises(GecersizParametreHatasi):
            LowLatencySession(100001, 500001, self.billing, target_latency=200)
        with self.assertRaises(GecersizParametreHatasi):
            StandardSession(100001, 500001, "gecersiz_cuzdan", server="TR")

    # Bakiyesi yetersiz oyuncunun oturum açmasının BakiyeHatasi ile engellenmesini test eder
    def test_yetersiz_bakiye_oturum_baslatma_engeli(self):
        with self.assertRaises(BakiyeHatasi):
            StandardSession(199999, 500001, self.billing, server="TR")
        self.assertEqual(Server.es_zamanli_oturum_sayisi(), 0)

    # Aynı oyuncunun ikinci bir aktif oturum açmasının OturumDurumHatasi ile engellenmesini test eder
    def test_ayni_oyuncu_ikinci_oturum_engeli(self):
        StandardSession(100001, 500001, self.billing, server="TR")
        with self.assertRaises(OturumDurumHatasi):
            StandardSession(100001, 500002, self.billing, server="EU")


# 2. Durum Geçişi Testleri
class TestDurumGecisi(Module2TestBase):
    # Aktif oturumun pause -> resume -> finished geçişlerini doğru yaptığını test eder
    def test_running_paused_running_finished_gecisi(self):
        oturum = StandardSession(100001, 500001, self.billing, server="TR")
        self.assertEqual(oturum.status, "running")

        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=12)
        oturum.pause()
        self.assertEqual(oturum.status, "paused")
        self.assertEqual(oturum.duration_minutes, 12)

        oturum.resume()
        self.assertEqual(oturum.status, "running")

        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=8)
        oturum.finished()
        self.assertEqual(oturum.status, "finished")
        self.assertEqual(oturum.duration_minutes, 20)
        self.assertIsNone(oturum.sira)

    # Sunucu kapasitesi dolduğunda yeni oyuncunun kuyruğa girip yer açılınca oyuna geçmesini test eder
    def test_kuyruk_ve_koltuk_doldurma_gecisi(self):
        o1 = StandardSession(100001, 500001, self.billing, server="TR")
        o2 = StandardSession(100002, 500002, self.billing, server="TR")
        o3 = StandardSession(100003, 500003, self.billing, server="TR")

        self.assertEqual(o1.status, "running")
        self.assertEqual(o2.status, "running")
        self.assertEqual(o3.status, "queued")
        self.assertEqual(o3.sira, 1)

        o1.finished()
        self.assertEqual(o3.status, "running")
        self.assertIsNone(o3.sira)

    # Duraklatılmış oturum tekrar başlatıldığında sunucu doluysa öncelikli kuyruğa alınmasını test eder
    def test_duraklatilan_oyuncu_oncelikli_kuyruga_girer(self):
        o1 = StandardSession(100001, 500001, self.billing, server="TR")
        StandardSession(100002, 500002, self.billing, server="TR")
        StandardSession(100003, 500003, self.billing, server="TR")

        o1.pause()
        self.assertEqual(o1.status, "paused")
        o1.resume()
        self.assertEqual(o1.status, "queued")
        self.assertIn(100001, self.tr_server.oncelikli_kuyruk)

    # Bitmiş oturumda bitrate değiştirilmesinin reddedilmesini ve ikinci finished() çağrısının güvenliğini test eder
    def test_bitmis_oturum_islemleri(self):
        hq = HighQualitySession(100001, 500001, 60, self.billing, server="TR")
        hq.finished()
        hq.finished()
        with self.assertRaises(OturumDurumHatasi):
            hq.bitrate = 30


# 3. Maliyet, Kaynak Tüketimi, Ödeme ve Çok Biçimlilik Testleri
class TestMaliyetVeOdeme(Module2TestBase):
    # StandardSession maliyet ve kaynak tüketimi hesabını test eder
    def test_standard_session_maliyet_ve_kaynak(self):
        oturum = StandardSession(100001, 500001, self.billing, server="TR")
        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=10)
        oturum.pause()
        self.assertEqual(oturum.maliyet(), 100)
        self.assertEqual(oturum.kaynak_tuketimi(), (1.5, 0))

    # HighQualitySession içinde bitrate değişimi sonrası ağırlıklı maliyet ve ortalama CPU hesabını test eder
    def test_high_quality_agirlikli_maliyet_ve_tahsilat(self):
        baslangic_bakiye = self.billing.bakiye_sorgula(100001)
        hq = HighQualitySession(100001, 500001, 60, self.billing, server="TR")

        # 10 dakika 4K (25 TL/dk = 250 TL)
        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=10)
        hq.bitrate = 35  # 2K'ya geçiş

        # 10 dakika 2K (22 TL/dk = 220 TL)
        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=10)
        hq.finished()

        self.assertEqual(hq.duration_minutes, 20)
        self.assertEqual(hq.maliyet(), 470)
        self.assertEqual(hq.kaynak_tuketimi(), (10.0, 77.5))
        self.assertEqual(self.billing.bakiye_sorgula(100001), round(baslangic_bakiye - 470, 2))

    # LowLatencySession hedef gecikme kademesine göre maliyet hesabını test eder
    def test_low_latency_maliyet_kademeleri(self):
        o1 = LowLatencySession(100001, 500001, self.billing, target_latency=14)
        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=5)
        o1.finished()

        o2 = LowLatencySession(100002, 500002, self.billing, target_latency=25)
        self.tr_server.start_time[100002] = datetime.now() - timedelta(minutes=5)
        o2.finished()

        self.assertEqual(o1.maliyet(), 140)
        self.assertEqual(o2.maliyet(), 100)

    # Farklı oturum alt sınıflarının çok biçimli fonksiyonlarla birlikte işlenmesini test eder
    def test_cok_bicimli_maliyet_ve_raporlama(self):
        o1 = StandardSession(100001, 500001, self.billing, server="TR")
        o2 = HighQualitySession(100002, 500002, 60, self.billing, server="EU")
        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=10)
        self.eu_server.start_time[100002] = datetime.now() - timedelta(minutes=10)
        o1.finished()
        o2.finished()

        self.assertEqual(toplam_oturum_maliyeti_hesapla([o1, o2]), 350)
        rapor = kaynak_tuketimi_raporla([o1, o2])
        self.assertEqual(len(rapor), 2)
        self.assertIn("StandardSession", rapor[0])
        self.assertIn("HighQualitySession", rapor[1])

    # BillingService yükleme bonusu ve statik yardımcı metotları test eder
    def test_billing_bonus_ve_statik_metotlar(self):
        yeni_bakiye = self.billing.bakiye_yukle(100099, 200)
        self.assertEqual(yeni_bakiye, 220.0)
        self.assertEqual(len(self.billing.islem_gecmisi(100099)), 2)
        self.assertEqual(GameSessionBase.sure_formatla(65), "01:05")
        self.assertEqual(BillingService.tutar_formatla(150), "150.00 TL")
        self.assertEqual(Server.ping_kalite_sinifi(18), "Mükemmel")
        self.assertEqual(Server.ping_kalite_sinifi(45), "İyi")


# 4. Repository ve Servis Testleri
class TestRepositoryVeServis(Module2TestBase):
    # SessionRepository kayıt ekleme, bulma, filtreleme, gelir ve silme işlemlerini test eder
    def test_session_repository_crud_ve_filtreleme(self):
        o1 = StandardSession(100001, 500001, self.billing, server="TR")
        o2 = HighQualitySession(100002, 500002, 60, self.billing, server="EU")

        # Canlı filtreleme ve eş zamanlı oturum sayısı
        self.assertEqual(self.repo.es_zamanli_oturum_sayisi(), 2)
        self.assertEqual(Server.es_zamanli_oturum_sayisi(), 2)
        self.assertEqual(Server.es_zamanli_oturum_sayisi("TR"), 1)
        self.assertEqual(len(self.repo.canli_filtrele(durum="running", bolge="tr")), 1)

        self.tr_server.start_time[100001] = datetime.now() - timedelta(minutes=10)
        self.eu_server.start_time[100002] = datetime.now() - timedelta(minutes=10)
        o1.finished()
        o2.finished()

        # Kayıt bulma, geçmiş filtreleme ve toplam gelir
        kayit = self.repo.oturum_bul(100001, o1.session_id)
        self.assertEqual(kayit["oturum_turu"], "StandardSession")
        self.assertEqual(len(self.repo.oyuncu_gecmisi(100001)), 1)
        self.assertEqual(len(self.repo.gecmis_filtrele(bolge="eu")), 1)
        self.assertEqual(self.repo.toplam_gelir(), 350)

        # Kayıt silme ve silinen kaydın bulunamaması
        self.repo.delete_session(100001, o1.session_id)
        with self.assertRaises(KayitBulunamadiHatasi):
            self.repo.oturum_bul(100001, o1.session_id)

    # Authentication_System kayıt, giriş, arama ve doğrulama kurallarını test eder
    def test_authentication_repository(self):
        kisi = self.auth.register_player("emre", "gizli123", "gizli123")
        self.assertIsInstance(kisi, Person)
        self.assertEqual(self.auth.login_player("emre", "gizli123").id, kisi.id)
        self.assertEqual(self.auth.search_id(kisi.id).nick_name, "emre")

        with self.assertRaises(GecersizParametreHatasi):
            self.auth.register_player("   ", "123", "123")
        with self.assertRaises(GecersizParametreHatasi):
            self.auth.register_player("emre", "123", "123")
        with self.assertRaises(CloudGamingError):
            self.auth.login_player("emre", "yanlis_sifre")

    # Admin yetkisi doğrulama, yetki devri ve JSON kalıcılığını test eder
    def test_admin_yetki_sistemi(self):
        admin = self.auth.register_player("patron", "1234", "1234", is_admin=True)
        normal = self.auth.register_player("oyuncu", "1234", "1234")
        self.assertTrue(self.auth.is_admin(admin.id))
        self.assertFalse(self.auth.is_admin(normal.id))

        with self.assertRaises(YetkiHatasi):
            self.auth.require_admin(normal.id)
        with self.assertRaises(YetkiHatasi):
            self.auth.set_admin(normal.id, normal.id, True)

        self.auth.set_admin(admin.id, normal.id, True)
        self.assertTrue(self.auth.is_admin(normal.id))

        # Yeniden yüklendiğinde admin bilgisinin JSON'dan korunduğunu doğrula
        yeniden_auth = Authentication_System(db_path=self.auth_path)
        self.assertTrue(yeniden_auth.is_admin(admin.id))
        self.assertTrue(yeniden_auth.is_admin(normal.id))

    # Server bölge/kapasite doğrulamaları ve sunucu ekleme/silme işlemlerini test eder
    def test_server_yonetimi(self):
        self.assertEqual(Server.sunucu_sec("tr"), self.tr_server)
        self.tr_server.bolge = "TR"
        with self.assertRaises(SunucuHatasi):
            Server("TR", kapasite=10, baz_ping=10)
        with self.assertRaises(GecersizParametreHatasi):
            Server("US", kapasite=True, baz_ping=10)
        Server.sunucu_sil(self.eu_server)
        with self.assertRaises(KayitBulunamadiHatasi):
            Server.sunucu_sil(self.eu_server)

    # Kayıtta girilen yaş bilgisinin JSON'a kaydedildiğini ve girişte geri yüklendiğini test eder
    def test_kayitta_yas_kaliciligi(self):
        kisi = self.auth.register_player("yagiz_test", "sifre123", "sifre123", age=21)
        self.assertEqual(kisi.age, 21)
        for hatali_yas in (-1, True, "21"):
            with self.assertRaises(GecersizParametreHatasi):
                self.auth.register_player(f"u_{hatali_yas}", "123", "123", age=hatali_yas)

        yeniden_auth = Authentication_System(db_path=self.auth_path)
        giris = yeniden_auth.login_player("yagiz_test", "sifre123")
        self.assertEqual(giris.age, 21)


if __name__ == "__main__":
    unittest.main()
