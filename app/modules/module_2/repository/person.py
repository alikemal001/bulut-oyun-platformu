import dataclasses

# Sistemdeki bir kullanıcıyı temsil eden veri sınıfı
@dataclasses.dataclass
class Person:
    id: int
    nick_name: str
    salt: str
    password_hash: str

