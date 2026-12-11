import os
import sys
import tempfile
from datetime import datetime, timedelta

# Doğrudan python app/main.py şeklinde çalıştırıldığında proje kökünü import yoluna ekler
PROJE_KOKU = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from app.modules import (
    AchievementProgress,
    AchievementRepository,
    AchievementService,
    Authentication_System,
    BakiyeHatasi,
    BillingService,
    CatalogError,
    CloudGamingError,
    CollectionAchievement,
    EventAchievement,
    GameCatalogService,
    GameSessionBase,
    HighQualitySession,
    LowLatencySession,
    Module1Gateway,
    MultiplayerGame,
    OturumDurumHatasi,
    PlayerAchievementRepository,
    Repo,
    SecretAchievement,
    Server,
    SessionRepository,
    SinglePlayerGame,
    SkillAchievement,
    SocialAchievement,
    SocialAchievementService,
    StandardSession,
    StoryAchievement,
    StreakAchievement,
    VirtualRealityGame,
    game_session_base,
)
from app.modules.module_2.demo import kaynak_tuketimi_raporla, toplam_oturum_maliyeti_hesapla

# Windows konsolunda ANSI renk kodlarını etkinleştirir
if os.name == "nt":
    os.system("")

SIFIRLA = "\033[0m"
KALIN = "\033[1m"
SOLUK = "\033[2m"
CAMGOBEGI = "\033[96m"
YESIL = "\033[92m"
SARI = "\033[93m"
KIRMIZI = "\033[91m"
MOR = "\033[95m"
MAVI = "\033[94m"


# Terminal ekranını işletim sistemine göre temizler
def ekrani_temizle() -> None:
    os.system("cls" if os.name == "nt" else "clear")


# Kullanıcının çıktıyı okuyabilmesi için Enter tuşunu bekler
def devam_bekle() -> None:
    input(f"\n{SOLUK}Devam etmek için Enter'a basın...{SIFIRLA}")


# TUI ekranlarında çerçeveli başlık kutusu yazdırır
def kutu_baslik(baslik: str, renk: str = CAMGOBEGI) -> None:
    genislik = 74
    print(f"{renk}╔{'═' * genislik}╗{SIFIRLA}")
    print(f"{renk}║{KALIN}{baslik.center(genislik)}{SIFIRLA}{renk}║{SIFIRLA}")
    print(f"{renk}╚{'═' * genislik}╝{SIFIRLA}")


# Başarı, uyarı veya hata mesajlarını renkli kutu içinde gösterir
def durum_mesaji(metin: str, tur: str = "bilgi") -> None:
    renk_haritasi = {
        "basari": (YESIL, "✔ BAŞARILI"),
        "hata": (KIRMIZI, "✖ HATA"),
        "uyari": (SARI, "▲ UYARI"),
        "bilgi": (MAVI, "ℹ BİLGİ"),
    }
    renk, etiket = renk_haritasi.get(tur, (MAVI, "ℹ BİLGİ"))
    print(f"\n{renk}{KALIN}[{etiket}]{SIFIRLA} {renk}{metin}{SIFIRLA}")


# Verilen başlık ve satırları hizalı ASCII/Unicode tablo olarak ekrana basar
def tablo_yazdir(basliklar: list[str], satirlar: list[list]) -> None:
    if not satirlar:
        durum_mesaji("Görüntülenecek kayıt bulunamadı.", "uyari")
        return
    metin_satirlar = [[str(h) for h in satir] for satir in satirlar]
    genislikler = [len(b) for b in basliklar]
    for satir in metin_satirlar:
        for i, hucre in enumerate(satir):
            genislikler[i] = max(genislikler[i], len(hucre))
    cizgi_ust = "┌" + "┬".join("─" * (g + 2) for g in genislikler) + "┐"
    cizgi_ara = "├" + "┼".join("─" * (g + 2) for g in genislikler) + "┤"
    cizgi_alt = "└" + "┴".join("─" * (g + 2) for g in genislikler) + "┘"
    print(f"{CAMGOBEGI}{cizgi_ust}{SIFIRLA}")
    baslik_satiri = "│" + "│".join(f" {KALIN}{b.ljust(genislikler[i])}{SIFIRLA}{CAMGOBEGI} " for i, b in enumerate(basliklar)) + "│"
    print(f"{CAMGOBEGI}{baslik_satiri}{SIFIRLA}")
    print(f"{CAMGOBEGI}{cizgi_ara}{SIFIRLA}")
    for satir in metin_satirlar:
        govde = "│" + "│".join(f" {satir[i].ljust(genislikler[i])} " for i in range(len(basliklar))) + "│"
        print(govde)
    print(f"{CAMGOBEGI}{cizgi_alt}{SIFIRLA}")


# Kullanıcıdan tam sayı girişi alır ve geçersiz girişte açıklayıcı uyarı verir
def tamsayi_iste(etiket: str, varsayilan: int | None = None) -> int:
    ek = f" [{varsayilan}]" if varsayilan is not None else ""
    ham = input(f"{etiket}{ek}: ").strip()
    if not ham and varsayilan is not None:
        return varsayilan
    try:
        return int(ham)
    except ValueError as exc:
        raise ValueError(f"'{etiket}' için geçerli bir tam sayı girilmelidir.") from exc


# Kullanıcıdan ondalıklı sayı girişi alır
def ondalik_iste(etiket: str, varsayilan: float | None = None) -> float:
    ek = f" [{varsayilan}]" if varsayilan is not None else ""
    ham = input(f"{etiket}{ek}: ").strip()
    if not ham and varsayilan is not None:
        return varsayilan
    try:
        return float(ham)
    except ValueError as exc:
        raise ValueError(f"'{etiket}' için geçerli bir sayı girilmelidir.") from exc


# Modül 4 birim testlerinin beklediği oturum->başarım entegrasyon senaryosunu çalıştırır
def run_integration() -> list[dict]:
    player_1 = "usr_101"
    player_2 = "usr_202"
    game_1 = "game_space_ops"

    game_repo = AchievementRepository(persist=False)
    player_repo = PlayerAchievementRepository(persist=False)
    service = AchievementService(game_repo, player_repo)

    st_1 = service.define_achievement(StoryAchievement, player_1, game_1, 20, target_chapter=1)
    service.define_achievement(StoryAchievement, player_2, game_1, 20, target_chapter=2)
    service.unlock_achievement(st_1.achievement_id, 1, player_id=player_1, game_id=game_1)

    progress_records = [
        AchievementProgress("100001", player_1, game_1, target=30, points=10),
        AchievementProgress("100002", player_1, game_1, target=60, points=50),
        AchievementProgress("100001", player_2, game_1, target=30, points=10),
    ]

    service.update_progress_from_session(player_1, game_1, duration_minutes=30, progress_records=progress_records)
    service.update_progress_from_session(player_1, game_1, duration_minutes=30, progress_records=progress_records)
    service.update_progress_from_session(player_2, game_1, duration_minutes=15, progress_records=progress_records)

    return service.generate_leaderboard(game_id=game_1, extra_records=progress_records)


# Modül 1, Modül 2 ve Modül 4 arasındaki tüm entegrasyon adımlarını izole ortamda çalıştırır
def run_full_integration() -> dict:
    kutu_baslik("MODÜL 1 → MODÜL 2 → MODÜL 4 TAM ENTEGRASYON SENARYOSU", MOR)
    eski_veritabani = game_session_base.veritabani
    eski_sunucular = list(Server.aktif_sunucular)
    eski_katalog = list(GameSessionBase.session_id_katalog)
    eski_oyunlar = dict(Repo.oyunlar)

    with tempfile.TemporaryDirectory() as gecici_dizin:
        try:
            Server.aktif_sunucular.clear()
            GameSessionBase.session_id_katalog.clear()
            Repo.oyunlar.clear()

            # İzole geçici JSON dosyaları ile tüm modülleri başlat
            katalog_json = os.path.join(gecici_dizin, "games.json")
            auth_json = os.path.join(gecici_dizin, "auth.json")
            cuzdan_json = os.path.join(gecici_dizin, "cuzdan.json")
            session_json = os.path.join(gecici_dizin, "sessions.json")
            game_ach_json = os.path.join(gecici_dizin, "game_achievements.json")
            player_ach_json = os.path.join(gecici_dizin, "player_achievements.json")

            game_repo = Repo(json_path=katalog_json, persist=True)
            catalog_service = GameCatalogService(game_repo)
            catalog_gateway = Module1Gateway(catalog_service)

            session_repo = SessionRepository(json_dosya=session_json)
            game_session_base.veritabani = session_repo
            auth = Authentication_System(db_path=auth_json)
            billing = BillingService(dosya_yolu=cuzdan_json)

            ach_repo = AchievementRepository(json_path=game_ach_json, persist=True)
            player_ach_repo = PlayerAchievementRepository(json_path=player_ach_json, persist=True)
            ach_service = AchievementService(ach_repo, player_ach_repo)
            social_service = SocialAchievementService(ach_repo, player_repository=player_ach_repo)

            print(f"\n{KALIN}{CAMGOBEGI}[ADIM 1] Modül 1 (Katalog): Oyunlar Ekleniyor ve Yayınlanıyor{SIFIRLA}")
            sp_game = catalog_service.create_single_player_game("Uzay Destanı", "RPG", "12+", chapter_count=12)
            mp_game = catalog_service.create_multiplayer_game("Arena Taktik", "FPS", "16+", max_players=10, team_size=5)
            vr_game = catalog_service.create_vr_game("Siber VR", "Action", "12+", required_headset="Meta Quest 3")
            print(f"  + Taslak eklendi: {sp_game.get_summary()}")
            print(f"  + Taslak eklendi: {mp_game.get_summary()}")
            print(f"  + Taslak eklendi: {vr_game.get_summary()}")

            print(f"\n{KALIN}{CAMGOBEGI}[ADIM 2] Modül 2 (Hesap, Cüzdan ve Sunucu Kurulumu){SIFIRLA}")
            p1 = auth.register_player("emre", "sifre123", "sifre123", age=20)
            p2 = auth.register_player("zeynep", "parola456", "parola456", age=21)
            p3 = auth.register_player("kerem", "gizli789", "gizli789", age=19)
            billing.bakiye_yukle(p1.id, 400)
            billing.bakiye_yukle(p2.id, 350)
            tr_sunucu = Server("TR", kapasite=4, baz_ping=10)
            eu_sunucu = Server("EU", kapasite=4, baz_ping=22)
            print(f"  + Oyuncular kayıt oldu: {p1.nick_name}({p1.id}, yaş:{p1.age}), {p2.nick_name}({p2.id}, yaş:{p2.age}), {p3.nick_name}({p3.id}, yaş:{p3.age})")
            print(f"  + Sunucular aktif: TR ({tr_sunucu.anlik_ping}ms), EU ({eu_sunucu.anlik_ping}ms)")

            print(f"\n{KALIN}{CAMGOBEGI}[ADIM 3] Modül 2 → Modül 1 Kural Kontrolleri (Taslak / Yaş / Bakiye){SIFIRLA}")
            try:
                StandardSession(p1.id, sp_game.game_id, billing, server="TR", catalog_gateway=catalog_gateway, user_age=p1.age)
            except OturumDurumHatasi as hata:
                print(f"  ✔ Taslak oyun oturumu engellendi: {hata}")

            catalog_service.publish_game(sp_game.game_id)
            catalog_service.publish_game(mp_game.game_id)
            print(f"  + Yayına alınan oyunlar: {sp_game.title} ({sp_game.game_id}), {mp_game.title} ({mp_game.game_id})")

            try:
                StandardSession(p1.id, mp_game.game_id, billing, server="TR", catalog_gateway=catalog_gateway, user_age=13)
            except OturumDurumHatasi as hata:
                print(f"  ✔ Yaş sınırı kontrolü çalıştı: {hata}")

            try:
                StandardSession(p3.id, sp_game.game_id, billing, server="TR", catalog_gateway=catalog_gateway, user_age=p3.age)
            except BakiyeHatasi as hata:
                print(f"  ✔ Yetersiz bakiye engellendi: {hata}")

            print(f"\n{KALIN}{CAMGOBEGI}[ADIM 4] Modül 4 Başarım Tanımlama ve Süre Hedefleri Bağlama{SIFIRLA}")
            bolum_dogrulama = catalog_gateway.verify_achievement_context(sp_game.game_id, chapter_no=5)
            print(f"  ✔ Modül 1 → Modül 4 bölüm doğrulama (Bölüm 5): {bolum_dogrulama['reason']}")
            st_ach = ach_service.define_achievement(StoryAchievement, p1.id, sp_game.game_id, 30, target_chapter=5)
            so_ach = ach_service.define_achievement(SocialAchievement, p2.id, mp_game.game_id, 25, required_friends=1)
            prog_p1 = AchievementProgress(ach_repo.generate_unique_id(), p1.id, sp_game.game_id, target=15, points=40)
            prog_p2 = AchievementProgress(ach_repo.generate_unique_id(), p2.id, mp_game.game_id, target=10, points=35)
            progress_list = [prog_p1, prog_p2]

            print(f"\n{KALIN}{CAMGOBEGI}[ADIM 5] Oturum Başlatma, Oynama ve Otomatik Başarım/Tahsilat Akışı{SIFIRLA}")
            o1 = HighQualitySession(
                p1.id,
                sp_game.game_id,
                bitrate=60,
                billing_service=billing,
                server="TR",
                catalog_gateway=catalog_gateway,
                user_age=p1.age,
                achievement_service=ach_service,
                progress_records=progress_list,
            )
            o2 = LowLatencySession(
                p2.id,
                mp_game.game_id,
                billing_service=billing,
                target_latency=30,
                catalog_gateway=catalog_gateway,
                user_age=p2.age,
                achievement_service=ach_service,
                progress_records=progress_list,
            )
            print(f"  + Aktif oturum sayısı: {Server.es_zamanli_oturum_sayisi()} | {sp_game.title} oynanma: {sp_game.play_count}")

            # Oturum sürelerini simüle et ve HighQualitySession'da bitrate değiştir
            tr_sunucu.start_time[p1.id] = datetime.now() - timedelta(minutes=10)
            o1.bitrate = 35
            tr_sunucu.start_time[p1.id] = datetime.now() - timedelta(minutes=8)
            o2.server.start_time[p2.id] = datetime.now() - timedelta(minutes=12)

            o1.finished()
            o2.finished()

            print(f"  ✔ {p1.nick_name} oturumu bitti ({o1.duration_minutes} dk) → Açılan süre başarımları: {o1.unlocked_achievements}")
            print(f"  ✔ {p2.nick_name} oturumu bitti ({o2.duration_minutes} dk) → Açılan süre başarımları: {o2.unlocked_achievements}")

            # Hikâye ve sosyal başarımları da açıp liderlik tablosunu üret
            ach_service.unlock_achievement(st_ach.achievement_id, 5, player_id=p1.id, game_id=sp_game.game_id)
            social_service.add_friend(p2.id, p1.id)
            social_service.sync_social_achievements(p2.id, game_id=mp_game.game_id)

            print(f"\n{KALIN}{CAMGOBEGI}[ADIM 6] Çok Biçimli Oturum Özeti ve Liderlik Tablosu{SIFIRLA}")
            for satir in kaynak_tuketimi_raporla([o1, o2]):
                print(f"  • {satir}")
            print(f"  • Toplam oturum geliri: {BillingService.tutar_formatla(toplam_oturum_maliyeti_hesapla([o1, o2]))}")
            print(f"  • {p1.nick_name} kalan bakiye: {BillingService.tutar_formatla(billing.bakiye_sorgula(p1.id))}")
            print(f"  • {p2.nick_name} kalan bakiye: {BillingService.tutar_formatla(billing.bakiye_sorgula(p2.id))}")

            leaderboard = ach_service.generate_leaderboard(extra_records=progress_list)
            print()
            tablo_yazdir(
                ["Sıra", "Oyuncu ID", "Puan", "Açılan", "Toplam", "Tamamlama %"],
                [
                    [r["rank"], r["player_id"], r["points"], r["unlocked_count"], r["total_count"], f"%{r['completion_pct']}"]
                    for r in leaderboard
                ],
            )
            durum_mesaji("Tüm modüller arası entegrasyon başarıyla tamamlandı!", "basari")
            return {
                "leaderboard": leaderboard,
                "total_revenue": session_repo.toplam_gelir(),
                "sp_play_count": sp_game.play_count,
                "mp_play_count": mp_game.play_count,
            }
        finally:
            game_session_base.veritabani = eski_veritabani
            Server.aktif_sunucular.clear()
            Server.aktif_sunucular.extend(eski_sunucular)
            GameSessionBase.session_id_katalog.clear()
            GameSessionBase.session_id_katalog.extend(eski_katalog)
            Repo.oyunlar.clear()
            Repo.oyunlar.update(eski_oyunlar)


# Tüm modülleri etkileşimli terminal arayüzünden (TUI) yöneten ana uygulama sınıfı
class CloudGamingTUI:
    # Modül 1, 2 ve 4 servislerini ortak bağlam üzerinde kalıcı JSON depolarıyla başlatır
    def __init__(self, baslangic_sunuculari: list[tuple[str, int, int]] | None = None) -> None:
        self.game_repo = Repo(persist=True)
        self.catalog_service = GameCatalogService(self.game_repo)
        self.catalog_gateway = Module1Gateway(self.catalog_service)

        self.auth = Authentication_System()
        self.billing = BillingService()
        self.session_repo = game_session_base.veritabani

        self.ach_repo = AchievementRepository(persist=True)
        self.player_ach_repo = PlayerAchievementRepository(persist=True)
        self.ach_service = AchievementService(self.ach_repo, self.player_ach_repo)
        self.social_service = SocialAchievementService(self.ach_repo, player_repository=self.player_ach_repo)
        self.progress_records: list[AchievementProgress] = self.ach_repo.progress_records

        self.aktif_oyuncu = None
        self.aktif_oyuncu_yasi = 18
        # Sunucu doluluk ve kuyruk simülasyonu için eklenen sanal bot oyuncu ID'leri
        self._simule_botlar: dict[str, list[int]] = {}
        self._sonraki_bot_id = 900001

        if baslangic_sunuculari and not Server.aktif_sunucular:
            for bolge, kapasite, baz_ping in baslangic_sunuculari:
                Server(bolge, kapasite=kapasite, baz_ping=baz_ping)

    # Seçilen sunucunun boş koltuklarını ve isteğe bağlı kuyruk yuvalarını simüle botlarla doldurur
    def _sunucu_doldur(self, sunucu: Server, ek_kuyruk: int = 0) -> tuple[int, int]:
        if ek_kuyruk < 0:
            raise ValueError("Kuyruğa eklenecek bot sayısı negatif olamaz.")
        bos_koltuk = max(0, sunucu.kapasite - len(sunucu.aktif_oyuncular))
        toplam_eklenecek = bos_koltuk + ek_kuyruk
        aktif_eklenen = 0
        kuyruga_eklenen = 0
        bot_listesi = self._simule_botlar.setdefault(sunucu.bolge, [])
        for _ in range(toplam_eklenecek):
            bot_id = self._sonraki_bot_id
            self._sonraki_bot_id += 1
            durum = sunucu.oturum_baslat(bot_id)
            bot_listesi.append(bot_id)
            if durum == "running":
                aktif_eklenen += 1
            else:
                kuyruga_eklenen += 1
        return aktif_eklenen, kuyruga_eklenen

    # Sunucudaki simüle botlardan belirtilen adedini çıkarıp kuyruktaki oyuncuların ilerlemesini tetikler
    def _kuyruk_ilerlet(self, sunucu: Server, adet: int = 1) -> int:
        if adet <= 0:
            raise ValueError("Çıkarılacak simüle oyuncu sayısı en az 1 olmalıdır.")
        bot_listesi = self._simule_botlar.get(sunucu.bolge, [])
        cikarilan = 0
        for _ in range(adet):
            hedef_bot = next((bid for bid in bot_listesi if bid in sunucu.aktif_oyuncular), None)
            if hedef_bot is None:
                break
            sunucu.finish(hedef_bot)
            bot_listesi.remove(hedef_bot)
            cikarilan += 1
        return cikarilan

    # Belirtilen sunucudaki tüm simüle bot oyuncularını temizler
    def _simule_botlari_temizle(self, sunucu: Server) -> int:
        bot_listesi = list(self._simule_botlar.get(sunucu.bolge, []))
        temizlenen = 0
        for bot_id in bot_listesi:
            try:
                sunucu.finish(bot_id)
                temizlenen += 1
            except CloudGamingError:
                pass
        self._simule_botlar[sunucu.bolge] = []
        return temizlenen

    # Üst durum çubuğunu aktif oyuncu, katalog, sunucu ve gelir bilgileriyle çizer
    def ust_bilgi_ciz(self) -> None:
        ekrani_temizle()
        kutu_baslik("BULUT OYUN PLATFORMU YÖNETİM SİSTEMİ (TUI)", CAMGOBEGI)
        if self.aktif_oyuncu is not None:
            bakiye = BillingService.tutar_formatla(self.billing.bakiye_sorgula(self.aktif_oyuncu.id))
            rol_rozeti = f" {MOR}{KALIN}[ADMIN]{SIFIRLA}" if self.aktif_oyuncu.is_admin else ""
            oyuncu_metni = f"{YESIL}{self.aktif_oyuncu.nick_name}{rol_rozeti}{YESIL} (ID: {self.aktif_oyuncu.id} | Yaş: {self.aktif_oyuncu_yasi} | Bakiye: {bakiye}){SIFIRLA}"
        else:
            oyuncu_metni = f"{SARI}Giriş Yapılmadı{SIFIRLA}"
        ozet = self.catalog_service.get_catalog_summary()
        print(f"  {KALIN}Aktif Oyuncu:{SIFIRLA} {oyuncu_metni}")
        print(
            f"  {SOLUK}Katalog: {ozet['total_games']} oyun ({ozet['playable_games']} yayında) | "
            f"Sunucu: {len(Server.aktif_sunucular)} | Aktif Oturum: {Server.es_zamanli_oturum_sayisi()} | "
            f"Toplam Gelir: {BillingService.tutar_formatla(self.session_repo.toplam_gelir())}{SIFIRLA}"
        )
        print(f"{CAMGOBEGI}{'─' * 76}{SIFIRLA}")

    # Ana menü döngüsünü çalıştırır ve alt modül ekranlarına yönlendirir
    def calistir(self) -> None:
        while True:
            self.ust_bilgi_ciz()
            print(f"  {KALIN}[1]{SIFIRLA} Otomatik Entegrasyon Senaryosunu Çalıştır {SOLUK}(Modül 1 → 2 → 4){SIFIRLA}")
            print(f"  {KALIN}[2]{SIFIRLA} Hesap ve Cüzdan İşlemleri {SOLUK}(Modül 2 - Auth & Billing){SIFIRLA}")
            print(f"  {KALIN}[3]{SIFIRLA} Oyun Katalog Yönetimi {SOLUK}(Modül 1 - Catalog & games.json){SIFIRLA}")
            print(f"  {KALIN}[4]{SIFIRLA} Sunucu ve Oturum Yönetimi {SOLUK}(Modül 2 ↔ Modül 1 & 4){SIFIRLA}")
            print(f"  {KALIN}[5]{SIFIRLA} Başarım ve Sosyal Sistem {SOLUK}(Modül 4 ↔ Modül 1 & 2){SIFIRLA}")
            print(f"  {KALIN}[0]{SIFIRLA} Çıkış")
            secim = input(f"\n{CAMGOBEGI}Seçiminiz > {SIFIRLA}").strip()

            if secim == "1":
                ekrani_temizle()
                run_full_integration()
                devam_bekle()
            elif secim == "2":
                self.hesap_ve_cuzdan_menusu()
            elif secim == "3":
                self.katalog_menusu()
            elif secim == "4":
                self.oturum_menusu()
            elif secim == "5":
                self.basarim_menusu()
            elif secim == "0":
                durum_mesaji("Platformdan çıkış yapılıyor. İyi oyunlar!", "bilgi")
                break
            else:
                durum_mesaji("Geçersiz menü seçimi.", "uyari")
                devam_bekle()

    # İşlem için giriş yapmış bir oyuncunun varlığını doğrular
    def _aktif_oyuncu_gerekli(self) -> bool:
        if self.aktif_oyuncu is None:
            durum_mesaji("Bu işlem için önce 'Hesap ve Cüzdan' menüsünden giriş yapmalısınız.", "uyari")
            return False
        return True

    # İşlem için giriş yapmış kullanıcının admin yetkisine sahip olduğunu doğrular
    def _admin_yetki_gerekli(self) -> bool:
        if not self._aktif_oyuncu_gerekli():
            return False
        self.auth.require_admin(self.aktif_oyuncu.id)
        return True

    # Verilen oyuncu ID'sini kayıtlıysa "ID (kullanıcı_adı)" biçiminde döndürür
    def _oyuncu_etiketi(self, player_id: str | int) -> str:
        pid = str(player_id)
        try:
            nick = self.auth.search_id(pid).nick_name
            return f"{pid} ({nick})"
        except CloudGamingError:
            return pid

    # Başarım alt sınıflarının hedef ve kalan ilerleme bilgilerini tabloya uygun özetler
    @staticmethod
    def _basarim_hedef_bilgisi(basarim, kisisel_mi: bool) -> str:
        if isinstance(basarim, StoryAchievement):
            return f"Hedef Bölüm: {basarim.target_chapter}"
        if isinstance(basarim, SkillAchievement):
            return f"Hedef Aksiyon: {basarim.required_count}"
        if isinstance(basarim, SocialAchievement):
            return f"Gerekli Arkadaş: {basarim.required_friends}"
        if isinstance(basarim, SecretAchievement):
            return "Açıldı" if kisisel_mi and basarim.is_unlocked() else "Gizli Kod"
        if isinstance(basarim, EventAchievement):
            return f"Skor: {basarim.required_score} | Efektif: {basarim.effective_points()}p"
        if isinstance(basarim, StreakAchievement):
            mevcut_seri = basarim.best_streak if kisisel_mi else 0
            return f"Hedef: {basarim.target_streak}g | Kalan: {basarim.remaining_streak(mevcut_seri)}g"
        if isinstance(basarim, CollectionAchievement):
            eksik = basarim.missing_count() if kisisel_mi else len(basarim.required_items)
            return f"Eksik: {eksik}/{len(basarim.required_items)} ({', '.join(basarim.required_items)})"
        return "-"

    # Başarım koşulu henüz tamamlanmadığında alt sınıf metotlarıyla kalan hedefi döndürür
    def _basarim_kalan_mesaji(self, basarim, deger, game_id: str) -> str:
        if basarim is None:
            return "Koşul henüz tamamlanmadı."
        if isinstance(basarim, StoryAchievement) and isinstance(deger, int):
            return f"Koşul tamamlanmadı. Hedefe kalan bölüm: {basarim.remaining_chapters(deger)}."
        if isinstance(basarim, SkillAchievement) and isinstance(deger, int):
            return f"Koşul tamamlanmadı. Hedefe kalan aksiyon: {basarim.remaining_actions(deger)}."
        if isinstance(basarim, EventAchievement) and isinstance(deger, int):
            return (
                f"Koşul tamamlanmadı. Hedefe kalan skor: {basarim.remaining_score(deger)} "
                f"(Efektif puan: {basarim.effective_points()})."
            )
        if isinstance(basarim, StreakAchievement) and isinstance(deger, int):
            return f"Kısmi ilerleme kaydedildi. Hedefe kalan gün serisi: {basarim.remaining_streak(deger)}."
        if isinstance(basarim, CollectionAchievement):
            guncel = self.ach_repo.get_by_id(
                basarim.achievement_id, player_id=self.aktif_oyuncu.id, game_id=game_id
            )
            hedef = guncel if isinstance(guncel, CollectionAchievement) else basarim
            return f"Kısmi ilerleme kaydedildi. Eksik kalan öğe sayısı: {hedef.missing_count()}."
        return "Koşul henüz tamamlanmadı (varsa kısmi ilerleme kaydedildi)."

    # İlk 3 podyumunu ve tam liderlik tablosunu ekrana basar
    def _liderlik_tablosu_yazdir(self, siralama: list[dict], ilk_uc: list[dict], baslik: str) -> None:
        print(f"\n{KALIN}{YESIL}★ {baslik}{SIFIRLA}")
        if ilk_uc:
            madalyalar = ["🥇", "🥈", "🥉"]
            print(f"{KALIN}  İlk 3 Oyuncu Podyumu:{SIFIRLA}")
            for i, r in enumerate(ilk_uc):
                madalya = madalyalar[i] if i < len(madalyalar) else f"#{r['rank']}"
                print(
                    f"    {madalya} #{r['rank']} {self._oyuncu_etiketi(r['player_id'])} "
                    f"→ {YESIL}{r['points']} puan{SIFIRLA} ({r['unlocked_count']}/{r['total_count']}, %{r['completion_pct']})"
                )
            print()
        satirlar = []
        for r in siralama:
            try:
                nick = self.auth.search_id(r["player_id"]).nick_name
            except CloudGamingError:
                nick = "-"
            satirlar.append([r["rank"], r["player_id"], nick, r["points"], r["unlocked_count"], r["total_count"], f"%{r['completion_pct']}"])
        tablo_yazdir(
            ["Sıra", "Oyuncu ID", "Kullanıcı Adı", "Toplam Puan", "Açılan", "Toplam", "Tamamlama"],
            satirlar,
        )

    # Oyunları numaralı listede gösterir, arama ve sıra numarasıyla kolay oyun seçimi sağlar
    def _oyun_sec(self, sadece_yayinda: bool = True):
        tum_oyunlar = self.catalog_service.list_playable_games() if sadece_yayinda else self.catalog_service.list_all_games()
        if not tum_oyunlar:
            mesaj = "Şu an yayında oynanabilir oyun bulunmuyor." if sadece_yayinda else "Katalogda kayıtlı oyun bulunmuyor."
            durum_mesaji(mesaj, "uyari")
            return None

        gorunen = list(tum_oyunlar)
        arama_filtresi = ""
        while True:
            if arama_filtresi:
                print(f"\n{SARI}Arama filtresi: '{arama_filtresi}' ({len(gorunen)} sonuç){SIFIRLA}")
            tablo_yazdir(
                ["#", "Oyun ID", "Başlık", "Kategori", "Tür", "Yaş", "Durum", "Oynanma"],
                [
                    [i, g.game_id, g.title, g.get_game_type(), g.genre, g.min_tier, g.status, g.play_count]
                    for i, g in enumerate(gorunen, start=1)
                ],
            )
            print(f"{SOLUK}  İpucu: Sıra numarası (1-{len(gorunen)}) seçin, oyun adı/türü yazıp arayın, 'tumu' ile sıfırlayın, '0' ile iptal edin.{SIFIRLA}")
            giris = input(f"{CAMGOBEGI}Oyun seç veya ara > {SIFIRLA}").strip()

            if giris == "0":
                return None
            if not giris or giris.lower() in ("tumu", "tümü", "*"):
                gorunen = list(tum_oyunlar)
                arama_filtresi = ""
                continue

            # Önce tam 6 haneli oyun ID eşleşmesini kontrol et
            for g in tum_oyunlar:
                if g.game_id == giris:
                    return g

            # Ardından ekrandaki numaralı listeden sıra numarası seçimini kontrol et
            if giris.isdigit():
                indeks = int(giris)
                if 1 <= indeks <= len(gorunen):
                    return gorunen[indeks - 1]
                durum_mesaji(f"1 ile {len(gorunen)} arasında geçerli bir sıra numarası girin.", "uyari")
                continue

            # Metin girildiyse başlık, tür veya kategori içinde büyük/küçük harf duyarsız ara
            anahtar = giris.lower()
            eslesen = [
                g
                for g in tum_oyunlar
                if anahtar in g.title.lower()
                or anahtar in g.genre.lower()
                or anahtar in g.get_game_type().lower()
            ]
            if not eslesen:
                durum_mesaji(f"'{giris}' aramasıyla eşleşen oyun bulunamadı.", "uyari")
                continue
            if len(eslesen) == 1:
                secilen = eslesen[0]
                onay = input(f"Tek sonuç bulundu: [{secilen.game_id}] {secilen.title}. Seçilsin mi? (E/h): ").strip().lower()
                if onay in ("", "e", "evet"):
                    return secilen
            gorunen = eslesen
            arama_filtresi = giris

    # Hesap kayıt/giriş ve cüzdan bakiye yönetim alt menüsünü çalıştırır
    def hesap_ve_cuzdan_menusu(self) -> None:
        while True:
            self.ust_bilgi_ciz()
            print(f"{KALIN}{MAVI}  ▶ HESAP VE CÜZDAN İŞLEMLERİ (MODÜL 2){SIFIRLA}\n")
            print("  [1] Yeni Oyuncu Kaydı")
            print("  [2] Oyuncu Girişi Yap")
            print("  [3] Cüzdana Bakiye Yükle (200 TL+ %10 Bonus)")
            print("  [4] Bakiye ve İşlem Geçmişini Görüntüle")
            print("  [5] Oturumu Kapat (Çıkış Yap)")
            print(f"  [6] Admin Yetkisi Ver / Al {MOR}[ADMIN]{SIFIRLA}")
            print("  [0] Ana Menüye Dön")
            secim = input(f"\n{CAMGOBEGI}Seçiminiz > {SIFIRLA}").strip()
            if secim == "0":
                return
            try:
                if secim == "1":
                    nick = input("Kullanıcı adı: ")
                    sifre = input("Şifre: ")
                    sifre2 = input("Şifre (tekrar): ")
                    yas = tamsayi_iste("Yaşınız", varsayilan=18)
                    kisi = self.auth.register_player(nick, sifre, sifre2, age=yas)
                    self.aktif_oyuncu = kisi
                    self.aktif_oyuncu_yasi = kisi.age
                    durum_mesaji(f"Kayıt başarılı! Hoş geldin {kisi.nick_name} (ID: {kisi.id}, Yaş: {kisi.age})", "basari")
                elif secim == "2":
                    nick = input("Kullanıcı adı: ")
                    sifre = input("Şifre: ")
                    kisi = self.auth.login_player(nick, sifre)
                    self.aktif_oyuncu = kisi
                    self.aktif_oyuncu_yasi = kisi.age
                    durum_mesaji(f"Giriş başarılı: {kisi.nick_name} (ID: {kisi.id}, Yaş: {kisi.age})", "basari")
                elif secim == "3":
                    if self._aktif_oyuncu_gerekli():
                        tutar = ondalik_iste("Yüklenecek tutar (TL)")
                        yeni = self.billing.bakiye_yukle(self.aktif_oyuncu.id, tutar)
                        durum_mesaji(f"Bakiye güncellendi: {BillingService.tutar_formatla(yeni)}", "basari")
                elif secim == "4":
                    if self._aktif_oyuncu_gerekli():
                        bakiye = self.billing.bakiye_sorgula(self.aktif_oyuncu.id)
                        print(f"\nGüncel Bakiye: {YESIL}{BillingService.tutar_formatla(bakiye)}{SIFIRLA}")
                        tur_filtre = input("İşlem türü filtresi (yukleme / harcama / bonus, boş=tümü): ").strip().lower() or None
                        if tur_filtre is not None and tur_filtre not in ("yukleme", "harcama", "bonus"):
                            raise ValueError("Geçersiz işlem türü. Geçerli değerler: yukleme, harcama, bonus.")
                        islemler = self.billing.islem_gecmisi(self.aktif_oyuncu.id, islem_turu=tur_filtre)
                        tablo_yazdir(
                            ["İşlem ID", "Tür", "Tutar", "Açıklama", "Tarih"],
                            [[t.islem_id, t.islem_turu, BillingService.tutar_formatla(t.tutar), t.aciklama, t.tarih] for t in islemler],
                        )
                elif secim == "5":
                    self.aktif_oyuncu = None
                    durum_mesaji("Hesaptan çıkış yapıldı.", "bilgi")
                elif secim == "6":
                    if self._admin_yetki_gerekli():
                        hedef_giris = input("Hedef kullanıcı adı veya ID: ").strip()
                        hedef = self.auth.search_id(hedef_giris) if hedef_giris.isdigit() else self.auth.search_name(hedef_giris)
                        karar = input(f"{hedef.nick_name} (ID: {hedef.id}) için işlem ([1] Admin Yap / [2] Yetkiyi Al): ").strip()
                        if karar not in ("1", "2"):
                            raise ValueError("Geçersiz yetki işlemi.")
                        guncel = self.auth.set_admin(self.aktif_oyuncu.id, hedef.id, yetki=(karar == "1"))
                        rol_str = "ADMIN" if guncel.is_admin else "STANDART OYUNCU"
                        durum_mesaji(f"{guncel.nick_name} yeni rolü: {rol_str}", "basari")
                else:
                    durum_mesaji("Geçersiz seçim.", "uyari")
            except (CloudGamingError, CatalogError, ValueError, TypeError) as hata:
                durum_mesaji(str(hata), "hata")
            devam_bekle()

    # Modül 1 oyun katalog yönetim alt menüsünü çalıştırır
    def katalog_menusu(self) -> None:
        while True:
            self.ust_bilgi_ciz()
            print(f"{KALIN}{MAVI}  ▶ OYUN KATALOG YÖNETİMİ (MODÜL 1){SIFIRLA}\n")
            print("  [1] Tüm Oyunları Listele / Çoklu Filtrele (Tür, Durum, Kategori, Yaş)")
            print(f"  [2] Yeni Oyun Ekle (SinglePlayer / Multiplayer / VR) {MOR}[ADMIN]{SIFIRLA}")
            print(f"  [3] Oyun Bilgisi Güncelle (Ad / Tür / Yaş Sınırı) {MOR}[ADMIN]{SIFIRLA}")
            print(f"  [4] Oyun Durumu Değiştir (Yayına Al / Bakım / Kaldır / Toplu Yayın) {MOR}[ADMIN]{SIFIRLA}")
            print("  [5] Oyun Ara, Yayın Gereksinimleri & VR/Multiplayer Araçları")
            print("  [6] Katalog Özeti ve En Çok Oynananlar")
            print(f"  [7] Oyun Sil {MOR}[ADMIN]{SIFIRLA}")
            print("  [0] Ana Menüye Dön")
            secim = input(f"\n{CAMGOBEGI}Seçiminiz > {SIFIRLA}").strip()
            if secim == "0":
                return
            try:
                if secim == "1":
                    alt = input("[1] Tüm Oyunlar  [2] Çoklu Filtrele: ").strip() or "1"
                    if alt == "2":
                        genre_f = input("Tür filtresi (örn. FPS, RPG, boş=tümü): ").strip() or None
                        status_f = input("Durum filtresi (draft/published/maintenance/removed, boş=tümü): ").strip() or None
                        print("Kategori: [1] Single Player  [2] Multiplayer  [3] Virtual Reality  [Boş=tümü]")
                        kat_sec = input("Kategori seçimi: ").strip()
                        kat_map = {"1": "Single Player", "2": "Multiplayer", "3": "Virtual Reality"}
                        type_f = kat_map.get(kat_sec, kat_sec or None)
                        tier_f = input("Yaş etiketi filtresi (3+/7+/12+/16+/18+, boş=tümü): ").strip() or None
                        yas_raw = input("Kullanıcı yaşına göre erişilebilirlik (boş=kontrol etme): ").strip()
                        user_age_f = int(yas_raw) if yas_raw else None
                        sadece_oyn = input("Yalnızca oynanabilir (yayında) oyunlar mı? (e/h) [h]: ").strip().lower() == "e"
                        oyunlar = self.catalog_service.filter_games(
                            genre=genre_f,
                            status=status_f,
                            game_type=type_f,
                            min_tier=tier_f,
                            user_age=user_age_f,
                            only_playable=sadece_oyn,
                        )
                    else:
                        oyunlar = self.catalog_service.list_all_games()
                    tablo_yazdir(
                        ["Oyun ID", "Başlık", "Kategori", "Tür", "Yaş", "Durum", "Oynanma"],
                        [[g.game_id, g.title, g.get_game_type(), g.genre, g.min_tier, g.status, g.play_count] for g in oyunlar],
                    )
                elif secim == "2":
                    if self._admin_yetki_gerekli():
                        print("\nTür seçin: [1] Single Player  [2] Multiplayer  [3] Virtual Reality")
                        tur = input("Seçim: ").strip()
                        baslik = input("Oyun adı: ")
                        genre = input("Oyun türü (örn. RPG, FPS, Action): ")
                        min_tier = input("Yaş sınırı (3+, 7+, 12+, 16+, 18+): ")
                        if tur == "1":
                            bolum = tamsayi_iste("Bölüm sayısı", varsayilan=10)
                            oyun = self.catalog_service.create_single_player_game(baslik, genre, min_tier, bolum)
                        elif tur == "2":
                            maks = tamsayi_iste("Maksimum oyuncu (2-200)", varsayilan=10)
                            takim = tamsayi_iste("Takım boyutu", varsayilan=5)
                            oyun = self.catalog_service.create_multiplayer_game(baslik, genre, min_tier, maks, takim)
                        elif tur == "3":
                            gozluk = input("Gerekli VR gözlük (örn. Meta Quest 3): ")
                            oyun = self.catalog_service.create_vr_game(baslik, genre, min_tier, gozluk)
                        else:
                            raise ValueError("Geçersiz oyun kategorisi seçimi.")
                        durum_mesaji(f"Oyun games.json'a kaydedildi: {oyun.get_summary()}", "basari")
                elif secim == "3":
                    if self._admin_yetki_gerekli():
                        secilen_oyun = self._oyun_sec(sadece_yayinda=False)
                        if secilen_oyun is not None:
                            print(f"\nGüncellenecek oyun: {secilen_oyun.get_summary()}")
                            yeni_baslik = input(f"Yeni başlık [{secilen_oyun.title}] (boş=değişmesin): ").strip() or None
                            yeni_tur = input(f"Yeni tür [{secilen_oyun.genre}] (boş=değişmesin): ").strip() or None
                            yeni_yas = input(f"Yeni yaş sınırı [{secilen_oyun.min_tier}] (boş=değişmesin): ").strip() or None
                            guncel = self.catalog_service.update_game_info(
                                secilen_oyun.game_id,
                                title=yeni_baslik,
                                genre=yeni_tur,
                                min_tier=yeni_yas,
                            )
                            durum_mesaji(f"Oyun güncellendi: {guncel.get_summary()}", "basari")
                elif secim == "4":
                    if self._admin_yetki_gerekli():
                        print("\n[1] Yayına Al  [2] Bakıma Al  [3] Kaldır  [4] Tüm Taslakları Yayınla")
                        alt = input("İşlem: ").strip()
                        if alt == "4":
                            yayinlananlar = self.catalog_service.bulk_publish_drafts()
                            durum_mesaji(f"{len(yayinlananlar)} taslak oyun yayına alındı.", "basari")
                        elif alt in ("1", "2", "3"):
                            secilen_oyun = self._oyun_sec(sadece_yayinda=False)
                            if secilen_oyun is not None:
                                if alt == "1":
                                    oyun = self.catalog_service.publish_game(secilen_oyun.game_id)
                                elif alt == "2":
                                    oyun = self.catalog_service.put_game_in_maintenance(secilen_oyun.game_id)
                                else:
                                    oyun = self.catalog_service.mark_game_removed(secilen_oyun.game_id)
                                durum_mesaji(f"{oyun.title} yeni durumu: {oyun.status}", "basari")
                        else:
                            raise ValueError("Geçersiz durum işlemi.")
                elif secim == "5":
                    anahtar = input("Başlıkta aranacak kelime (boş=oyun listesinden seç): ").strip()
                    sonuclar = self.catalog_service.search_games(anahtar) if anahtar else []
                    if not anahtar:
                        sec = self._oyun_sec(sadece_yayinda=False)
                        if sec is not None:
                            sonuclar = [sec]
                    for g in sonuclar:
                        req = self.catalog_gateway.get_stream_requirements(g.game_id)
                        print(f"\n  • {KALIN}{g.get_summary()}{SIFIRLA}")
                        print(f"    Yayın Gereksinimleri: {req}")
                        if isinstance(g, VirtualRealityGame):
                            print(f"    VR Önerilen Oturum Türü: {YESIL}{g.get_recommended_session_type()}{SIFIRLA}")
                        elif isinstance(g, MultiplayerGame):
                            print(f"    Takım Tabanlı: {'Evet' if g.is_team_based() else 'Hayır'} | Crossplay: {'Var' if g.supports_crossplay else 'Yok'}")
                    if not sonuclar:
                        durum_mesaji("Eşleşen oyun bulunamadı.", "uyari")
                    else:
                        hedef_g = sonuclar[0]
                        if len(sonuclar) > 1 and input("\nBir oyun için VR/Multiplayer uyumluluk kontrolü yapalım mı? (e/h): ").strip().lower() == "e":
                            hedef_g = self._oyun_sec(sadece_yayinda=False)
                        if isinstance(hedef_g, VirtualRealityGame) and input(f"\n'{hedef_g.title}' için VR gözlük/oda uyumluluğu test edilsin mi? (e/h): ").strip().lower() == "e":
                            gozluk = input(f"Sahip olduğunuz VR gözlük [{hedef_g.required_headset}]: ").strip() or hedef_g.required_headset
                            alan = ondalik_iste("Mevcut oyun alanınız (m²)", varsayilan=hedef_g.play_area_sqm)
                            gozluk_ok = hedef_g.is_headset_compatible(gozluk)
                            alan_ok = hedef_g.is_room_space_enough(alan)
                            durum_mesaji(
                                f"Gözlük Uyumu: {'✔ Uyumlu' if gozluk_ok else '✖ Uyumsuz'} | "
                                f"Oda Alanı ({alan} m² >= {hedef_g.play_area_sqm} m²): {'✔ Yeterli' if alan_ok else '✖ Yetersiz'} | "
                                f"Önerilen Oturum: {hedef_g.get_recommended_session_type()}",
                                "basari" if (gozluk_ok and alan_ok) else "uyari",
                            )
                        elif isinstance(hedef_g, MultiplayerGame) and input(f"\n'{hedef_g.title}' için grup/lobi kapasitesi hesaplansın mı? (e/h): ").strip().lower() == "e":
                            grup = tamsayi_iste("Arkadaş grubu boyutu", varsayilan=hedef_g.team_size)
                            aktif_p = tamsayi_iste("Toplam aktif oyuncu sayısı", varsayilan=hedef_g.max_players)
                            sigar_mi = hedef_g.can_accommodate_party(grup)
                            lobi_sayisi = hedef_g.calculate_lobby_count(aktif_p)
                            durum_mesaji(
                                f"Grup Uyumu ({grup} kişi): {'✔ Tek takıma/lobiye sığar' if sigar_mi else '✖ Kapasiteyi aşıyor'} | "
                                f"{aktif_p} oyuncu için gereken lobi sayısı: {lobi_sayisi}",
                                "basari" if sigar_mi else "uyari",
                            )
                elif secim == "6":
                    ozet = self.catalog_service.get_catalog_summary()
                    print(f"\nToplam Oyun: {ozet['total_games']} | Yayında: {ozet['playable_games']} | Toplam Oynanma: {ozet['total_plays']}")
                    print(f"Durum Dağılımı: {ozet['by_status']}")
                    print(f"Kategori Dağılımı: {ozet['by_type']}")
                    print(f"Tür Dağılımı: {ozet['by_genre']}")
                    en_cok = self.catalog_service.get_most_played_games(limit=5)
                    tablo_yazdir(
                        ["Oyun ID", "Başlık", "Oynanma", "Durum"],
                        [[g.game_id, g.title, g.play_count, g.status] for g in en_cok],
                    )
                elif secim == "7":
                    if self._admin_yetki_gerekli():
                        secilen_oyun = self._oyun_sec(sadece_yayinda=False)
                        if secilen_oyun is not None:
                            silinen = self.catalog_service.delete_game(secilen_oyun.game_id)
                            durum_mesaji(f"Oyun silindi: {silinen.title} ({silinen.game_id})", "basari")
                else:
                    durum_mesaji("Geçersiz seçim.", "uyari")
            except (CatalogError, CloudGamingError, ValueError, TypeError) as hata:
                durum_mesaji(str(hata), "hata")
            devam_bekle()

    # Modül 2 sunucu ve oturum yaşam döngüsü alt menüsünü çalıştırır
    def oturum_menusu(self) -> None:
        while True:
            self.ust_bilgi_ciz()
            print(f"{KALIN}{MAVI}  ▶ SUNUCU VE OTURUM YÖNETİMİ (MODÜL 2 ↔ MODÜL 1 & 4){SIFIRLA}\n")
            print(f"  [1] Sunucular / Yeni Sunucu {MOR}[ADMIN]{SIFIRLA} / Dolu Sunucu & Kuyruk Simülasyonu")
            print("  [2] Yeni Oyun Oturumu Başlat (Aramalı Oyun Seçimi + Cüzdan Kontrollü)")
            print("  [3] Aktif Oturum Yönetimi (Duraklat / Devam / Bitrate / +Süre / Kuyruk / Bitir)")
            print("  [4] Canlı Oturumları Filtrele ve Raporla")
            print("  [5] Geçmiş Oturumlar, Gelir Raporu ve Kayıt Silme")
            print("  [0] Ana Menüye Dön")
            secim = input(f"\n{CAMGOBEGI}Seçiminiz > {SIFIRLA}").strip()
            if secim == "0":
                return
            try:
                if secim == "1":
                    sunucular = Server.sunucu_listele()
                    tablo_yazdir(
                        ["Bölge", "Aktif", "Kapasite", "Normal Kuyruk", "Öncelikli Kuyruk", "Doluluk", "Anlık Ping", "Kalite"],
                        [
                            [
                                s.bolge,
                                len(s.aktif_oyuncular),
                                s.kapasite,
                                len(s.normal_kuyruk),
                                len(s.oncelikli_kuyruk),
                                f"%{round(s.doluluk_orani * 100, 1)}",
                                f"{s.anlik_ping} ms",
                                Server.ping_kalite_sinifi(s.anlik_ping),
                            ]
                            for s in sunucular
                        ],
                    )
                    print(f"\n  [1] Yeni Sunucu Ekle {MOR}[ADMIN]{SIFIRLA}")
                    print("  [2] Sunucuyu Doldur (Kuyrukta Bekleme Simülasyonu)")
                    print("  [3] Kuyruğu İlerlet (Simüle Oyuncu Çıkar / Koltuk Boşalt)")
                    print("  [4] Simüle Botları Temizle")
                    print(f"  [5] Sunucu Sil {MOR}[ADMIN]{SIFIRLA}")
                    print("  [0] Geri")
                    alt = input("İşlem: ").strip()
                    if alt == "1":
                        if self._admin_yetki_gerekli():
                            bolge = input("Bölge kodu (örn. US, DE): ")
                            kap = tamsayi_iste("Kapasite", varsayilan=100)
                            ping = tamsayi_iste("Baz ping (ms)", varsayilan=15)
                            yeni_s = Server(bolge, kapasite=kap, baz_ping=ping)
                            durum_mesaji(f"Sunucu eklendi: {yeni_s.bolge}", "basari")
                    elif alt == "2":
                        bolge = input("Doldurulacak sunucu bölgesi (örn. TR): ").strip()
                        hedef_s = Server.sunucu_sec(bolge)
                        ek_kuyruk = tamsayi_iste("Kuyruğa eklenecek ekstra bekleyen oyuncu sayısı", varsayilan=2)
                        aktif_ek, kuyruk_ek = self._sunucu_doldur(hedef_s, ek_kuyruk=ek_kuyruk)
                        durum_mesaji(
                            f"{hedef_s.bolge} sunucusu %100 dolduruldu (+{aktif_ek} aktif, +{kuyruk_ek} kuyrukta). "
                            f"Artık bu sunucuda oturum açanlar bekleme kuyruğuna ('queued') alınır!",
                            "basari",
                        )
                    elif alt == "3":
                        bolge = input("Kuyruğu ilerletilecek sunucu bölgesi (örn. TR): ").strip()
                        hedef_s = Server.sunucu_sec(bolge)
                        adet = tamsayi_iste("Çıkarılacak aktif simüle oyuncu sayısı", varsayilan=1)
                        cikarilan = self._kuyruk_ilerlet(hedef_s, adet=adet)
                        if cikarilan > 0:
                            durum_mesaji(
                                f"{hedef_s.bolge} sunucusundan {cikarilan} simüle oyuncu çıktı; kuyruk ilerletildi "
                                f"(Kalan kuyruk: {len(hedef_s.normal_kuyruk) + len(hedef_s.oncelikli_kuyruk)}).",
                                "basari",
                            )
                        else:
                            durum_mesaji(f"{hedef_s.bolge} sunucusunda çıkarılacak aktif simüle oyuncu bulunamadı.", "uyari")
                    elif alt == "4":
                        bolge = input("Temizlenecek sunucu bölgesi (hepsi için boş bırakın): ").strip()
                        if bolge:
                            hedef_s = Server.sunucu_sec(bolge)
                            silinen = self._simule_botlari_temizle(hedef_s)
                            durum_mesaji(f"{hedef_s.bolge} sunucusundan {silinen} simüle oyuncu temizlendi.", "basari")
                        else:
                            toplam_silinen = sum(self._simule_botlari_temizle(s) for s in Server.sunucu_listele())
                            durum_mesaji(f"Tüm sunuculardan toplam {toplam_silinen} simüle oyuncu temizlendi.", "basari")
                    elif alt == "5":
                        if self._admin_yetki_gerekli():
                            bolge = input("Silinecek sunucu bölgesi (örn. EU): ").strip()
                            hedef_s = Server.sunucu_sec(bolge)
                            self._simule_botlari_temizle(hedef_s)
                            if (
                                hedef_s.aktif_oyuncular
                                or hedef_s.normal_kuyruk
                                or hedef_s.oncelikli_kuyruk
                                or hedef_s.duraklatilanlar
                            ):
                                raise OturumDurumHatasi("Üzerinde aktif veya kuyrukta gerçek oyuncu bulunan sunucu silinemez.")
                            Server.sunucu_sil(hedef_s)
                            self._simule_botlar.pop(hedef_s.bolge, None)
                            durum_mesaji(f"Sunucu silindi: {hedef_s.bolge}", "basari")
                elif secim == "2":
                    if self._aktif_oyuncu_gerekli():
                        secilen_oyun = self._oyun_sec(sadece_yayinda=True)
                        if secilen_oyun is not None:
                            gid = secilen_oyun.game_id
                            req = self.catalog_gateway.get_stream_requirements(gid)
                            print(f"\nSeçilen oyun: {YESIL}{secilen_oyun.title}{SIFIRLA} (ID: {gid} | Yaş: {secilen_oyun.min_tier})")
                            print(
                                f"  {SOLUK}Yayın Gereksinimleri: {req.get('recommended_resolution')} | "
                                f"Önerilen Bitrate: {req.get('recommended_bitrate_mbps')} Mbps | "
                                f"Max Gecikme: {req.get('max_latency_ms')} ms{SIFIRLA}"
                            )
                            if isinstance(secilen_oyun, VirtualRealityGame):
                                onerilen = secilen_oyun.get_recommended_session_type()
                                print(
                                    f"  {CAMGOBEGI}VR Bilgisi: Önerilen Oturum = {KALIN}{onerilen}{SIFIRLA}{CAMGOBEGI} | "
                                    f"Gözlük: {secilen_oyun.required_headset} | Min Alan: {secilen_oyun.play_area_sqm} m²{SIFIRLA}"
                                )
                            elif isinstance(secilen_oyun, MultiplayerGame):
                                print(
                                    f"  {CAMGOBEGI}Çok Oyunculu: Maks {secilen_oyun.max_players} oyuncu | "
                                    f"Takım: {secilen_oyun.team_size} | Crossplay: {'Var' if secilen_oyun.supports_crossplay else 'Yok'}{SIFIRLA}"
                                )
                            print("Oturum türü: [1] Standard  [2] HighQuality  [3] LowLatency")
                            tur = input("Seçim: ").strip()
                            bolge = input("Sunucu bölgesi (otomatik için boş bırakın): ").strip() or None
                            ortak = {
                                "catalog_gateway": self.catalog_gateway,
                                "user_age": self.aktif_oyuncu_yasi,
                                "achievement_service": self.ach_service,
                                "progress_records": self.progress_records,
                            }
                            if tur == "1":
                                oturum = StandardSession(self.aktif_oyuncu.id, gid, self.billing, server=bolge, **ortak)
                            elif tur == "2":
                                varsayilan_br = min(75, max(15, req.get("recommended_bitrate_mbps", 55)))
                                br = ondalik_iste("Bitrate (15-75 Mbps)", varsayilan=varsayilan_br)
                                oturum = HighQualitySession(self.aktif_oyuncu.id, gid, br, self.billing, server=bolge, **ortak)
                            elif tur == "3":
                                varsayilan_lat = min(100, max(5, req.get("max_latency_ms", 35)))
                                hedef = ondalik_iste("Hedef gecikme (5-100 ms)", varsayilan=varsayilan_lat)
                                oturum = LowLatencySession(self.aktif_oyuncu.id, gid, self.billing, target_latency=hedef, **ortak)
                            else:
                                raise ValueError("Geçersiz oturum türü.")
                            if oturum.status == "queued":
                                durum_mesaji(
                                    f"Sunucu ({oturum.server.bolge}) dolu! Kuyruğa alındınız -> Sıranız: #{oturum.sira}. "
                                    f"'Aktif Oturum Yönetimi -> [6]' ile sırayı simüle ederek ilerletebilirsiniz.",
                                    "uyari",
                                )
                            else:
                                durum_mesaji(f"Oturum başlatıldı! {oturum}", "basari")
                elif secim == "3":
                    if self._aktif_oyuncu_gerekli():
                        oturum = self.session_repo.aktif_oturumlar.get(self.aktif_oyuncu.id)
                        if oturum is None:
                            durum_mesaji("Aktif oturumunuz bulunmuyor.", "uyari")
                        else:
                            guncel_durum = oturum.status
                            veri_gb, cpu_yuzde = oturum.kaynak_tuketimi()
                            print(f"\nMevcut Oturum: {oturum}")
                            ek_detay = f"Çözünürlük: {oturum.resolution}"
                            if isinstance(oturum, HighQualitySession):
                                ek_detay += f" | Bitrate: {oturum.bitrate} Mbps"
                            elif isinstance(oturum, LowLatencySession):
                                ek_detay += f" | Anlık Gecikme: {oturum.anlik_toplam_gecikme} ms (Hedef: {oturum.target_latency} ms)"
                            print(
                                f"  {CAMGOBEGI}{ek_detay} | Veri: {veri_gb} GB | CPU: %{cpu_yuzde} | "
                                f"Biriken Maliyet: {BillingService.tutar_formatla(oturum.maliyet())}{SIFIRLA}"
                            )
                            if guncel_durum == "queued":
                                kuyruk_tipi = "Öncelikli Kuyruk" if oturum.player_id in oturum.server.oncelikli_kuyruk else "Normal Kuyruk"
                                print(f"  {SARI}{KALIN}⏳ BEKLEME DURUMUNDA | {kuyruk_tipi} | Güncel Sıranız: #{oturum.sira}{SIFIRLA}")
                            print("[1] Duraklat  [2] Devam Et  [3] Bitrate Değiştir  [4] Süre Simüle Et (+dk)")
                            print("[5] Oturumu Bitir  [6] Kuyruğu İlerlet (+1 Koltuk Boşalt)  [7] Sunucuyu Doldur (Simülasyon)")
                            islem = input("İşlem: ").strip()
                            if islem == "1":
                                oturum.pause()
                                durum_mesaji(f"Oturum duraklatıldı. Süre: {oturum.duration_minutes} dk", "basari")
                            elif islem == "2":
                                oturum.resume()
                                if oturum.status == "queued":
                                    durum_mesaji(
                                        f"Sunucu dolu olduğu için Öncelikli Kuyruğa alındınız! Sıranız: #{oturum.sira}",
                                        "uyari",
                                    )
                                else:
                                    durum_mesaji(f"Oturum devam ediyor -> durum: {oturum.status}", "basari")
                            elif islem == "3":
                                if not isinstance(oturum, HighQualitySession):
                                    raise OturumDurumHatasi("Bitrate yalnızca HighQualitySession için değiştirilebilir.")
                                yeni_br = ondalik_iste("Yeni bitrate (15-75)")
                                oturum.bitrate = yeni_br
                                durum_mesaji(f"Bitrate güncellendi: {oturum.bitrate} Mbps ({oturum.resolution})", "basari")
                            elif islem == "4":
                                dk = tamsayi_iste("Simüle edilecek dakika", varsayilan=15)
                                baslangic = oturum.server.start_time.get(oturum.player_id)
                                if baslangic is None:
                                    raise OturumDurumHatasi("Süre simülasyonu yalnızca aktif ('running') oturumda yapılır.")
                                oturum.server.start_time[oturum.player_id] = baslangic - timedelta(minutes=dk)
                                durum_mesaji(f"Oturum süresine +{dk} dakika simüle edildi.", "basari")
                            elif islem == "5":
                                oturum.finished()
                                kalan = BillingService.tutar_formatla(self.billing.bakiye_sorgula(oturum.player_id))
                                durum_mesaji(
                                    f"Oturum bitti! Süre: {GameSessionBase.sure_formatla(oturum.duration_minutes)} | "
                                    f"Ücret: {BillingService.tutar_formatla(oturum.maliyet())} | Kalan Bakiye: {kalan}",
                                    "basari",
                                )
                                if oturum.unlocked_achievements:
                                    durum_mesaji(f"Yeni açılan başarımlar (Modül 4): {oturum.unlocked_achievements}", "basari")
                            elif islem == "6":
                                adet = tamsayi_iste("Kaç simüle oyuncu sunucudan çıksın", varsayilan=1)
                                cikarilan = self._kuyruk_ilerlet(oturum.server, adet=adet)
                                if cikarilan == 0:
                                    durum_mesaji("Sunucuda çıkarılacak aktif simüle oyuncu yok.", "uyari")
                                elif oturum.status == "running":
                                    durum_mesaji("Sıranız geldi! Oturumunuz artık AKTİF ('running') durumda!", "basari")
                                elif oturum.status == "queued":
                                    durum_mesaji(f"Önden {cikarilan} oyuncu çıktı! Yeni kuyruk sıranız: #{oturum.sira}", "bilgi")
                                else:
                                    durum_mesaji(f"{cikarilan} simüle oyuncu çıkarıldı. Mevcut durumunuz: {oturum.status}", "bilgi")
                            elif islem == "7":
                                ek = tamsayi_iste("Kuyruğa eklenecek ekstra simüle oyuncu sayısı", varsayilan=1)
                                aktif_ek, kuyruk_ek = self._sunucu_doldur(oturum.server, ek_kuyruk=ek)
                                durum_mesaji(
                                    f"{oturum.server.bolge} sunucusu dolduruldu (+{aktif_ek} aktif, +{kuyruk_ek} kuyrukta). "
                                    f"Şimdi 'Duraklat -> Devam Et' yaparak Öncelikli Kuyruk akışını test edebilirsiniz!",
                                    "basari",
                                )
                elif secim == "4":
                    oturum_turu = input("Oturum türü filtresi (boş=tümü): ").strip() or None
                    durum = input("Durum filtresi running/paused/queued (boş=tümü): ").strip() or None
                    bolge = input("Bölge filtresi (boş=tümü): ").strip() or None
                    liste = self.session_repo.canli_filtrele(oturum_turu=oturum_turu, durum=durum, bolge=bolge)
                    for satir in kaynak_tuketimi_raporla(liste):
                        print(f"  • {satir}")
                    if not liste:
                        durum_mesaji("Filtreye uyan aktif oturum yok.", "uyari")
                elif secim == "5":
                    print(f"\nToplam Platform Geliri: {YESIL}{BillingService.tutar_formatla(self.session_repo.toplam_gelir())}{SIFIRLA}")
                    alt = input("[1] Tüm Geçmiş (Filtreli)  [2] Kendi Geçmişim  [3] Tekil Oturum Bul: ").strip() or "1"
                    satirlar = []
                    if alt == "2":
                        if self._aktif_oyuncu_gerekli():
                            kendi = self.session_repo.oyuncu_gecmisi(self.aktif_oyuncu.id)
                            for sid, d in kendi.items():
                                satirlar.append([self.aktif_oyuncu.id, sid, d["oturum_turu"], d["game_id"], d["sunucu_bolge"], d["sure_dakika"], d["maliyet_tl"]])
                    elif alt == "3":
                        pid = input("Oyuncu ID: ").strip()
                        sid = input("Oturum ID: ").strip()
                        d = self.session_repo.oturum_bul(pid, sid)
                        satirlar.append([pid, sid, d["oturum_turu"], d["game_id"], d["sunucu_bolge"], d["sure_dakika"], d["maliyet_tl"]])
                    else:
                        tur_f = input("Oturum türü filtresi StandardSession/HighQualitySession/LowLatencySession (boş=tümü): ").strip() or None
                        gid_f = input("Oyun ID filtresi (boş=tümü): ").strip() or None
                        bolge_f = input("Sunucu bölgesi filtresi (boş=tümü): ").strip() or None
                        gecmis = self.session_repo.gecmis_filtrele(oturum_turu=tur_f, game_id=gid_f, bolge=bolge_f)
                        for pid, oturumlar in gecmis.items():
                            for sid, d in oturumlar.items():
                                satirlar.append([pid, sid, d["oturum_turu"], d["game_id"], d["sunucu_bolge"], d["sure_dakika"], d["maliyet_tl"]])
                    tablo_yazdir(["Oyuncu", "Oturum", "Tür", "Oyun ID", "Bölge", "Dakika", "Tutar (TL)"], satirlar)
                    if satirlar and input("\nBir geçmiş oturum silmek ister misiniz? (e/h): ").strip().lower() == "e":
                        if self._admin_yetki_gerekli():
                            pid = input("Oyuncu ID: ").strip()
                            sid = input("Oturum ID: ").strip()
                            self.session_repo.delete_session(pid, sid)
                            durum_mesaji("Geçmiş oturum silindi.", "basari")
                else:
                    durum_mesaji("Geçersiz seçim.", "uyari")
            except (CloudGamingError, CatalogError, ValueError, TypeError) as hata:
                durum_mesaji(str(hata), "hata")
            devam_bekle()

    # Modül 4 başarım, sosyal ağ ve liderlik tablosu alt menüsünü çalıştırır
    def basarim_menusu(self) -> None:
        while True:
            self.ust_bilgi_ciz()
            print(f"{KALIN}{MAVI}  ▶ BAŞARIM VE SOSYAL SİSTEM (MODÜL 4 ↔ MODÜL 1 & 2){SIFIRLA}\n")
            print("  [1] Yeni Başarım Tanımla (Modül 1 Oyun Doğrulamalı)")
            print("  [2] Süre Bazlı İlerleme Hedefi Ekle (Oturum Bitince Otomatik Dolar)")
            print("  [3] Başarım Aç, Geri Al, Açanları Gör veya Sil")
            print("  [4] Arkadaş Yönetimi & Sosyal Başarım Senkronizasyonu")
            print("  [5] Başarım Paylaş & Sosyal Akışı Gör (Genel / Kendi Akışım)")
            print("  [6] Liderlik Tablosu, İlk 3 Podyumu ve Oyun İstatistikleri")
            print("  [0] Ana Menüye Dön")
            secim = input(f"\n{CAMGOBEGI}Seçiminiz > {SIFIRLA}").strip()
            if secim == "0":
                return
            try:
                if secim == "1":
                    if self._aktif_oyuncu_gerekli():
                        secilen_oyun = self._oyun_sec(sadece_yayinda=False)
                        if secilen_oyun is not None:
                            gid = secilen_oyun.game_id
                            dogrula = self.catalog_gateway.verify_achievement_context(gid)
                            if not dogrula["valid"]:
                                raise ValueError(dogrula["reason"])
                            print("Tür: [1] Story  [2] Skill  [3] Social  [4] Secret  [5] Event  [6] Streak  [7] Collection")
                            tur = input("Seçim: ").strip()
                            puan = tamsayi_iste("Puan", varsayilan=25)
                            if tur == "1":
                                bolum = tamsayi_iste("Hedef bölüm", varsayilan=1)
                                b_kontrol = self.catalog_gateway.verify_achievement_context(gid, chapter_no=bolum)
                                if not b_kontrol["valid"]:
                                    raise ValueError(b_kontrol["reason"])
                                yeni = self.ach_service.define_achievement(StoryAchievement, self.aktif_oyuncu.id, gid, puan, target_chapter=bolum)
                            elif tur == "2":
                                adet = tamsayi_iste("Gerekli aksiyon sayısı", varsayilan=10)
                                yeni = self.ach_service.define_achievement(SkillAchievement, self.aktif_oyuncu.id, gid, puan, required_count=adet)
                            elif tur == "3":
                                ark = tamsayi_iste("Gerekli arkadaş sayısı", varsayilan=1)
                                yeni = self.ach_service.define_achievement(SocialAchievement, self.aktif_oyuncu.id, gid, puan, required_friends=ark)
                            elif tur == "4":
                                kod = input("Gizli tetikleyici kodu: ")
                                baslik = input("Gerçek başlık: ")
                                yeni = self.ach_service.define_achievement(SecretAchievement, self.aktif_oyuncu.id, gid, puan, secret_code=kod, title=baslik)
                            elif tur == "5":
                                ekod = input("Etkinlik kodu: ")
                                skor = tamsayi_iste("Hedef skor", varsayilan=100)
                                carpan = ondalik_iste("Bonus çarpanı", varsayilan=1.5)
                                yeni = self.ach_service.define_achievement(EventAchievement, self.aktif_oyuncu.id, gid, puan, event_code=ekod, required_score=skor, bonus_multiplier=carpan)
                            elif tur == "6":
                                seri = tamsayi_iste("Hedef gün serisi", varsayilan=3)
                                yeni = self.ach_service.define_achievement(StreakAchievement, self.aktif_oyuncu.id, gid, puan, target_streak=seri)
                            elif tur == "7":
                                ogeler = [x.strip() for x in input("Gerekli öğeler (virgülle): ").split(",") if x.strip()]
                                yeni = self.ach_service.define_achievement(CollectionAchievement, self.aktif_oyuncu.id, gid, puan, required_items=ogeler)
                            else:
                                raise ValueError("Geçersiz başarım türü.")
                            durum_mesaji(f"Başarım tanımlandı: {yeni.get_summary()}", "basari")
                elif secim == "2":
                    if self._aktif_oyuncu_gerekli():
                        secilen_oyun = self._oyun_sec(sadece_yayinda=False)
                        if secilen_oyun is not None:
                            gid = secilen_oyun.game_id
                            hedef_dk = tamsayi_iste("Hedef oyun süresi (dakika)", varsayilan=15)
                            puan = tamsayi_iste("Puan", varsayilan=30)
                            prog = AchievementProgress(self.ach_repo.generate_unique_id(), self.aktif_oyuncu.id, gid, target=hedef_dk, points=puan)
                            self.ach_repo.add_progress(prog)
                            durum_mesaji(f"Süre hedefi eklendi (ID: {prog.achievement_id}, Oyun: {secilen_oyun.title}, Hedef: {hedef_dk} dk)", "basari")
                elif secim == "3":
                    if self._aktif_oyuncu_gerekli():
                        pid_str = str(self.aktif_oyuncu.id)
                        print(f"\n{KALIN}Başarımlarını görmek istediğiniz oyunu seçin:{SIFIRLA}")
                        secilen_oyun = self._oyun_sec(sadece_yayinda=False)
                        if secilen_oyun is not None:
                            # Secilen oyunun basarimlarini (oyun_id, basarim_id) bazinda tekillestir; once oyuncu, sonra system sablonu tercih et
                            benzersiz: dict[tuple[str, str], object] = {}
                            for a in self.ach_repo.get_by_game(secilen_oyun.game_id):
                                anahtar = (a.game_id, a.achievement_id)
                                mevcut = benzersiz.get(anahtar)
                                if a.player_id == pid_str or mevcut is None:
                                    benzersiz[anahtar] = a
                                elif mevcut.player_id != pid_str and a.player_id == "system":
                                    benzersiz[anahtar] = a
                            kayitlar = list(benzersiz.values())

                            satirlar = []
                            for idx, a in enumerate(kayitlar, start=1):
                                kisisel_mi = a.player_id == pid_str
                                if kisisel_mi:
                                    kisisel_durum = a.status
                                    ozet = a.get_summary()
                                else:
                                    acik_mi = self.player_ach_repo.has_unlocked(pid_str, a.game_id, a.achievement_id)
                                    kisisel_durum = "unlocked" if acik_mi else "locked"
                                    if isinstance(a, SecretAchievement) and not acik_mi:
                                        ozet = "[Secret] Gizli Basarim - locked"
                                    elif isinstance(a, CollectionAchievement):
                                        done = len(a.required_items) if acik_mi else 0
                                        ozet = f"[Collection] {a.achievement_id} | {done}/{len(a.required_items)} | {kisisel_durum}"
                                    elif isinstance(a, StreakAchievement):
                                        best = a.target_streak if acik_mi else 0
                                        ozet = f"[Streak] {a.achievement_id} | {a.target_streak} days (Best:{best}) | {kisisel_durum}"
                                    else:
                                        ozet = a.get_summary().rsplit(a.status, 1)[0] + kisisel_durum
                                hedef_bilgi = self._basarim_hedef_bilgisi(a, kisisel_mi)
                                puan_metni = f"{a.points} ({a.effective_points()})" if isinstance(a, EventAchievement) else str(a.points)
                                satirlar.append([idx, a.achievement_id, a.__class__.__name__, ozet, hedef_bilgi, puan_metni, kisisel_durum])

                            print(f"\n{KALIN}{YESIL}★ {secilen_oyun.title} Başarımları ({len(kayitlar)} adet):{SIFIRLA}")
                            tablo_yazdir(
                                ["#", "Başarım ID", "Tür", "Özet", "Hedef / Kalan", "Puan", "Durumunuz"],
                                satirlar,
                            )
                            oyuncu_hedefleri = [
                                p for p in self.progress_records
                                if p.player_id == pid_str and p.game_id == secilen_oyun.game_id
                            ]
                            if oyuncu_hedefleri:
                                print(f"\n{KALIN}Bu Oyundaki Süre Bazlı İlerleme Hedefleriniz:{SIFIRLA}")
                                tablo_yazdir(
                                    ["Hedef ID", "İlerleme", "Tamamlama", "Puan", "Durum"],
                                    [
                                        [p.achievement_id, f"{p.current}/{p.target} dk", f"%{p.completion_rate}", p.points, "unlocked" if p.unlocked else "in_progress"]
                                        for p in oyuncu_hedefleri
                                    ],
                                )
                            if kayitlar:
                                islem = input(f"\n[1] Aç  [2] Geri Al  [3] Açanları Gör  [4] Sil {MOR}[ADMIN]{SIFIRLA}  [0] İptal: ").strip()
                                if islem in ("1", "2", "3", "4"):
                                    secim_id = input("Sıra no veya Başarım ID: ").strip()
                                    secilen_basarim = None
                                    if secim_id.isdigit() and 1 <= int(secim_id) <= len(kayitlar):
                                        secilen_basarim = kayitlar[int(secim_id) - 1]
                                        aid = secilen_basarim.achievement_id
                                    else:
                                        aid = secim_id
                                        for aday in kayitlar:
                                            if aday.achievement_id == aid:
                                                secilen_basarim = aday
                                                break
                                    hedef_gid = secilen_basarim.game_id if secilen_basarim is not None else secilen_oyun.game_id
                                    if islem == "1":
                                        deger_raw = input("İlerleme değeri (sayı, gizli kod veya virgüllü öğeler): ").strip()
                                        if isinstance(secilen_basarim, SecretAchievement):
                                            deger = deger_raw
                                        elif isinstance(secilen_basarim, CollectionAchievement):
                                            if deger_raw.isdigit():
                                                deger = int(deger_raw)
                                            else:
                                                deger = [x.strip() for x in deger_raw.split(",") if x.strip()]
                                        elif "," in deger_raw:
                                            deger = [x.strip() for x in deger_raw.split(",") if x.strip()]
                                        elif deger_raw.isdigit():
                                            deger = int(deger_raw)
                                        else:
                                            deger = deger_raw
                                        acildi = self.ach_service.unlock_achievement(aid, deger, player_id=self.aktif_oyuncu.id, game_id=hedef_gid)
                                        durum_mesaji(
                                            "Başarım açıldı ve player_achievements.json'a kaydedildi!"
                                            if acildi
                                            else self._basarim_kalan_mesaji(secilen_basarim, deger, hedef_gid),
                                            "basari" if acildi else "uyari",
                                        )
                                    elif islem == "2":
                                        geri = self.ach_service.revoke_achievement(aid, player_id=self.aktif_oyuncu.id, game_id=hedef_gid)
                                        durum_mesaji("Başarım geri alındı." if geri else "Başarım bulunamadı.", "basari" if geri else "uyari")
                                    elif islem == "3":
                                        acanlar = self.player_ach_repo.get_unlockers(aid, game_id=hedef_gid)
                                        tablo_yazdir(
                                            ["#", "Oyuncu"],
                                            [[i, self._oyuncu_etiketi(p)] for i, p in enumerate(acanlar, start=1)],
                                        )
                                    elif islem == "4":
                                        if self._admin_yetki_gerekli():
                                            silindi = False
                                            while self.ach_repo.remove(aid, game_id=hedef_gid):
                                                silindi = True
                                            durum_mesaji(
                                                f"Başarım ({aid}) depodan silindi." if silindi else "Başarım bulunamadı.",
                                                "basari" if silindi else "uyari",
                                            )
                elif secim == "4":
                    if self._aktif_oyuncu_gerekli():
                        arkadas_idleri = self.social_service.get_friends(self.aktif_oyuncu.id)
                        arkadas_gorunumu = [self._oyuncu_etiketi(fid) for fid in arkadas_idleri]
                        print(f"\nMevcut Arkadaşlar: {arkadas_gorunumu if arkadas_gorunumu else 'Henüz arkadaş yok'}")
                        diger_oyuncular = [
                            f"{p.id} ({p.nick_name})"
                            for p in self.auth.list_players()
                            if str(p.id) != str(self.aktif_oyuncu.id)
                        ]
                        if diger_oyuncular:
                            print(f"{SOLUK}Kayıtlı Diğer Oyuncular: {', '.join(diger_oyuncular)}{SIFIRLA}")
                        alt = input("[1] Arkadaş Ekle  [2] Arkadaş Çıkar  [3] Sosyal Başarımları Senkronize Et: ").strip()
                        if alt == "1":
                            hedef_giris = input("Arkadaş Oyuncu ID veya Kullanıcı Adı: ").strip()
                            hedef_kisi = self.auth.search_id(hedef_giris) if hedef_giris.isdigit() else self.auth.search_name(hedef_giris)
                            eklendi = self.social_service.add_friend(self.aktif_oyuncu.id, hedef_kisi.id)
                            durum_mesaji(
                                f"{hedef_kisi.nick_name} ({hedef_kisi.id}) arkadaş olarak eklendi." if eklendi else "Zaten arkadaşsınız.",
                                "basari" if eklendi else "uyari",
                            )
                        elif alt == "2":
                            hedef_giris = input("Çıkarılacak Oyuncu ID veya Kullanıcı Adı: ").strip()
                            if hedef_giris.isdigit():
                                fid = hedef_giris
                            else:
                                fid = str(self.auth.search_name(hedef_giris).id)
                            cikarildi = self.social_service.remove_friend(self.aktif_oyuncu.id, fid)
                            durum_mesaji("Arkadaş çıkarıldı." if cikarildi else "Arkadaş bulunamadı.", "basari" if cikarildi else "uyari")
                        elif alt == "3":
                            kapsam = input("[1] Seçili Oyun İçin Senkronize Et  [2] Tüm Oyunlar İçin Senkronize Et: ").strip() or "1"
                            hedef_oyun_id = None
                            if kapsam == "1":
                                sec_oyun = self._oyun_sec(sadece_yayinda=False)
                                if sec_oyun is None:
                                    continue
                                hedef_oyun_id = sec_oyun.game_id
                            acilanlar = self.social_service.sync_social_achievements(self.aktif_oyuncu.id, game_id=hedef_oyun_id)
                            durum_mesaji(f"Senkronizasyon sonucu açılan sosyal başarımlar: {acilanlar}", "basari")
                elif secim == "5":
                    if self._aktif_oyuncu_gerekli():
                        kazanilan = self.player_ach_repo.get_player_achievements(self.aktif_oyuncu.id)
                        if kazanilan:
                            print(f"\n{KALIN}Açtığınız Başarımlar (Paylaşılabilir):{SIFIRLA}")
                            for gid, aid_list in kazanilan.items():
                                print(f"  • Oyun {gid}: {', '.join(aid_list)}")
                        if input("\nYeni paylaşım yapmak ister misiniz? (e/h): ").strip().lower() == "e":
                            aid = input("Paylaşılacak Başarım ID: ").strip()
                            not_metni = input("Paylaşım notu: ")
                            olay = self.social_service.share_achievement(
                                aid,
                                note=not_metni,
                                player_id=self.aktif_oyuncu.id,
                                only_unlocked=True,
                            )
                            durum_mesaji("Sosyal akışta paylaşıldı." if olay else "Açılmış başarım bulunamadı.", "basari" if olay else "uyari")
                    akis_secim = input("\n[1] Tüm Sosyal Akış  [2] Yalnızca Kendi Akışım: ").strip() or "1"
                    if akis_secim == "2":
                        if not self._aktif_oyuncu_gerekli():
                            akis = []
                        else:
                            akis = self.social_service.get_player_feed(self.aktif_oyuncu.id)
                    else:
                        akis = self.social_service.get_feed()
                    akis_satirlari = [
                        [
                            self._oyuncu_etiketi(e["player_id"]),
                            e["game_id"],
                            e["achievement_id"],
                            e["action"],
                            e.get("note", e.get("points", "")),
                            e.get("shared_at", "-"),
                        ]
                        for e in akis
                    ]
                    tablo_yazdir(
                        ["Oyuncu", "Oyun", "Başarım", "Eylem", "Detay", "Tarih"],
                        akis_satirlari,
                    )
                elif secim == "6":
                    kayitli_oyuncu_idleri = [p.id for p in self.auth.list_players()]
                    gorunum = input("[1] Genel Liderlik + İlk 3 Podyumu  [2] Oyun Bazlı Liderlik & İstatistikler: ").strip() or "1"
                    if gorunum == "2":
                        sec_oyun = self._oyun_sec(sadece_yayinda=False)
                        if sec_oyun is not None:
                            gid = sec_oyun.game_id
                            istatistik = self.ach_service.get_game_stats(gid, extra_records=self.progress_records)
                            print(
                                f"\n{CAMGOBEGI}Oyun İstatistikleri ({sec_oyun.title}): "
                                f"Toplam Kayıt: {istatistik['total_records']} | "
                                f"Açılan Kayıt: {istatistik['unlocked_records']} | "
                                f"Dağıtılan Toplam Puan: {istatistik['total_points']}{SIFIRLA}"
                            )
                            ilk_uc = self.ach_service.get_top_players(
                                limit=3,
                                game_id=gid,
                                extra_records=self.progress_records,
                                include_players=kayitli_oyuncu_idleri,
                            )
                            siralama = self.ach_service.generate_leaderboard(
                                game_id=gid,
                                extra_records=self.progress_records,
                                include_players=kayitli_oyuncu_idleri,
                            )
                            self._liderlik_tablosu_yazdir(siralama, ilk_uc, f"{sec_oyun.title} Liderlik Tablosu")
                    else:
                        ilk_uc = self.ach_service.get_top_players(
                            limit=3,
                            extra_records=self.progress_records,
                            include_players=kayitli_oyuncu_idleri,
                        )
                        siralama = self.ach_service.generate_leaderboard(
                            extra_records=self.progress_records,
                            include_players=kayitli_oyuncu_idleri,
                        )
                        self._liderlik_tablosu_yazdir(siralama, ilk_uc, "Platform Geneli Liderlik Tablosu")
                else:
                    durum_mesaji("Geçersiz seçim.", "uyari")
            except (CloudGamingError, CatalogError, ValueError, TypeError) as hata:
                durum_mesaji(str(hata), "hata")
            devam_bekle()


# Komut satırı argümanına göre otomatik entegrasyon demosunu veya etkileşimli TUI'yi başlatır
def main() -> None:
    if "--demo" in sys.argv or "--integration" in sys.argv:
        run_full_integration()
        return
    tui = CloudGamingTUI(baslangic_sunuculari=[("TR", 50, 12), ("EU", 50, 22)])
    tui.calistir()


if __name__ == "__main__":
    main()
