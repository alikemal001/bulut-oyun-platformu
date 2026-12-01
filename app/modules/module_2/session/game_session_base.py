from abc import ABC,abstractmethod
import random
from Servis import Sunucu

class GameSessionBase(ABC):
    #geçmişte üretilen idlerin listesi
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

    #Durum Okuma
    @property
    def status(self):
        if self.__status == "finished":
            return self.__status
        self.__status,sira = Sunucu.sira_bilgisi(self.__player_id)
        return self.__status

    def status_update(self,yeni):
        self.__status = yeni

    @property
    def game_id(self):
        return self.__game_id

    @property
    def player_id(self):
        return self.__player_id

    #Sıra Okuma
    @property
    def sıra(self):
        if self.__status == "finished":
            return None
        self.__status,sira = Sunucu.sira_bilgisi(self.__player_id)
        if self.__status == "queued":
            return sira

    #Oturum ID'si Üretme
    @classmethod
    def session_id_uretme(cls):
        while True:
            cache_id = random.randint(100000,999999)
            if not any(cache_id in oturumlar for oturumlar in cls.session_id_katalog.values()):
                return cache_id

    #Oturum ID'sini Kataloğa Kaydetme
    @classmethod
    def session_id_kaydetme(cls,id,session_id):
        cls.session_id_katalog.setdefault(id, []).append(session_id)

    @abstractmethod
    def maliyet(self):
        pass

    @abstractmethod
    def kaynak_tuketimi(self):
        pass

    #Oyun Oturumunu Durdurma
    def pause(self): 
        self.__status,gecen_zaman = Sunucu.pause(self.__player_id)
        self.__duration_minutes += gecen_zaman

    #Oyun Oturumunu Devam Ettirme
    def resume(self):
        self.__status = Sunucu.resume(self.__player_id)

    #Oyun Oturumunu Bitirme
    def finished(self):
        self.__status,gecen_zaman = Sunucu.finish(self.__player_id)
        if gecen_zaman != None:
            self.__duration_minutes += gecen_zaman

    #Süreyi Saat:Dakika Formatına getirme
    @staticmethod
    def sure_formatla(sure):
        saat = sure//60
        dakika = sure %60
        return f"{saat}:{dakika}"

    def sure_ekle(self,sure):
        self.__duration_minutes+=sure
