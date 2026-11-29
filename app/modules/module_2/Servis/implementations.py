class Sunucu:
    kapasite = 1000
    aktif_oturumlar = []
    oncelikli_oturumlar = []
    oncelikli_oturumda_olanlar_listesi = []

    @classmethod
    def oturum_baslatma(cls, player_id):
        if player_id in cls.aktif_oturumlar or player_id in cls.oncelikli_oturumlar:
            raise ValueError("Lütfen önce aktif veya duraklatılmış oturumunuzu kapatınız.")
        cls.aktif_oturumlar.append(player_id)
        return cls.durum_kontrol(player_id)

    @classmethod
    def durum_kontrol(cls, player_id):
        if player_id in cls.oncelikli_oturumlar:
            return "paused"
        if player_id not in cls.aktif_oturumlar:
            raise ValueError("Aktif oturum bulunamadı.")
        sira = cls.aktif_oturumlar.index(player_id) + 1
        if sira > cls.kapasite:
            return "queued"
        return "running"

    @classmethod
    def paused(cls, player_id):
        if player_id not in cls.aktif_oturumlar or cls.durum_kontrol(player_id) != "running":
            raise ValueError("Sadece aktif olarak çalışan oturum duraklatılabilir.")
        cls.aktif_oturumlar.remove(player_id)
        cls.oncelikli_oturumlar.append(player_id)
        if player_id in cls.oncelikli_oturumda_olanlar_listesi:
            cls.oncelikli_oturumda_olanlar_listesi.remove(player_id)
        return "paused"

    @classmethod
    def resume(cls, player_id):
        if player_id not in cls.oncelikli_oturumlar:
            raise ValueError("Duraklatılmış oturum bulunamadı.")
        cls.oncelikli_oturumlar.remove(player_id)

        if len(cls.aktif_oturumlar) >= cls.kapasite:
            yerlestirme_sirasi = cls.kapasite
            while yerlestirme_sirasi < len(cls.aktif_oturumlar):
                if cls.aktif_oturumlar[yerlestirme_sirasi] in cls.oncelikli_oturumda_olanlar_listesi:
                    yerlestirme_sirasi += 1
                    continue
                cls.aktif_oturumlar.insert(yerlestirme_sirasi, player_id)
                cls.oncelikli_oturumda_olanlar_listesi.append(player_id)
                break
            else:
                cls.aktif_oturumlar.append(player_id)
                cls.oncelikli_oturumda_olanlar_listesi.append(player_id)
        else:
            cls.aktif_oturumlar.append(player_id)

        return cls.durum_kontrol(player_id)

    @classmethod
    def finished(cls, player_id):
        if player_id in cls.aktif_oturumlar:
            cls.aktif_oturumlar.remove(player_id)
            if player_id in cls.oncelikli_oturumda_olanlar_listesi:
                cls.oncelikli_oturumda_olanlar_listesi.remove(player_id)
            return "finished"
        if player_id in cls.oncelikli_oturumlar:
            cls.oncelikli_oturumlar.remove(player_id)
            return "finished"
        raise ValueError("Sonlandırılacak oturum bulunamadı.")