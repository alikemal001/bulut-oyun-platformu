import dataclasses

@dataclasses
class Person:
    id: int
    nick_name: str
    salt: str
    password_hash: str
