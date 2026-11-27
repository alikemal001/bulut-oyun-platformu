from abc import ABC,abstractmethod

class GameSessionBase(ABC):
    session_id_katalog={}
    def __init__(self, player_id, game_id,):
        if player_id > 999999 or player_id < 100000:
            raise ValueError("Geçersiz kullanıcı id")
        self.__player_id = player_id
        if game_id > 999999 or game_id < 100000:
            raise ValueError("Geçersiz oyun id")
        self.__game_id = game_id
    