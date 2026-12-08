from dataclasses import dataclass, asdict


# Cüzdandaki tek bir para hareketini (yükleme, harcama, bonus) temsil eden veri sınıfı
@dataclass
class Transaction:
    islem_id: int
    player_id: int
    tutar: float
    islem_turu: str  # "yukleme" | "harcama" | "bonus"
    aciklama: str
    tarih: str

    # Transaction nesnesini JSON kaydına uygun sözlüğe dönüştürür
    def to_dict(self):
        return asdict(self)

    # JSON'dan okunan sözlük verisinden Transaction nesnesi oluşturur
    @classmethod
    def from_dict(cls, veri):
        return cls(**veri)
