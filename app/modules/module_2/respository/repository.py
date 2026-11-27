import random
import json
import os
import hashlib

class Repository:
    error_codes = {0:"Geçersiz Kullanıcı Adı",1:"Farklı Şifre"}
    def __init__(self):
        with open("respository.json","r",encoding="utf-8") as f:
            self.dosya = json.load(f)

    def create_player_id(self):
        while True:
            id = random.randrange(100000 , 999999)
            if id not in self.dosya:
                break
        return id

    def register_player(self,id,nick_name,password,password_again):
        for idler,degerler in self.dosya:
            if degerler[0]==nick_name:
                code,error = Repository.error_codes[0]
                return code,error
        if password !=password_again:
            code,error = Repository.error_codes[1]
            
        salt = os.urandom(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            100000
        )

        self.dosya[id] = [nick_name,salt,password_hash]