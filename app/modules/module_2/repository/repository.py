import random
import json
import os
import hashlib
from .person import Person


class Authentication_System:
    error_codes = { 0: "Aynı İsimli Kullanıcı Mevcut",
                    1: "Farklı Şifre",
                    2: "Kullanıcı Bulunamadı",
                    3: "ID mevcut Değil",
                    4: "Başarısız Giriş"}

    def __init__(self):
        self.__persons: dict[str, Person] = {}

        with open("veriTabani.json", "r", encoding="utf-8") as f:
            dosya = json.load(f)
            for k_id, degerler in dosya.items():
                self.__persons[k_id] = Person(
                    k_id, degerler[0], degerler[1], degerler[2]
                )

        #ID Oluşturma
    def create_player_id(self) -> int:
        #ID Kontrolü
        while True:
            yeni_id = random.randrange(100000, 999999)
            if yeni_id not in self.__persons:
                return yeni_id

        #Kayıt Olma
    def register_player(self, nick_name: str, password: str, password_again: str):
        kontrol = self.search_name(nick_name)
        if isinstance(kontrol,Person):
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
        return None, self.__persons[yeni_id]

    #Kayıt
    def save(self):
        veri = {}
        for k_id, p in self.__persons.items():
            veri[k_id]= [p.nick_name, p.salt, p.password_hash]

        with open("veriTabani.json", "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=4, ensure_ascii=False)

    #Nick name ile arama
    def search_name(self,nick):
        for p in self.__persons.values():
            if nick == p.nick_name:
                return p
        raise ValueError(Authentication_System.error_codes[2])

    #ID ile arama(Dışarı Açacağımız yoksa gerek yok)
    def search_id(self,id):
        if id in self.__persons.keys():
            return self.__persons[id]
        raise ValueError(Authentication_System.error_codes[3])

    #Giriş Yapma
    def login_player(self,nick,password):
        p = self.search_name(nick)
        if isinstance(p,Person)!=True:
            raise ValueError(Authentication_System.error_codes[4])
        salt = p.salt
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            100000,
        ).hex()

        if password_hash != p.password_hash:
            raise ValueError(Authentication_System.error_codes[4])
        return p