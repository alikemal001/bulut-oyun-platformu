from abc import ABC,abstractmethod
import random
from Servis import Server

class GameSessionBase(ABC):
    #geçmişte üretilen idlerin listesi
    session_id_katalog={}
    def __init__(self, player_id, game_id,server=None):
        if int(player_id) > 999999 or int(player_id) < 100000:
            raise ValueError("Geçersiz kullanıcı id")
        self._player_id = player_id

        if int(game_id) > 999999 or int(game_id) < 100000:
            raise ValueError("Geçersiz oyun id")
        self._game_id = game_id
        self._duration_minutes = 0
        self._session_id = self.session_id_uretme()
        if server is None:
            self._server = Server.sunucu_bul()
        else:
            self._server=Server.sunucu_sec(server)
        self._status = self._server.oturum_baslat(self.player_id)
        self.session_id_kaydetme(self.player_id,self.session_id)
        

    @property
    def session_id(self):
        return self._session_id

    @property
    def duration_minutes(self):
        return self._duration_minutes

    #Durum Okuma
    @property
    def status(self):
        if self._status == "finished":
            return self._status
        self._status,sira = self._server.sira_bilgisi(self.player_id)
        return self._status

    @property
    def game_id(self):
        return self._game_id

    @property
    def player_id(self):
        return self._player_id

    #Sıra Okuma
    @property
    def sira(self):
        if self._status == "finished":
            return None
        self._status,sira = self._server.sira_bilgisi(self.player_id)
        if self._status == "queued":
            return sira

    @property
    def server(self):
        return self._server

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
        self._status,gecen_zaman = self._server.pause(self.player_id)
        self._duration_minutes += gecen_zaman

    #Oyun Oturumunu Devam Ettirme
    def resume(self):
        self._status = self._server.resume(self.player_id)

    #Oyun Oturumunu Bitirme
    def finished(self):
        self._status,gecen_zaman = self._server.finish(self.player_id)
        if gecen_zaman != None:
            self._duration_minutes += gecen_zaman

    #Süreyi Saat:Dakika Formatına getirme
    @staticmethod
    def sure_formatla(sure):
        saat = sure//60
        dakika = sure %60
        return f"{saat}:{dakika}"
