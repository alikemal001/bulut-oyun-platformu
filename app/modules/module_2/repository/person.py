from dataclasses import dataclass

# Sistemdeki bir kullanıcıyı ve yetki bilgisini temsil eden veri sınıfı
@dataclass
class Person:
    id: int
    nick_name: str
    salt: str
    password_hash: str
    is_admin: bool = False
    age: int = 18

