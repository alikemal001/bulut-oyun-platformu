import random
import json
import os
import hashlib
from .person import Person

# veriTabani.json dosyasının çalışma dizininden bağımsız olarak bu dosyanın yanındaki tam yolu
DB_PATH = os.path.join(os.path.dirname(__file__), "veriTabani.json")


# Kullanıcı kayıt, giriş ve veritabanı yönetim işlemlerini yürüten sınıf
class Authentication_System:
    error_codes = { 0: "Aynı İsimli Kullanıcı Mevcut",
                    1: "Farklı Şifre",
                    2: "Kullanıcı Bulunamadı",
                    3: "ID mevcut Değil",
                    4: "Başarısız Giriş"}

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
                    self.__persons[int_id] = Person(
                        int_id, degerler[0], degerler[1], degerler[2]
                    )

    # 6 haneli, mevcut kullanıcılarla çakışmayan benzersiz bir oyuncu ID'si üretir
    def create_player_id(self) -> int:
        #ID Kontrolü
        while True:
            yeni_id = random.randint(100000, 999999)
            if yeni_id not in self.__persons:
                return yeni_id

    # Yeni kullanıcıyı doğrular, şifresini tuzlayıp hashler ve veritabanına kaydeder
    def register_player(self, nick_name: str, password: str, password_again: str) -> Person:
        # Aynı kullanıcı adıyla kayıtlı biri olup olmadığını kontrol et
        try:
            self.search_name(nick_name)
        except ValueError:
            pass
        else:
            raise ValueError(Authentication_System.error_codes[0])

        #Şifre eşleşme kontrolü
        if password != password_again:
            raise ValueError(Authentication_System.error_codes[1])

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
        self.__persons[yeni_id] = Person(yeni_id, nick_name, salt, password_hash)
        self.save()
        return self.__persons[yeni_id]

    # Bellekteki tüm kullanıcıları JSON formatında veritabanı dosyasına yazar
    def save(self):
        veri = {}
        for k_id, p in self.__persons.items():
            veri[str(k_id)] = [p.nick_name, p.salt, p.password_hash]

        with open(self._db_path, "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=4, ensure_ascii=False)

    # Verilen kullanıcı adına sahip Person nesnesini bulur, yoksa hata fırlatır
    def search_name(self, nick: str) -> Person:
        for p in self.__persons.values():
            if nick == p.nick_name:
                return p
        raise ValueError(Authentication_System.error_codes[2])

    # Verilen ID'ye sahip Person nesnesini bulur, yoksa hata fırlatır
    def search_id(self, id) -> Person:
        # Hem int hem sayısal string ID girişlerini destekle
        try:
            aranan_id = int(id)
        except (TypeError, ValueError):
            raise ValueError(Authentication_System.error_codes[3])

        if aranan_id in self.__persons:
            return self.__persons[aranan_id]
        raise ValueError(Authentication_System.error_codes[3])

    # Kullanıcı adı ve şifreyi hash karşılaştırmasıyla doğrular, başarılıysa Person döndürür
    def login_player(self, nick: str, password: str) -> Person:
        try:
            p = self.search_name(nick)
        except ValueError:
            raise ValueError(Authentication_System.error_codes[4])

        # Kullanıcının tuz değeri ile girilen şifreyi tekrar hashleyip karşılaştır
        try:
            salt_bytes = bytes.fromhex(p.salt)
        except ValueError:
            raise ValueError(Authentication_System.error_codes[4])

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt_bytes,
            100000,
        ).hex()

        if password_hash != p.password_hash:
            raise ValueError(Authentication_System.error_codes[4])
        return p
                    