from datetime import datetime
class Sunucu:
    kapasite = 1000
    oynayanlar = []
    normal_kuyruk = []
    oncelikli_kuyruk = []
    duraklatilanlar = []
    sira_onceliklide = True  # True: öncelikli kuyruktan al, False: normal kuyruktan al
    start_time = {}

    @classmethod
    def oturum_baslat(cls, player_id):
        if (player_id in cls.oynayanlar or player_id in cls.normal_kuyruk or
                player_id in cls.oncelikli_kuyruk or player_id in cls.duraklatilanlar):
            raise ValueError("Zaten mevcut bir oturumunuz var.")

        if len(cls.oynayanlar) < cls.kapasite:
            cls.oynayanlar.append(player_id)
            return cls.running(player_id)
        cls.normal_kuyruk.append(player_id)
        return "queued"

    @classmethod
    def sira_bilgisi(cls, player_id):
        if player_id in cls.oynayanlar:
            return "running", 0
        if player_id in cls.oncelikli_kuyruk:
            return "queued", cls.oncelikli_kuyruk.index(player_id) + 1
        if player_id in cls.normal_kuyruk:
            return "queued", cls.normal_kuyruk.index(player_id) + 1
        if player_id in cls.duraklatilanlar:
            return "paused", 0
        raise ValueError("Oturum bulunamadı.")

    @classmethod
    def koltuk_doldur(cls):
        while len(cls.oynayanlar) < cls.kapasite and (cls.oncelikli_kuyruk or cls.normal_kuyruk):
            if cls.sira_onceliklide and cls.oncelikli_kuyruk:
                alinan = cls.oncelikli_kuyruk.pop(0)
                cls.oynayanlar.append(alinan)
                cls.running(alinan)
            elif not cls.sira_onceliklide and cls.normal_kuyruk:
                alinan = cls.normal_kuyruk.pop(0)
                cls.oynayanlar.append(alinan)
                cls.running(alinan)
            cls.sira_onceliklide = not cls.sira_onceliklide

    @classmethod
    def pause(cls, player_id):
        if player_id not in cls.oynayanlar:
            raise ValueError("Sadece aktif oynayan oturum duraklatılabilir.")
        cls.oynayanlar.remove(player_id)
        cls.duraklatilanlar.append(player_id)
        gecen_sure_dakika = (datetime.now() - cls.start_time[player_id]).total_seconds() // 60
        cls.start_time[player_id] = None
        cls.koltuk_doldur()
        return "paused", gecen_sure_dakika

    @classmethod
    def resume(cls, player_id):
        if player_id not in cls.duraklatilanlar:
            raise ValueError("Duraklatılmış oturum bulunamadı.")
        cls.duraklatilanlar.remove(player_id)

        if len(cls.oynayanlar) < cls.kapasite:
            cls.oynayanlar.append(player_id)
            return cls.running(player_id)
        cls.oncelikli_kuyruk.append(player_id)
        return "queued"

    @classmethod
    def finish(cls, player_id):
        if player_id in cls.oynayanlar:
            cls.oynayanlar.remove(player_id)
            cls.koltuk_doldur()
        elif player_id in cls.normal_kuyruk:
            cls.normal_kuyruk.remove(player_id)
        elif player_id in cls.oncelikli_kuyruk:
            cls.oncelikli_kuyruk.remove(player_id)
        elif player_id in cls.duraklatilanlar:
            cls.duraklatilanlar.remove(player_id)
        else:
            raise ValueError("Oturum bulunamadı.")

        baslangic = cls.start_time.pop(player_id, None)
        if baslangic is not None:
            gecen_sure_dakika = (datetime.now() - baslangic).total_seconds() // 60
            return "finished", gecen_sure_dakika
        return "finished", 0

    @classmethod
    def running(cls, player_id):
        cls.start_time[player_id] = datetime.now()
        return "running"