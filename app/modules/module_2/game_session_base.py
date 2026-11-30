from abc import ABC,abstractmethod
import random
from Servis import Sunucu

class GameSessionBase(ABC):
    session_id_katalog={}
    def __init__(self, player_id, game_id):
        if int(player_id) > 999999 or int(player_id) < 100000:
            raise ValueError("Geçersiz kullanıcı id")
        self.__player_id = player_id

        if int(game_id) > 999999 or int(game_id) < 100000:
            raise ValueError("Geçersiz oyun id")
        self.__game_id = game_id
        self.__duration_minutes = 0
        self.__session_id = self.session_id_uretme()
        self.session_id_kaydetme(self.__player_id,self.__session_id)
        self.__status = Sunucu.oturum_baslat(self.__player_id)

    @property
    def session_id(self):
        return self.__session_id

    @property
    def duration_minutes(self):
        return self.__duration_minutes

    @property
    def status(self):
        if self.__status == "finished":
            return self.__status
        self.__status,sira = Sunucu.sira_bilgisi(self.__player_id)
        return self.__status

    @classmethod
    def session_id_uretme(cls):
        while True:
            cache_id = random.randint(100000,999999)
            if not any(cache_id in oturumlar for oturumlar in cls.session_id_katalog.values()):
                return cache_id
    @classmethod
    def session_id_kaydetme(cls,id,session_id):
        cls.session_id_katalog.setdefault(id, []).append(session_id)

    @abstractmethod
    def maliyet(self):
        pass

    def pause(self): 
        self.__status,gecen_zaman = Sunucu.pause(self.__player_id)
        self.__duration_minutes += gecen_zaman

    def resume(self):
        self.__status = Sunucu.resume(self.__player_id)

    def finished(self):
        self.__status,gecen_zaman = Sunucu.finish(self.__player_id)
        if gecen_zaman != None:
            self.__duration_minutes += gecen_zaman

