import json
import os
from Servis import Server

dosya_yolu = os.path.join(os.path.dirname(__file__), "sessionVeriTabani.json")

class SessionRepository:
    def __init__(self, json_dosya: str = dosya_yolu):
        self._json_dosya = json_dosya
        with open(json_dosya, "r", encoding="utf-8") as f:
            self._session_data = json.load(f)

    def save_session(self, session_dict: dict, player_id: int , session_id: str):
        self._session_data[player_id][session_id] = session_dict
        with open(self._json_dosya, "w", encoding="utf-8") as f:
            json.dump(self._session_data, f, indent=4, ensure_ascii=False)

    def session_id_katalog(self):
        just_session_ids = []
        for player_sessions in self._session_data.values():
            just_session_ids.extend(player_sessions.keys())
        return [int(session_id) for session_id in just_session_ids]

    def canli_filtrele(self,oturum_turu=None, durum=None, bolge=None):
        pass