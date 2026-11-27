import dataclasses

@dataclasses
class Person:
    id= str
    nick_name = str
    salt = str
    hash_pass = str
