from abc import ABC,abstractmethod
import random

class GameSessionBase(ABC):
    session_id_katalog={}
    aktif_oturumlar=[]
    sunucu_kapasitesi = 20
    def __init__(self, player_id, game_id):
        if int(player_id) > 999999 or int(player_id < 100000):
            raise ValueError("Geçersiz kullanıcı id")
        self.__player_id = player_id
        if int(game_id) > 999999 or int(game_id) < 100000:
            raise ValueError("Geçersiz oyun id")
        self.__game_id = game_id
        self.__duration_minutes = 0
        self.__session_id = self.session_id_uretme()
        self.session_id_kaydetme(self.__player_id,self.__session_id)
        self.aktif_oturumlar.append(self.__session_id)
        self.__status = "queued"
        self.durum_hesapla()

    @property
    def session_id(self):
        return self.__session_id

    @property
    def duration_minutes(self):
        return self.__duration_minutes

    @property
    def status(self):
        if self.__status == "paused" or self.__status == "finished" or self.__status == "running":
            return self.__status
        sıra_no = self.aktif_oturumlar.index(self.__session_id) + 1 - 20
        if sıra_no > 0:
            return f"Sıra numaran: {sıra_no}" +self.__status
        

    @classmethod
    def session_id_uretme(cls):
        while True:
            cache_id = random.randint(100000,999999)
            if cache_id not in cls.session_id_katalog.values():
                return cache_id
    @classmethod
    def session_id_kaydetme(cls,id,session_id):
        cls.session_id_katalog[id].append(session_id)

    @abstractmethod
    def maliyet(self):
        pass

    def oturumu_sonlandırma(self):
        self.__status = "finished"
        self.aktif_oturumlar.remove(self.__session_id)

    def durum_hesapla(self):
        sıra_no = self.aktif_oturumlar.index(self.__session_id) + 1 - 20
        if sıra_no <= 0:
            self.__status = "running"

    def zaman_gecir(self,zaman):
        if zaman > 0:
            self.__duration_minutes += zaman
    
