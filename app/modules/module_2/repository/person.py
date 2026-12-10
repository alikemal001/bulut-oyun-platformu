from dataclasses import dataclass

# Sistemdeki bir kullanıcıyı temsil eden veri sınıfı
@dataclass
class Person:
    id: int
    nick_name: str
    salt: str
    password_hash: str

