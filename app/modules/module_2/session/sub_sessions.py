from .game_session_base import GameSessionBase

class StandardSession(GameSessionBase):

    def __init__(self, player_id, game_id):
        super().__init__(player_id, game_id)
        self.__resolution = "1080p HD"

    @property
    def resolution(self):
        return self.__resolution

    def maliyet(self):
        return self.duration_minutes * 10

    def kaynak_tuketimi(self):
        toplam_veri_kullanimi = 0.15 * self.duration_minutes
        cpu_kullanimi_yuzde = 30
        if self.status == "running":
            return toplam_veri_kullanimi,cpu_kullanimi_yuzde
        return toplam_veri_kullanimi,0

class HighQualitySession(GameSessionBase):
    def __init__(self, player_id, game_id, bitrate):
        super().__init__(player_id, game_id)
        self.__resolution = "4K"
        self.bitrate=bitrate

    @property
    def resolution(self):
        return self.__resolution

    @property
    def bitrate(self):
        return self.__bitrate

    @bitrate.setter
    def bitrate(self,yeni):
        if yeni<15 or yeni >75:
            raise ValueError("Bitrate 15-75 arasında olmalıdır")
        self.__bitrate = yeni