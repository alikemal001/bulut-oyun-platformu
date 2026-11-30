import random
class Repo:
    oyunlar ={id :"Arena"}

    @classmethod
    # Daha önce kullanılmamış 6 haneli benzersiz oyun kimliği üretir
    def id_uretme(cls):
        while True:
            id = str(random.randint(100000,999999))
            if id not in cls.oyunlar:
                break
        return id

    @classmethod
    # Üretilen oyun kimliğini ve oyun adını sözlüğe kaydede
    def id_kaydetme(cls,isim: str,id: str):
        cls.oyunlar[id] = isim
    