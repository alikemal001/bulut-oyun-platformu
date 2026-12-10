import json
import os
import random
from ..exceptions import DuplicateGameError, GameNotFoundError, GameValidationError


class Repo:
    oyunlar = {}
    DEFAULT_JSON_PATH = os.path.join(os.path.dirname(__file__), "games.json")

    # Depo nesnesini boş oyun koleksiyonu ve varsayılan JSON dosya yolu ile başlatır
    def __init__(self, json_path: str = None, persist: bool = False) -> None:
        self._games = {}
        self._json_path = self._validate_path(json_path) if json_path is not None else self.DEFAULT_JSON_PATH
        self._persist = bool(persist)
        if self._persist and os.path.exists(self._json_path) and os.path.getsize(self._json_path) > 0:
            self.load_from_json(self._json_path)

    @property
    # Depolama için kullanılan JSON dosya yolunu döndürür
    def json_path(self) -> str:
        return self._json_path

    @classmethod
    # Daha önce kullanılmamış 6 haneli benzersiz oyun kimliği üretir
    def id_uretme(cls) -> str:
        while True:
            yeni_id = str(random.randint(100000, 999999))
            if yeni_id not in cls.oyunlar:
                return yeni_id

    @classmethod
    # Üretilen oyun kimliğini ve oyun adını ortak sözlüğe kaydeder
    def id_kaydetme(cls, isim: str, game_id: str) -> None:
        cls.oyunlar[game_id] = isim

    @classmethod
    # Verilen oyun kimliğini ortak ID sözlüğünden siler
    def id_silme(cls, game_id: str) -> None:
        cls.oyunlar.pop(game_id, None)

    @classmethod
    # Ortak ID sözlüğünden verilen kimliğe ait oyun adını döndürür
    def id_ile_isim_getir(cls, game_id: str) -> str:
        if game_id not in cls.oyunlar:
            raise GameNotFoundError(game_id)
        return cls.oyunlar[game_id]

    # Yeni bir oyun nesnesini doğrulayıp depoya ekler
    def add(self, game) -> None:
        from ..base import GameBase

        if not isinstance(game, GameBase):
            raise GameValidationError("game", "Eklenen nesne GameBase türünden olmalıdır.")
        if game.game_id in self._games:
            raise DuplicateGameError(game.game_id)
        self._games[game.game_id] = game
        self.id_kaydetme(game.title, game.game_id)
        if self._persist:
            self.save_to_json(self._json_path)

    # Depoda kayıtlı bir oyun nesnesini günceller
    def update(self, game) -> None:
        from ..base import GameBase

        if not isinstance(game, GameBase):
            raise GameValidationError("game", "Güncellenecek nesne GameBase türünden olmalıdır.")
        if game.game_id not in self._games:
            raise GameNotFoundError(game.game_id)
        self._games[game.game_id] = game
        self.id_kaydetme(game.title, game.game_id)
        if self._persist:
            self.save_to_json(self._json_path)

    # Verilen kimliğe sahip oyunu depodan siler ve silinen nesneyi döndürür
    def delete(self, game_id: str):
        cleaned_id = self._validate_id(game_id)
        if cleaned_id not in self._games:
            raise GameNotFoundError(cleaned_id)
        removed_game = self._games.pop(cleaned_id)
        self.id_silme(cleaned_id)
        if self._persist:
            self.save_to_json(self._json_path)
        return removed_game

    # Verilen kimliğe sahip oyunu döndürür veya yoksa hata fırlatır
    def get_by_id(self, game_id: str):
        cleaned_id = self._validate_id(game_id)
        if cleaned_id not in self._games:
            raise GameNotFoundError(cleaned_id)
        return self._games[cleaned_id]

    # Verilen kimliğe sahip oyunu arar ve bulunamazsa None döndürür
    def find_by_id(self, game_id: str):
        cleaned_id = self._validate_id(game_id)
        return self._games.get(cleaned_id)

    # Verilen kimliğin depoda kayıtlı olup olmadığını kontrol eder
    def exists(self, game_id: str) -> bool:
        if not isinstance(game_id, str):
            return False
        return game_id.strip() in self._games

    # Depodaki tüm oyun nesnelerini liste olarak döndürür
    def get_all(self) -> list:
        return list(self._games.values())

    # Depodaki toplam oyun sayısını döndürür
    def count(self) -> int:
        return len(self._games)

    # Depodaki tüm oyun kayıtlarını ve ilgili ID eşleşmelerini temizler
    def clear(self) -> None:
        for game_id in list(self._games.keys()):
            self.id_silme(game_id)
        self._games.clear()
        if self._persist:
            self.save_to_json(self._json_path)

    # Belirtilen oyun türüne göre büyük küçük harf duyarsız filtreleme yapar
    def filter_by_genre(self, genre: str) -> list:
        cleaned = self._validate_keyword(genre, "genre")
        return [game for game in self._games.values() if game.genre.lower() == cleaned]

    # Belirtilen yayın durumuna sahip oyunları filtreler
    def filter_by_status(self, status: str) -> list:
        from ..base import GameBase

        valid_status = GameBase.validate_status_name(status)
        return [game for game in self._games.values() if game.status == valid_status]

    # Belirtilen oyun kategorisine göre oyunları filtreler
    def filter_by_game_type(self, game_type: str) -> list:
        cleaned = self._validate_keyword(game_type, "game_type")
        return [game for game in self._games.values() if game.get_game_type().lower() == cleaned]

    # Belirtilen minimum yaş etiketine sahip oyunları filtreler
    def filter_by_tier(self, min_tier: str) -> list:
        from ..base import GameBase

        valid_tier = GameBase.validate_tier_name(min_tier)
        return [game for game in self._games.values() if game.min_tier == valid_tier]

    # Verilen kullanıcı yaşına uygun olan tüm oyunları listeler
    def filter_accessible_for_age(self, user_age: int) -> list:
        if isinstance(user_age, bool) or not isinstance(user_age, int) or user_age < 0:
            raise GameValidationError("user_age", "Kullanıcı yaşı negatif olmayan tam sayı olmalıdır.")
        return [game for game in self._games.values() if game.is_accessible_for_age(user_age)]

    # Şu an yayında ve oynanabilir durumda olan oyunları döndürür
    def get_playable_games(self) -> list:
        return [game for game in self._games.values() if game.is_playable()]

    # Oyun başlığında verilen kelimeyi içeren kayıtları arar
    def search_by_title(self, keyword: str) -> list:
        cleaned = self._validate_keyword(keyword, "keyword")
        return [game for game in self._games.values() if cleaned in game.title.lower()]

    # Oynanma sayısına göre en çok oynanan oyunları azalan sırada döndürür
    def get_most_played(self, limit: int = 5) -> list:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise GameValidationError("limit", "Limit en az 1 olan tam sayı olmalıdır.")
        sorted_games = sorted(self._games.values(), key=lambda game: game.play_count, reverse=True)
        return sorted_games[:limit]

    # Depodaki tüm oyunları belirtilen veya varsayılan JSON dosyasına kaydeder
    def save_to_json(self, file_path: str = None) -> None:
        cleaned_path = self._validate_path(file_path) if file_path is not None else self._json_path
        parent_dir = os.path.dirname(cleaned_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        serialized = [game.to_dict() for game in self._games.values()]
        with open(cleaned_path, "w", encoding="utf-8") as file:
            json.dump(serialized, file, ensure_ascii=False, indent=4)

    # Belirtilen veya varsayılan JSON dosyasındaki oyun kayıtlarını okuyup depoya yükler
    def load_from_json(self, file_path: str = None) -> int:
        from ..implementations import MultiplayerGame, SinglePlayerGame, VirtualRealityGame

        cleaned_path = self._validate_path(file_path) if file_path is not None else self._json_path
        if not os.path.exists(cleaned_path):
            raise GameValidationError("file_path", "Belirtilen JSON dosyası bulunamadı.")
        if os.path.getsize(cleaned_path) == 0:
            return 0
        with open(cleaned_path, "r", encoding="utf-8") as file:
            raw_data = json.load(file)
        if not isinstance(raw_data, list):
            raise GameValidationError("data", "JSON dosyası oyun listesi içermelidir.")
        type_map = {
            "Single Player": SinglePlayerGame,
            "Multiplayer": MultiplayerGame,
            "Virtual Reality": VirtualRealityGame,
        }
        loaded_count = 0
        for item in raw_data:
            if not isinstance(item, dict) or item.get("game_type") not in type_map:
                raise GameValidationError("game_type", "Geçersiz veya eksik oyun türü verisi.")
            game_cls = type_map[item["game_type"]]
            game = game_cls.from_dict(item)
            saved_id = item.get("game_id")
            if isinstance(saved_id, str) and saved_id.strip():
                temp_id = game.game_id
                self.id_silme(temp_id)
                game.game_id = saved_id.strip()
                self.id_kaydetme(game.title, game.game_id)
            if game.game_id in self._games:
                raise DuplicateGameError(game.game_id)
            self._games[game.game_id] = game
            loaded_count += 1
        return loaded_count

    @staticmethod
    # Oyun kimliğinin boş olmayan metin olduğunu doğrular
    def _validate_id(game_id: str) -> str:
        if not isinstance(game_id, str) or not game_id.strip():
            raise GameValidationError("game_id", "Oyun kimliği boş olmayan metin olmalıdır.")
        return game_id.strip()

    @staticmethod
    # Arama veya filtreleme anahtar kelimesini doğrulayıp küçük harfe çevirir
    def _validate_keyword(value: str, field_name: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise GameValidationError(field_name, "Arama değeri boş olmayan metin olmalıdır.")
        return value.strip().lower()

    @staticmethod
    # Dosya yolunun boş olmayan metin olduğunu doğrular
    def _validate_path(file_path: str) -> str:
        if not isinstance(file_path, str) or not file_path.strip():
            raise GameValidationError("file_path", "Dosya yolu boş olmayan metin olmalıdır.")
        return file_path.strip()

    # Depodaki oyun sayısını len() fonksiyonu ile döndürür
    def __len__(self) -> int:
        return len(self._games)

    # Belirli bir oyun kimliğinin depoda olup olmadığını in operatörüyle kontrol eder
    def __contains__(self, game_id: object) -> bool:
        return isinstance(game_id, str) and game_id.strip() in self._games

    # Depodaki oyun nesneleri üzerinde döngü kurulabilmesini sağlar
    def __iter__(self):
        return iter(self._games.values())