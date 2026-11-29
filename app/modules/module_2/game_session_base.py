from abc import ABC,abstractmethod
import random
from datetime import datetime, timedelta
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
        self.status = Sunucu.oturum_baslatma(self.__player_id)
        self.__baslama_bitis_durdurma = {"pause_time_sec":0}

    @property
    def session_id(self):
        return self.__session_id

    @property
    def duration_minutes(self):
        return self.__duration_minutes

    @property
    def status(self):
        self.__status = Sunucu.durum_kontrol(self.__player_id)
        return self.__status

    @status.setter
    def status(self):
        if self.status == "running":
            self.baslatma()
        

    @classmethod
    def session_id_uretme(cls):
        while True:
            cache_id = random.randint(100000,999999)
            if cache_id not in cls.session_id_katalog.values():
                return cache_id
    @classmethod
    def session_id_kaydetme(cls,id,session_id):
        cls.session_id_katalog.setdefault(id, []).append(session_id)

    @abstractmethod
    def maliyet(self):
        pass

    def baslatma(self):
        self.__baslama_bitis_durdurma["start"] = datetime.now()

    def paused(self):
        self.__status = Sunucu.paused(self.__player_id)
        self.__paused_time = datetime.now()

    def resume():
        pass
