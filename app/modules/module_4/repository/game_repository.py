import json
import random
from abc import ABC, abstractmethod
from pathlib import Path

from app.modules.module_4.models.base import AchievementBase


# JSON tabanli depo siniflari icin ortak dosya okuma, yazma ve yol dogrulama temel sinifidir
class JsonRepositoryBase(ABC):
    # Depoyu hedef JSON yolu ve kalicilik bayragiyla baslatir
    def __init__(self, json_path: str | Path, persist: bool = True) -> None:
        self._persist = bool(persist)
        self.json_path = json_path

    # JSON dosya yolunu dondurur
    @property
    def json_path(self) -> Path:
        return self._json_path

    # JSON dosya yolunu bos olmayan Path nesnesi olarak dogrulayip ayarlar
    @json_path.setter
    def json_path(self, value: str | Path) -> None:
        if isinstance(value, bool) or not isinstance(value, (str, Path)):
            raise ValueError("json_path gecerli bir dosya yolu olmalidir.")
        cleaned = str(value).strip()
        if not cleaned:
            raise ValueError("json_path bos olamaz.")
        self._json_path = Path(cleaned)

    # JSON dosyasini okuyup alt sinif semasina gore dogrulanmis sozluk dondurur
    def _read_json_dict(self) -> dict:
        if not self._json_path.exists():
            return {}
        try:
            raw = json.loads(self._json_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{self._json_path.name} gecerli JSON degil.") from exc
        if not isinstance(raw, dict):
            raise ValueError(f"{self._json_path.name} kok yapisi sozluk olmalidir.")
        return self._validate_payload(raw)

    # Verilen sozluk yapisini JSON dosyasina yazar
    def _write_json_dict(self, payload: dict) -> None:
        self._json_path.parent.mkdir(parents=True, exist_ok=True)
        self._json_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    # Alt siniflarin JSON kok sozlugunu dogrulamasini ve temizlemesini zorunlu kilar
    @abstractmethod
    def _validate_payload(self, raw: dict) -> dict:
        raise NotImplementedError


# Oyun bazli 6 haneli basarim kimliklerini JSON dosyasinda ve kayitlari bellekte yonetir
class AchievementRepository(JsonRepositoryBase):
    DEFAULT_JSON_PATH = Path(__file__).resolve().parent / "game_achievements.json"

    # Depoyu hedef JSON dosyasi ve istege bagli baslangic kayitlariyla baslatir
    def __init__(
        self,
        records: list | None = None,
        json_path: str | Path | None = None,
        persist: bool = True,
    ) -> None:
        super().__init__(
            json_path=json_path if json_path is not None else self.DEFAULT_JSON_PATH,
            persist=persist,
        )
        self._records: list = []
        self._progress_records: list = []
        self._game_index: dict[str, list[str]] = self._read_json_dict() if self._persist else {}
        if self._persist:
            self._load_persisted_objects()
        if records is not None:
            for item in records:
                self.add(item)

    # Bellek ve diskteki süre bazlı ilerleme (AchievementProgress) kayıtlarını döndürür
    @property
    def progress_records(self) -> list:
        return self._progress_records

    # Yeni bir AchievementProgress kaydını depoya ekler ve JSON dosyasına kaydeder
    def add_progress(self, progress) -> None:
        from app.modules.module_4.models.progress import AchievementProgress

        if not isinstance(progress, AchievementProgress):
            raise TypeError("progress bir AchievementProgress nesnesi olmalidir.")
        self._progress_records.append(progress)
        self.save_state()

    # Bellek içi kayıt ve durum değişikliklerini game_achievements.json dosyasına kalıcı olarak yazar
    def save_state(self) -> None:
        if not self._persist:
            return
        self._write_json_dict(self._build_disk_payload())

    # JSON dosyasındaki _records ve _progress bloklarını ilgili sınıf nesnelerine dönüştürerek belleğe yükler
    def _load_persisted_objects(self) -> None:
        if not self._json_path.exists():
            return
        raw = json.loads(self._json_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return
        cls_map = self._achievement_class_map()
        for entry in raw.get("_records", []):
            if not isinstance(entry, dict):
                continue
            cls = cls_map.get(entry.get("ach_type"))
            if cls is None:
                continue
            item = cls.from_dict(entry)
            key = self._record_key(item)
            if not any(self._record_key(existing) == key for existing in self._records):
                self._records.append(item)
        from app.modules.module_4.models.progress import AchievementProgress

        for prog_data in raw.get("_progress", []):
            if isinstance(prog_data, dict):
                self._progress_records.append(AchievementProgress.from_dict(prog_data))

    # Disk kaydı için {game_id: [ids]} indeksini ve tam başarım/ilerleme kayıtlarını tek sözlükte birleştirir
    def _build_disk_payload(self) -> dict:
        payload: dict = {gid: list(ids) for gid, ids in self._game_index.items()}
        cls_map = self._achievement_class_map()
        serialized_records = []
        for item in self._records:
            type_name = item.__class__.__name__
            if type_name in cls_map and hasattr(item, "to_dict"):
                data = item.to_dict()
                data["ach_type"] = type_name
                serialized_records.append(data)
        if serialized_records:
            payload["_records"] = serialized_records
        if self._progress_records:
            payload["_progress"] = [p.to_dict() for p in self._progress_records]
        return payload

    # Desteklenen tüm AchievementBase alt sınıflarının ad -> sınıf eşlemesini döndürür
    @staticmethod
    def _achievement_class_map() -> dict:
        from app.modules.module_4.models.achievement import (
            CollectionAchievement,
            EventAchievement,
            SecretAchievement,
            SkillAchievement,
            SocialAchievement,
            StoryAchievement,
            StreakAchievement,
        )

        return {
            "StoryAchievement": StoryAchievement,
            "SkillAchievement": SkillAchievement,
            "SocialAchievement": SocialAchievement,
            "SecretAchievement": SecretAchievement,
            "EventAchievement": EventAchievement,
            "StreakAchievement": StreakAchievement,
            "CollectionAchievement": CollectionAchievement,
        }

    # Mevcut tum basarim ID'lerinden farkli 6 haneli benzersiz bir basarim ID'si uretir
    def generate_unique_id(self) -> str:
        if self._persist:
            self._game_index = self._read_json_dict()
        used_ids = self.all_known_ids()
        for _ in range(10000):
            candidate = str(random.randint(100000, 999999))
            if candidate not in used_ids:
                return candidate
        raise RuntimeError("Benzersiz 6 haneli basarim ID'si uretilemedi.")

    # JSON ve bellekte kayitli tum basarim kimliklerinin kumesini dondurur
    def all_known_ids(self) -> set[str]:
        known = {ach_id for ids in self._game_index.values() for ach_id in ids}
        for item in self._records:
            known.add(AchievementBase._normalize_id(item.achievement_id, "achievement_id"))
        for prog in self._progress_records:
            known.add(AchievementBase._normalize_id(prog.achievement_id, "achievement_id"))
        return known

    # Otomatik 6 haneli ID ureterek yeni basarim olusturur, depolar ve JSON'a kaydeder
    def create_achievement(
        self,
        achievement_cls: type[AchievementBase],
        player_id: str | int,
        game_id: str | int,
        points: int,
        **kwargs,
    ) -> AchievementBase:
        if not isinstance(achievement_cls, type) or not issubclass(achievement_cls, AchievementBase):
            raise TypeError("achievement_cls gecerli bir AchievementBase alt sinifi olmalidir.")
        new_id = self.generate_unique_id()
        item = achievement_cls(
            achievement_id=new_id,
            player_id=player_id,
            game_id=game_id,
            points=points,
            **kwargs,
        )
        self.add(item)
        return item

    # Basarim kaydini 6 haneli kimlik ve benzersiz anahtar kontroluyle ekler
    def add(self, item) -> None:
        ach_id, pid, gid = self._record_key(item)
        if not self.is_six_digit_id(ach_id):
            raise ValueError("achievement_id 6 haneli rakamsal bir kimlik olmalidir.")
        key = (ach_id, pid, gid)
        if any(self._record_key(existing) == key for existing in self._records):
            raise ValueError(f"Kayit zaten mevcut: {ach_id} ({pid} / {gid})")
        if self._persist:
            self._game_index = self._read_json_dict()
        self._records.append(item)
        game_ids = self._game_index.setdefault(gid, [])
        if ach_id not in game_ids:
            game_ids.append(ach_id)
        if self._persist:
            self._write_json_dict(self._build_disk_payload())

    # Basarim kimligine (ve istege bagli oyuncu/oyun kimligine) gore kayit bulur
    def get_by_id(
        self,
        achievement_id: str,
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ):
        clean_ach_id = AchievementBase._normalize_id(achievement_id, "achievement_id")
        clean_player_id = (
            AchievementBase._normalize_id(player_id, "player_id")
            if player_id is not None
            else None
        )
        clean_game_id = (
            AchievementBase._normalize_id(game_id, "game_id")
            if game_id is not None
            else None
        )
        for item in self._records:
            ach_id, pid, gid = self._record_key(item)
            if ach_id != clean_ach_id:
                continue
            if clean_player_id is not None and pid != clean_player_id:
                continue
            if clean_game_id is not None and gid != clean_game_id:
                continue
            return item
        return None

    # Belirli bir oyuncuya ait tum basarim kayitlarini dondurur
    def get_by_player(self, player_id: str | int) -> list:
        clean_player_id = AchievementBase._normalize_id(player_id, "player_id")
        return [
            item
            for item in self._records
            if AchievementBase._normalize_id(item.player_id, "player_id") == clean_player_id
        ]

    # Belirli bir oyuna ait tum basarim kayitlarini dondurur
    def get_by_game(self, game_id: str | int) -> list:
        clean_game_id = AchievementBase._normalize_id(game_id, "game_id")
        return [
            item
            for item in self._records
            if AchievementBase._normalize_id(item.game_id, "game_id") == clean_game_id
        ]

    # Depodaki tum basarim kayitlarinin kopyasini dondurur
    def get_all(self) -> list:
        return list(self._records)

    # Belirtilen basarim kaydini bellekten ve gerekiyorsa JSON indeksinden siler
    def remove(
        self,
        achievement_id: str,
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ) -> bool:
        clean_ach_id = AchievementBase._normalize_id(achievement_id, "achievement_id")
        clean_gid = (
            AchievementBase._normalize_id(game_id, "game_id")
            if game_id is not None
            else None
        )
        if self._persist:
            self._game_index = self._read_json_dict()
        target = self.get_by_id(clean_ach_id, player_id=player_id, game_id=clean_gid)
        if target is not None:
            ach_id, _, gid = self._record_key(target)
            self._records.remove(target)
            still_exists = any(
                self._record_key(item)[0] == ach_id and self._record_key(item)[2] == gid
                for item in self._records
            )
            if not still_exists:
                self._remove_id_from_index(ach_id, gid)
            if self._persist:
                self._write_json_dict(self._build_disk_payload())
            return True
        if player_id is not None:
            return False
        removed_from_index = False
        candidate_games = [clean_gid] if clean_gid is not None else list(self._game_index.keys())
        for gid in candidate_games:
            if self._remove_id_from_index(clean_ach_id, gid):
                removed_from_index = True
        if removed_from_index and self._persist:
            self._write_json_dict(self._build_disk_payload())
        return removed_from_index

    # JSON indeksinden belirli oyun altindaki basarim kimligini kaldirir
    def _remove_id_from_index(self, ach_id: str, gid: str) -> bool:
        if gid not in self._game_index or ach_id not in self._game_index[gid]:
            return False
        self._game_index[gid].remove(ach_id)
        if not self._game_index[gid]:
            del self._game_index[gid]
        return True

    # JSON dosyasindaki oyun -> [basarim_idleri] verisini okur
    def read_game_achievements(
        self, game_id: str | int | None = None
    ) -> dict[str, list[str]] | list[str]:
        index = self._read_json_dict() if self._persist else {
            k: list(v) for k, v in self._game_index.items()
        }
        if game_id is not None:
            clean_game_id = AchievementBase._normalize_id(game_id, "game_id")
            return list(index.get(clean_game_id, []))
        return {gid: list(ids) for gid, ids in index.items()}

    # JSON kok sozlugunu {game_id: [basarim_idleri]} semasina gore dogrular
    def _validate_payload(self, raw: dict) -> dict[str, list[str]]:
        cleaned: dict[str, list[str]] = {}
        for gid, ids in raw.items():
            # Kalici nesne/ilerleme depolama anahtarlarini indeks dogrulamasinda atla
            if gid in ("_records", "_progress"):
                if not isinstance(ids, list):
                    raise ValueError(f"{gid} alani liste olmalidir.")
                continue
            if not isinstance(ids, list):
                raise ValueError("Her game_id degeri basarim ID listesi olmalidir.")
            cleaned[AchievementBase._normalize_id(gid, "game_id")] = [
                AchievementBase._normalize_id(aid, "achievement_id") for aid in ids
            ]
        return cleaned

    # Kimlik degerinin tam olarak 6 haneli rakamsal metin olup olmadigini kontrol eder
    @staticmethod
    def is_six_digit_id(value: str) -> bool:
        return isinstance(value, str) and len(value) == 6 and value.isdigit()

    # Kaydin benzersiz (achievement_id, player_id, game_id) anahtarini uretir
    @staticmethod
    def _record_key(item) -> tuple[str, str, str]:
        return (
            AchievementBase._normalize_id(item.achievement_id, "achievement_id"),
            AchievementBase._normalize_id(item.player_id, "player_id"),
            AchievementBase._normalize_id(item.game_id, "game_id"),
        )
