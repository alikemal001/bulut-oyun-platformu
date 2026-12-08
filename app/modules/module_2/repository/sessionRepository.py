import json
import os

# Hem paket içinden (relative) hem de doğrudan module_2 dizininden çalışabilecek hata import'u
try:
    from ..error import KayitBulunamadiHatasi
except ImportError:
    from error import KayitBulunamadiHatasi

# sessionVeriTabani.json dosyasının çalışma dizininden bağımsız olarak bu dosyanın yanındaki tam yolu
dosya_yolu = os.path.join(os.path.dirname(__file__), "sessionVeriTabani.json")


# Aktif ve geçmiş oyun oturumlarını bellekte ve JSON veritabanında yöneten sınıf
class SessionRepository:
    # Veritabanı dosyasını okuyarak sayısal kullanıcı ve oturum kayıtlarını belleğe yükler
    def __init__(self, json_dosya: str = dosya_yolu):
        self._json_dosya = json_dosya
        self.aktif_oturumlar = {}
        self._session_data = {}

        if os.path.exists(self._json_dosya):
            with open(self._json_dosya, "r", encoding="utf-8") as f:
                ham_veri = json.load(f)
                for p_id, oturumlar in ham_veri.items():
                    if not str(p_id).isdigit() or not isinstance(oturumlar, dict):
                        continue
                    gecerli_oturumlar = {
                        str(s_id): detay
                        for s_id, detay in oturumlar.items()
                        if str(s_id).isdigit()
                    }
                    if gecerli_oturumlar:
                        self._session_data[str(p_id)] = gecerli_oturumlar

    # Tamamlanan bir oturumu oyuncunun geçmişine ekler ve JSON dosyasına kalıcı olarak kaydeder
    def save_session(self, session_dict: dict, player_id, session_id):
        p_key = str(player_id)
        s_key = str(session_id)
        self._session_data.setdefault(p_key, {})[s_key] = session_dict
        with open(self._json_dosya, "w", encoding="utf-8") as f:
            json.dump(self._session_data, f, indent=4, ensure_ascii=False)

    # Belirli bir oyuncunun belirtilen geçmiş oturum kaydını siler ve JSON dosyasını günceller
    def delete_session(self, player_id, session_id):
        p_key = str(player_id)
        s_key = str(session_id)
        if p_key not in self._session_data or s_key not in self._session_data[p_key]:
            raise KayitBulunamadiHatasi(f"{player_id} için {session_id} ID'li oturum bulunamadı.", detay=session_id)
        silinen = self._session_data[p_key].pop(s_key)
        if not self._session_data[p_key]:
            self._session_data.pop(p_key)
        with open(self._json_dosya, "w", encoding="utf-8") as f:
            json.dump(self._session_data, f, indent=4, ensure_ascii=False)
        return silinen

    # Şu anda bellekte açık olan eş zamanlı oturum sayısını döndürür
    def es_zamanli_oturum_sayisi(self):
        return len(self.aktif_oturumlar)

    # Geçmişte oluşturulmuş tüm oturum ID'lerini tam sayı listesi olarak döndürür
    def session_id_katalog(self):
        just_session_ids = []
        for player_sessions in self._session_data.values():
            just_session_ids.extend(player_sessions.keys())
        return [int(session_id) for session_id in just_session_ids if str(session_id).isdigit()]

    # Bellekteki aktif oturumları oturum türü, durum ve sunucu bölgesine göre filtreler
    def canli_filtrele(self, oturum_turu=None, durum=None, bolge=None):
        hedef_bolge = bolge.upper().strip() if bolge is not None else None
        filtrelenmis_oturumlar = []
        for oturum in self.aktif_oturumlar.values():
            if oturum_turu is not None and oturum.__class__.__name__ != oturum_turu:
                continue
            if durum is not None and oturum.status != durum:
                continue
            if hedef_bolge is not None and oturum._server.bolge.upper().strip() != hedef_bolge:
                continue
            filtrelenmis_oturumlar.append(oturum)
        return filtrelenmis_oturumlar

    # Belirli bir oyuncunun tamamlanmış tüm geçmiş oturumlarını döndürür
    def oyuncu_gecmisi(self, player_id):
        p_key = str(player_id)
        if p_key not in self._session_data:
            raise KayitBulunamadiHatasi(f"{player_id} için geçmiş oturum bulunamadı.", detay=player_id)
        return self._session_data[p_key]

    # Belirli bir oyuncuya ait tekil bir oturum kaydını session_id ile bulur
    def oturum_bul(self, player_id, session_id):
        p_key = str(player_id)
        s_key = str(session_id)
        if p_key not in self._session_data:
            raise KayitBulunamadiHatasi(f"{player_id} için geçmiş oturum bulunamadı.", detay=player_id)
        if s_key not in self._session_data[p_key]:
            raise KayitBulunamadiHatasi(f"{player_id} için {session_id} ID'li oturum bulunamadı.", detay=session_id)
        return self._session_data[p_key][s_key]

    # Geçmiş oturumları oturum türü, oyun ID'si ve sunucu bölgesine göre filtreleyip döndürür
    def gecmis_filtrele(self, oturum_turu=None, game_id=None, bolge=None):
        hedef_bolge = bolge.upper().strip() if bolge is not None else None
        filtrelenmis_oturumlar = {}
        for player_id, player_sessions in self._session_data.items():
            for session_id, session in player_sessions.items():
                if oturum_turu is not None and session["oturum_turu"] != oturum_turu:
                    continue
                if game_id is not None and session["game_id"] != game_id:
                    continue
                if hedef_bolge is not None and session["sunucu_bolge"].upper().strip() != hedef_bolge:
                    continue
                if player_id not in filtrelenmis_oturumlar:
                    filtrelenmis_oturumlar[player_id] = {}
                filtrelenmis_oturumlar[player_id][session_id] = session
        return filtrelenmis_oturumlar

    # Tüm geçmiş oturumlardan elde edilen toplam geliri (TL) hesaplar
    def toplam_gelir(self):
        toplam = 0
        for player_sessions in self._session_data.values():
            for session in player_sessions.values():
                toplam += session["maliyet_tl"]
        return toplam
