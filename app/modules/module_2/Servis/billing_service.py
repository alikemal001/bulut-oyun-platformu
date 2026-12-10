from .transaction import Transaction
from datetime import datetime
import json
import os
import random

# Hem paket içinden (relative) hem de doğrudan module_2 dizininden çalışabilecek hata import'u
try:
    from ..error import (
        BakiyeHatasi,
        GecersizParametreHatasi,
        KayitBulunamadiHatasi,
    )
except ImportError:
    from error import (
        BakiyeHatasi,
        GecersizParametreHatasi,
        KayitBulunamadiHatasi,
    )

# cuzdan.json dosyasının çalışma dizininden bağımsız olarak repository klasöründeki tam yolu
CUZDAN_DOSYA_YOLU = os.path.join(os.path.dirname(os.path.dirname(__file__)), "repository", "cuzdan.json")


# Oyuncu cüzdan bakiyelerini, bakiye yüklemelerini, oturum tahsilatlarını ve işlem geçmişini yöneten sınıf
class BillingService:
    # Cüzdan dosyasını belirler, bakiye/işlem yapılarını hazırlar ve mevcut verileri yükler
    def __init__(self, dosya_yolu=CUZDAN_DOSYA_YOLU):
        self._dosya_yolu = dosya_yolu
        self._bakiyeler = {}   # {"100452": 150.0}
        self._islemler = []    # [Transaction, ...]
        self._yukle()

    # Cüzdan JSON dosyasından bakiyeleri ve işlem geçmişini belleğe yükler
    def _yukle(self):
        # Dosya yoksa veya boşsa (0 byte) hata vermeden boş başla
        if not os.path.exists(self._dosya_yolu) or os.path.getsize(self._dosya_yolu) == 0:
            return
        with open(self._dosya_yolu, "r", encoding="utf-8") as f:
            veri = json.load(f)
        self._bakiyeler = veri.get("bakiyeler", {})
        self._islemler = [Transaction.from_dict(x) for x in veri.get("islemler", [])]

    # Bellekteki güncel bakiye ve işlem listesini JSON dosyasına kalıcı olarak yazar
    def _kaydet(self):
        veri = {
            "bakiyeler": self._bakiyeler,
            "islemler": [t.to_dict() for t in self._islemler],
        }
        with open(self._dosya_yolu, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=4)

    # Mevcut işlemlerle çakışmayan 6 haneli benzersiz bir işlem (dekont) ID'si üretir
    def _islem_id_uret(self):
        mevcut_idler = {t.islem_id for t in self._islemler}
        while True:
            yeni_id = random.randint(100000, 999999)
            if yeni_id not in mevcut_idler:
                return yeni_id

    # Oyuncunun mevcut cüzdan bakiyesini (TL) döndürür; kaydı yoksa 0.0 kabul eder
    def bakiye_sorgula(self, player_id):
        return round(self._bakiyeler.get(str(player_id), 0.0), 2)

    # Oyuncunun cüzdanına bakiye yükler, 200 TL ve üzeri yüklemelerde %10 bonus ekler ve dekont oluşturur
    def bakiye_yukle(self, player_id, tutar):
        if isinstance(tutar, bool) or not isinstance(tutar, (int, float)) or tutar <= 0:
            raise GecersizParametreHatasi("Yüklenecek tutar 0'dan büyük sayısal bir değer olmalıdır.", detay=tutar)

        anahtar = str(player_id)
        mevcut = self._bakiyeler.get(anahtar, 0.0)
        self._bakiyeler[anahtar] = round(mevcut + tutar, 2)

        dekont = Transaction(
            islem_id=self._islem_id_uret(),
            player_id=int(player_id),
            tutar=round(float(tutar), 2),
            islem_turu="yukleme",
            aciklama="Cüzdan bakiye yüklemesi",
            tarih=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
        self._islemler.append(dekont)

        # 200 TL ve üzeri yüklemeye %10 hediye bakiye
        if tutar >= 200:
            bonus = round(tutar * 0.10, 2)
            self._bakiyeler[anahtar] = round(self._bakiyeler[anahtar] + bonus, 2)
            self._islemler.append(
                Transaction(
                    islem_id=self._islem_id_uret(),
                    player_id=int(player_id),
                    tutar=bonus,
                    islem_turu="bonus",
                    aciklama="%10 Yükleme Bonusu",
                    tarih=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                )
            )

        self._kaydet()
        return self._bakiyeler[anahtar]

    # Oturum açılmadan önce oyuncunun bakiyesinin minimum tutarı karşılayıp karşılamadığını kontrol eder
    def on_bakiye_kontrolu(self, player_id, min_tutar=30.0):
        bakiye = self.bakiye_sorgula(player_id)
        if bakiye < min_tutar:
            raise BakiyeHatasi(
                f"Oturum başlatmak için en az {min_tutar} TL bakiye gerekir. Mevcut bakiye: {bakiye} TL",
                detay=bakiye,
            )
        return True

    # Tamamlanan oturumun ücretini oyuncunun cüzdanından düşer ve harcama dekontu kaydeder
    def oturum_tahsil_et(self, player_id, session_id, sure_dakika, oturum_turu, tutar):
        tutar = round(float(tutar), 2)
        if tutar <= 0:
            return self.bakiye_sorgula(player_id)

        anahtar = str(player_id)
        mevcut = self._bakiyeler.get(anahtar, 0.0)
        # Negatif bakiyeye düşebilir; bir sonraki girişte on_bakiye_kontrolu engeller
        self._bakiyeler[anahtar] = round(mevcut - tutar, 2)

        dekont = Transaction(
            islem_id=self._islem_id_uret(),
            player_id=int(player_id),
            tutar=tutar,
            islem_turu="harcama",
            aciklama=f"{oturum_turu} ({sure_dakika} dk) - ID:{session_id}",
            tarih=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
        self._islemler.append(dekont)
        self._kaydet()
        return self._bakiyeler[anahtar]

    # Oyuncunun tüm veya belirli türdeki ("yukleme", "harcama", "bonus") işlem geçmişini listeler
    def islem_gecmisi(self, player_id, islem_turu=None):
        sonuc = [t for t in self._islemler if t.player_id == int(player_id)]
        if islem_turu is not None:
            sonuc = [t for t in sonuc if t.islem_turu == islem_turu]
        if not sonuc:
            raise KayitBulunamadiHatasi("Oyuncuya ait işlem kaydı bulunamadı.", detay=player_id)
        return sonuc

    # Sayısal para tutarını iki ondalıklı "TL" metin biçimine çevirir
    @staticmethod
    def tutar_formatla(tutar):
        if isinstance(tutar, bool) or not isinstance(tutar, (int, float)):
            raise GecersizParametreHatasi("Tutar sayısal bir değer olmalıdır.", detay=tutar)
        return f"{float(tutar):.2f} TL"
