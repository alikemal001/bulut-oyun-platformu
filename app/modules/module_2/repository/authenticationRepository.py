import random
import json
import os
import hashlib
from .person import Person

# Hem paket içinden (relative) hem de doğrudan module_2 dizininden çalışabilecek hata import'u
try:
    from ..error import CloudGamingError, GecersizParametreHatasi, KayitBulunamadiHatasi, YetkiHatasi
except ImportError:
    from error import CloudGamingError, GecersizParametreHatasi, KayitBulunamadiHatasi, YetkiHatasi

# veriTabani.json dosyasının çalışma dizininden bağımsız olarak bu dosyanın yanındaki tam yolu
DB_PATH = os.path.join(os.path.dirname(__file__), "veriTabani.json")


# Kullanıcı kayıt, giriş ve veritabanı yönetim işlemlerini yürüten sınıf
class Authentication_System:
    # Veritabanı dosyasını okuyarak kayıtlı kullanıcıları belleğe yükler
    def __init__(self, db_path: str = DB_PATH):
        self.__persons: dict[int, Person] = {}
        self._db_path = db_path

        if os.path.exists(self._db_path):
            with open(self._db_path, "r", encoding="utf-8") as f:
                dosya = json.load(f)
                for k_id, degerler in dosya.items():
                    # Şablon amaçlı bırakılan sayısal olmayan anahtarları (örn. "id") atla
                    if not str(k_id).isdigit():
                        continue
                    int_id = int(k_id)
                    admin_bayrak = bool(degerler[3]) if len(degerler) > 3 else False
                    yas_degeri = int(degerler[4]) if len(degerler) > 4 else 18
                    self.__persons[int_id] = Person(
                        int_id,
                        degerler[0],
                        degerler[1],
                        degerler[2],
                        is_admin=admin_bayrak,
                        age=yas_degeri,
                    )

    # 6 haneli, mevcut kullanıcılarla çakışmayan benzersiz bir oyuncu ID'si üretir
    def create_player_id(self) -> int:
        #ID Kontrolü
        while True:
            yeni_id = random.randint(100000, 999999)
            if yeni_id not in self.__persons:
                return yeni_id

    # Kayıtlı tüm oyuncuları liste olarak döndürür
    def list_players(self) -> list[Person]:
        return list(self.__persons.values())

    # Yeni kullanıcıyı doğrular, şifresini tuzlayıp hashler ve veritabanına kaydeder
    def register_player(
        self,
        nick_name: str,
        password: str,
        password_again: str,
        is_admin: bool = False,
        age: int = 18,
    ) -> Person:
        # Kullanıcı adı, şifre ve yaş değerlerinin geçerliliğini kontrol et
        if not isinstance(nick_name, str) or not nick_name.strip():
            raise GecersizParametreHatasi("Kullanıcı adı boş olamaz")
        if not isinstance(password, str) or not password.strip():
            raise GecersizParametreHatasi("Şifre boş olamaz")
        if isinstance(age, bool) or not isinstance(age, int) or age < 0:
            raise GecersizParametreHatasi("Yaş negatif olmayan bir tam sayı olmalıdır.", detay=age)

        nick_name = nick_name.strip()

        # Aynı kullanıcı adıyla kayıtlı biri olup olmadığını kontrol et
        try:
            self.search_name(nick_name)
        except KayitBulunamadiHatasi:
            pass
        else:
            raise GecersizParametreHatasi("Aynı İsimli Kullanıcı Mevcut", detay=nick_name)

        #Şifre eşleşme kontrolü
        if password != password_again:
            raise GecersizParametreHatasi("Farklı Şifre")

        #Benzersiz ID ve şifre hashleme
        yeni_id = self.create_player_id()
        salt = os.urandom(16).hex()
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            100000,
        ).hex()

        #Person nesnesi olarak ekle ve dosyaya kaydet
        self.__persons[yeni_id] = Person(
            yeni_id, nick_name, salt, password_hash, is_admin=bool(is_admin), age=age
        )
        self.save()
        return self.__persons[yeni_id]

    # Bellekteki tüm kullanıcıları JSON formatında veritabanı dosyasına yazar
    def save(self):
        veri = {}
        for k_id, p in self.__persons.items():
            veri[str(k_id)] = [p.nick_name, p.salt, p.password_hash, p.is_admin, p.age]

        with open(self._db_path, "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=4, ensure_ascii=False)

    # Belirtilen kullanıcının admin yetkisine sahip olup olmadığını döndürür
    def is_admin(self, player_id) -> bool:
        return self.search_id(player_id).is_admin

    # İşlemi yapan kullanıcının admin olduğunu doğrular; değilse YetkiHatasi fırlatır
    def require_admin(self, player_id) -> Person:
        kisi = self.search_id(player_id)
        if not kisi.is_admin:
            raise YetkiHatasi("Bu işlem için admin yetkisi gereklidir.", detay=kisi.nick_name)
        return kisi

    # Mevcut bir adminin başka bir kullanıcıya admin yetkisi vermesini veya almasını sağlar
    def set_admin(self, actor_id, target_id, yetki: bool = True) -> Person:
        self.require_admin(actor_id)
        if not isinstance(yetki, bool):
            raise GecersizParametreHatasi("Admin yetkisi True veya False olmalıdır.", detay=yetki)
        hedef = self.search_id(target_id)
        hedef.is_admin = yetki
        self.save()
        return hedef

    # Verilen kullanıcı adına sahip Person nesnesini bulur, yoksa hata fırlatır
    def search_name(self, nick: str) -> Person:
        for p in self.__persons.values():
            if nick == p.nick_name:
                return p
        raise KayitBulunamadiHatasi("Kullanıcı Bulunamadı", detay=nick)

    # Verilen ID'ye sahip Person nesnesini bulur, yoksa hata fırlatır
    def search_id(self, id) -> Person:
        # Hem int hem sayısal string ID girişlerini destekle
        try:
            aranan_id = int(id)
        except (TypeError, ValueError):
            raise GecersizParametreHatasi("Geçersiz ID formatı", detay=id)

        if aranan_id in self.__persons:
            return self.__persons[aranan_id]
        raise KayitBulunamadiHatasi("ID mevcut Değil", detay=id)

    # Kullanıcı adı ve şifreyi hash karşılaştırmasıyla doğrular, başarılıysa Person döndürür
    def login_player(self, nick: str, password: str) -> Person:
        try:
            p = self.search_name(nick)
        except KayitBulunamadiHatasi:
            raise CloudGamingError("Başarısız Giriş")

        # Kullanıcının tuz değeri ile girilen şifreyi tekrar hashleyip karşılaştır
        try:
            salt_bytes = bytes.fromhex(p.salt)
        except ValueError:
            raise CloudGamingError("Başarısız Giriş")

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt_bytes,
            100000,
        ).hex()

        if password_hash != p.password_hash:
            raise CloudGamingError("Başarısız Giriş")
        return p
