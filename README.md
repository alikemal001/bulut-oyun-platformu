# Bulut Oyun Platformu Yönetim Sistemi (Cloud Gaming Platform Management System)

Oyunların bulut sunucularında çalıştırıldığı bir platformun oyun kataloğunu, oyun oturumlarını, cüzdan/ödeme işlemlerini, başarımlarını ve sosyal etkileşimlerini simüle eden nesne yönelimli Python uygulaması.

## Ekip Bilgileri — **3K Lines Later**

| Öğrenci No | Ad Soyad | Sorumlu Olduğu Modül | Klasör |
| :--- | :--- | :--- | :--- |
| `256010005` | **Alişan Alişan** | Modül 1 — Oyun Katalog Modülü (`catalog`) | `app/modules/module_1` |
| `256010044` | **Emre Mereli** | Modül 2 — Oturum Yönetim Modülü (`session`) | `app/modules/module_2` |
| `256010037` | **Yağız Furkan Karabayır** | Modül 4 — Başarım & Sosyal Modülü (`achievement`) | `app/modules/module_4` |

---

## Projedeki Özellikler ve Çalışma Mantığı

### 1. Oyun Katalog Modülü (Modül 1)
- **Soyut Temel Sınıf ve Alt Sınıflar**: `GameBase` soyut sınıfından türeyen `SinglePlayerGame` (bölüm sayısı, çevrimdışı kayıt), `MultiplayerGame` (maksimum oyuncu, takım boyutu, crossplay) ve `VirtualRealityGame` (gerekli VR gözlük, oyun alanı, yenileme hızı) sınıfları bulunur.
- **Yayın Yaşam Döngüsü**: Oyunlar `draft → published ↔ maintenance → removed` geçiş kurallarıyla yönetilir. Kaldırılmış (`removed`) bir oyun tekrar yayına alınamaz; yalnızca yayındaki (`published`) oyunlar oynanabilir.
- **Yaş Sınırı ve Sistem Gereksinimleri**: Her oyun `3+`, `7+`, `12+`, `16+`, `18+` yaş etiketiyle korunur ve türüne göre polimorfik sistem gereksinimleri (`get_system_requirements`) döndürür.
- **Arama, Filtreleme ve Kalıcılık**: Başlık araması, çoklu filtreleme (tür, durum, kategori, yaş), en çok oynananlar raporu ve `app/modules/module_1/repository/games.json` dosyasında kalıcı JSON depolama desteklenir.
- **Entegrasyon Köprüsü (`Module1Gateway`)**: Modül 2 için oturum uygunluğunu (`can_start_session`) ve oynanma sayacı artışını (`notify_session_started`), Modül 4 için oyun/bölüm geçerliliğini (`verify_achievement_context`) doğrular.

### 2. Oturum, Sunucu, Kimlik Doğrulama ve Ödeme Modülü (Modül 2)
- **Kullanıcı Kimlik Doğrulama ve Admin Yetkisi (`Authentication_System`)**: Oyuncular benzersiz 6 haneli ID ve PBKDF2-SHA256 tuzlu şifre hash'i ile `veriTabani.json` dosyasına kaydedilir. `Person.is_admin` alanı sayesinde oyun/sunucu ekleme, durum değiştirme, silme ve yetki devri yalnızca **admin** kullanıcılar tarafından yapılabilir (`YetkiHatasi`).
- **Cüzdan ve Ödeme Servisi (`BillingService`)**: Bakiyeler ve işlem dekontları (`Transaction`) `app/modules/module_2/repository/cuzdan.json` dosyasında tutulur. 200 TL ve üzeri yüklemelerde otomatik **%10 bonus** eklenir. Oturum açılmadan önce minimum bakiye kontrolü (`on_bakiye_kontrolu`) yapılır; bakiye yetersizse `BakiyeHatasi` ile oturum engellenir. Oturum bittiğinde ücret otomatik tahsil edilir.
- **Sunucu ve Kuyruk Yönetimi (`Server`)**: Bölge bazlı sunucular (`TR`, `EU`, vb.) kapasite, doluluk oranı ve yüke bağlı dinamik `anlik_ping` hesaplar. Sunucu dolduğunda yeni oyuncular normal kuyruğa, duraklatıp geri dönen oyuncular öncelikli kuyruğa alınır ve boş koltuk açıldıkça sırayla oyuna dahil edilir (`koltuk_doldur`).
- **Oturum Türleri ve Çok Biçimlilik (`GameSessionBase`)**:
  - `StandardSession`: Sabit 1080p HD (dakika başı 10 TL).
  - `HighQualitySession`: 15–75 Mbps dinamik bitrate (1080p / 2K / 4K) değişimi destekler; her çözünürlükte geçirilen süreye göre ağırlıklı maliyet ve ortalama CPU hesaplar.
  - `LowLatencySession`: `%80` doluluk altında ve hedef gecikmeyi (ms) karşılayan en düşük pingli sunucuyu seçer; gecikme kademesine göre ücretlendirir.
- **Oturum Geçmişi (`SessionRepository`)**: Aktif oturumları canlı filtreler, tamamlanan oturumları `sessionVeriTabani.json` dosyasına kaydeder, kayıt silme ve toplam gelir raporu sunar.

### 3. Başarım ve Sosyal Modülü (Modül 4)
- **7 Farklı Başarım Alt Sınıfı (`AchievementBase`)**: `StoryAchievement` (bölüm), `SkillAchievement` (aksiyon adedi), `SocialAchievement` (arkadaş sayısı), `SecretAchievement` (açılana kadar başlığı gizli), `EventAchievement` (bonus çarpanlı etkinlik skoru), `StreakAchievement` (gün serisi) ve `CollectionAchievement` (öğe toplama).
- **Süre Bazlı İlerleme (`AchievementProgress`)**: Tamamlanan oturumların dakika bilgisiyle ilerler ve hedef süreye ulaşıldığında başarımı otomatik açar.
- **İki JSON ile Kalıcı Depolama**:
  - `game_achievements.json`: Oyunlara tanımlanan 6 haneli başarım ID'lerini ve ortak başarım şablonlarını saklar; böylece geçmişte oluşturulan başarımları sonradan giriş yapan tüm oyuncular kendi adına açabilir.
  - `player_achievements.json`: Her oyuncunun hangi oyunda hangi başarımları kazandığını puan ve tarih detaylarıyla (`oyuncu_id -> {oyun_id: {basarim_id: detay}}`) saklar.
- **Sosyal Sistem ve Liderlik Tablosu (`SocialAchievementService`, `AchievementLeaderboard`)**: Karşılıklı arkadaş ekleme/çıkarma, arkadaş sayısına göre sosyal başarım senkronizasyonu, başarım paylaşım akışı ve tüm oyuncular için puan/tamamlama sıralaması üretir.

### 4. Modüller Arası Entegrasyon ve TUI (`app/main.py`)
1. **Oyun Kataloğu → Oturum**: Oturum başlatılırken Modül 2, `Module1Gateway` üzerinden oyunun yayında (`published`) ve oyuncunun yaşına uygun olduğunu kontrol eder; başarılı açılışta oyunun `play_count` sayacı Modül 1'de otomatik artar.
2. **Oturum → Cüzdan & Depo**: Oturum bitirildiğinde (`finished()`) toplam süreye göre maliyet hesaplanıp cüzdandan otomatik düşülür ve oturum geçmişe kaydedilir.
3. **Oturum → Başarım**: Tamamlanan oturumun süresi Modül 4 `AchievementService.update_progress_from_session` metoduna iletilir ve hedefi dolduran süre başarımları otomatik açılır.
4. **Etkileşimli TUI**: Numaralı ve anlık aramalı oyun seçici, admin yetki koruması, canlı üst durum çubuğu ve tüm modüller için renkli/tablolu menüler sunar.

---

## Proje Klasör Yapısı

```text
app/
├── __init__.py
├── main.py                              # Etkileşimli TUI ve modüller arası entegrasyon
├── modules/
│   ├── __init__.py                      # Tüm modüllerin ortak dışa aktarım noktası
│   ├── module_1/                        # Oyun Katalog Modülü
│   │   ├── repository/ (repo.py, games.json)
│   │   ├── base.py, implementations.py, service.py, integration.py, exceptions.py, demo.py
│   ├── module_2/                        # Oturum, Sunucu, Auth & Ödeme Modülü
│   │   ├── error/ (exception.py)
│   │   ├── repository/ (authenticationRepository.py, sessionRepository.py, person.py, *.json)
│   │   ├── Servis/ (implementations.py, billing_service.py, transaction.py)
│   │   ├── session/ (game_session_base.py, sub_sessions.py)
│   │   └── demo.py
│   └── module_4/                        # Başarım & Sosyal Modülü
│       ├── models/ (base.py, achievement.py, progress.py)
│       ├── repository/ (game_repository.py, player_repository.py, *.json)
│       ├── service/ (achievement_service.py, social_service.py)
│       └── demo.py
└── test/                                # Tüm birim testleri
    ├── test_module_1.py
    ├── test_module_2.py
    └── test_achievements.py
```

---

## Gereksinimler ve Bağımlılıklar

- **Python 3.10+** (önerilen: Python 3.11 / 3.13)
- **Harici bağımlılık yoktur.** Proje yalnızca Python standart kütüphanesini (`abc`, `dataclasses`, `datetime`, `hashlib`, `json`, `os`, `pathlib`, `random`, `sys`, `tempfile`, `unittest`) kullanır.

---

## Projeyi Çalıştırma

Tüm komutlar proje kök dizininden (`bulut-oyun-platformu`) çalıştırılmalıdır.

### Ana Uygulama (TUI) ve Entegrasyon Demosu

```bash
# Etkileşimli terminal arayüzünü (TUI) başlatır
python app/main.py

# Modül 1 -> Modül 2 -> Modül 4 otomatik entegrasyon senaryosunu çalıştırır
python app/main.py --demo
```

### Modül Demoları

```bash
# Modül 1 (Oyun Kataloğu) demosu
python app/modules/module_1/demo.py

# Modül 2 (Oturum & Ödeme) demosu
python app/modules/module_2/demo.py

# Modül 4 (Başarım & Sosyal) demosu
python app/modules/module_4/demo.py
```

---

## Testleri Çalıştırma

### Tüm Testleri Tek Seferde Çalıştırma

```bash
python -m unittest discover -s app/test -v
```

### Her Modülün Testini Ayrı Ayrı Çalıştırma

```bash
# Modül 1 (Oyun Katalog) testleri
python -m unittest app/test/test_module_1.py -v

# Modül 2 (Oturum, Sunucu, Yetki & Ödeme) testleri
python -m unittest app/test/test_module_2.py -v

# Modül 4 (Başarım & Sosyal) testleri
python -m unittest app/test/test_achievements.py -v
```

*(İsteğe bağlı olarak test dosyaları doğrudan `python app/test/test_module_1.py`, `python app/test/test_module_2.py` veya `python app/test/test_achievements.py` şeklinde de çalıştırılabilir.)*
