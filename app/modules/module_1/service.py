from .base import GameBase
from .exceptions import GameValidationError
from .implementations import MultiplayerGame, SinglePlayerGame, VirtualRealityGame
from .repository.repo import Repo


class GameCatalogService:
    # Servis nesnesini belirtilen depo veya yeni bir boş depo ile başlatır
    def __init__(self, repo: Repo = None) -> None:
        if repo is not None and not isinstance(repo, Repo):
            raise GameValidationError("repo", "Depo nesnesi Repo sınıfından türetilmelidir.")
        self._repo = repo if repo is not None else Repo()

    @property
    # Servisin bağlı olduğu depo nesnesini döndürür
    def repo(self) -> Repo:
        return self._repo

    # Hazır bir oyun nesnesini doğrulayıp kataloğa kaydeder
    def register_game(self, game: GameBase) -> GameBase:
        self._repo.add(game)
        return game

    # Yeni bir tek oyunculu oyun oluşturur ve kataloğa ekler
    def create_single_player_game(
        self,
        title: str,
        genre: str,
        min_tier: str,
        chapter_count: int,
        has_offline_save: bool = True,
        status: str = "draft",
    ) -> SinglePlayerGame:
        game = SinglePlayerGame(
            title=title,
            genre=genre,
            min_tier=min_tier,
            chapter_count=chapter_count,
            has_offline_save=has_offline_save,
            status=status,
        )
        self._repo.add(game)
        return game

    # Yeni bir çok oyunculu oyun oluşturur ve kataloğa ekler
    def create_multiplayer_game(
        self,
        title: str,
        genre: str,
        min_tier: str,
        max_players: int,
        team_size: int,
        status: str = "draft",
    ) -> MultiplayerGame:
        game = MultiplayerGame(
            title,
            genre,
            min_tier,
            max_players,
            team_size,
            status=status,
        )
        self._repo.add(game)
        return game

    # Yeni bir sanal gerçeklik oyunu oluşturur ve kataloğa ekler
    def create_vr_game(
        self,
        title: str,
        genre: str,
        min_tier: str,
        required_headset: str,
        status: str = "draft",
    ) -> VirtualRealityGame:
        game = VirtualRealityGame(
            title,
            genre,
            min_tier,
            required_headset,
            status=status,
        )
        self._repo.add(game)
        return game

    # Sözlük verisindeki oyun türüne göre uygun nesneyi üretip kataloğa ekler
    def register_from_dict(self, data: dict) -> GameBase:
        if not isinstance(data, dict):
            raise GameValidationError("data", "Oyun verisi sözlük türünde olmalıdır.")
        type_map = {
            "Single Player": SinglePlayerGame,
            "Multiplayer": MultiplayerGame,
            "Virtual Reality": VirtualRealityGame,
        }
        game_type = data.get("game_type")
        if game_type not in type_map:
            raise GameValidationError("game_type", "Geçerli bir oyun türü belirtilmelidir.")
        game = type_map[game_type].from_dict(data)
        self._repo.add(game)
        return game

    # Verilen kimliğe sahip oyunu getirir
    def get_game(self, game_id: str) -> GameBase:
        return self._repo.get_by_id(game_id)

    # Verilen kimliğe sahip oyunu arar ve yoksa None döndürür
    def find_game(self, game_id: str):
        return self._repo.find_by_id(game_id)

    # Kayıtlı bir oyunun başlık, tür veya yaş etiketi bilgilerini günceller
    def update_game_info(
        self,
        game_id: str,
        title: str = None,
        genre: str = None,
        min_tier: str = None,
    ) -> GameBase:
        if title is None and genre is None and min_tier is None:
            raise GameValidationError("update", "Güncelleme için en az bir alan verilmelidir.")
        game = self._repo.get_by_id(game_id)
        if title is not None:
            game.title = title
        if genre is not None:
            game.genre = genre
        if min_tier is not None:
            game.min_tier = min_tier
        self._repo.update(game)
        return game

    # Oyunu depodan kalıcı olarak siler ve silinen nesneyi döndürür
    def delete_game(self, game_id: str) -> GameBase:
        return self._repo.delete(game_id)

    # Belirtilen oyunun durumunu yayında olarak günceller
    def publish_game(self, game_id: str) -> GameBase:
        return self.change_game_status(game_id, "published")

    # Belirtilen oyunu bakım durumuna alır
    def put_game_in_maintenance(self, game_id: str) -> GameBase:
        return self.change_game_status(game_id, "maintenance")

    # Belirtilen oyunu katalogdan kaldırılmış durumuna geçirir
    def mark_game_removed(self, game_id: str) -> GameBase:
        return self.change_game_status(game_id, "removed")

    # Oyunun yayın durumunu geçiş kurallarına uygun şekilde değiştirir
    def change_game_status(self, game_id: str, new_status: str) -> GameBase:
        game = self._repo.get_by_id(game_id)
        game.change_status(new_status)
        self._repo.update(game)
        return game

    # Taslak durumundaki tüm oyunları toplu olarak yayına alır
    def bulk_publish_drafts(self) -> list:
        published_games = []
        for game in self._repo.filter_by_status("draft"):
            game.change_status("published")
            self._repo.update(game)
            published_games.append(game)
        return published_games

    # Yayındaki bir oyunun oynanma sayısını artırır ve güncel sayıyı döndürür
    def record_game_play(self, game_id: str, count: int = 1) -> int:
        game = self._repo.get_by_id(game_id)
        game.increment_play_count(count)
        self._repo.update(game)
        return game.play_count

    # Oyunun belirtilen kullanıcı yaşı için oturum başlatmaya uygunluğunu denetler
    def check_session_eligibility(self, game_id: str, user_age: int) -> dict:
        if isinstance(user_age, bool) or not isinstance(user_age, int) or user_age < 0:
            raise GameValidationError("user_age", "Kullanıcı yaşı negatif olmayan tam sayı olmalıdır.")
        game = self._repo.get_by_id(game_id)
        requirements = game.get_system_requirements()
        if not game.is_playable():
            return {
                "eligible": False,
                "game_id": game.game_id,
                "reason": f"Oyun şu an oynanabilir durumda değil (Durum: {game.status}).",
                "requirements": requirements,
            }
        if not game.is_accessible_for_age(user_age):
            return {
                "eligible": False,
                "game_id": game.game_id,
                "reason": f"Kullanıcı yaşı ({user_age}) oyunun yaş sınırını ({game.min_tier}) karşılamıyor.",
                "requirements": requirements,
            }
        return {
            "eligible": True,
            "game_id": game.game_id,
            "reason": "Oyun oturum başlatmaya uygun.",
            "requirements": requirements,
        }

    # Tek oyunculu bir oyunda verilen hikâye bölüm numarasının geçerliliğini doğrular
    def validate_story_chapter(self, game_id: str, chapter_no: int) -> bool:
        game = self._repo.get_by_id(game_id)
        if not isinstance(game, SinglePlayerGame):
            raise GameValidationError("game_id", "Bölüm doğrulaması yalnızca tek oyunculu oyunlar için yapılabilir.")
        return game.is_valid_chapter(chapter_no)

    # Belirtilen oyunun sistem gereksinimlerini sözlük olarak döndürür
    def get_game_requirements(self, game_id: str) -> dict:
        game = self._repo.get_by_id(game_id)
        return game.get_system_requirements()

    # Katalogdaki tüm oyunları listeler
    def list_all_games(self) -> list:
        return self._repo.get_all()

    # Şu an oynanabilir durumdaki tüm oyunları listeler
    def list_playable_games(self) -> list:
        return self._repo.get_playable_games()

    # Belirtilen oyun türüne ait oyunları listeler
    def list_by_genre(self, genre: str) -> list:
        return self._repo.filter_by_genre(genre)

    # Belirtilen yayın durumundaki oyunları listeler
    def list_by_status(self, status: str) -> list:
        return self._repo.filter_by_status(status)

    # Belirtilen kategorideki oyunları listeler
    def list_by_game_type(self, game_type: str) -> list:
        return self._repo.filter_by_game_type(game_type)

    # Belirtilen yaş etiketine sahip oyunları listeler
    def list_by_tier(self, min_tier: str) -> list:
        return self._repo.filter_by_tier(min_tier)

    # Verilen kullanıcı yaşına uygun olan tüm oyunları listeler
    def list_accessible_for_age(self, user_age: int) -> list:
        return self._repo.filter_accessible_for_age(user_age)

    # Oyun başlığında anahtar kelime araması yapar
    def search_games(self, keyword: str) -> list:
        return self._repo.search_by_title(keyword)

    # En çok oynanan oyunları azalan sırada döndürür
    def get_most_played_games(self, limit: int = 5) -> list:
        return self._repo.get_most_played(limit)

    # Birden fazla filtre kriterini birleştirerek katalogda sorgulama yapar
    def filter_games(
        self,
        genre: str = None,
        status: str = None,
        game_type: str = None,
        min_tier: str = None,
        user_age: int = None,
        only_playable: bool = False,
    ) -> list:
        if not isinstance(only_playable, bool):
            raise GameValidationError("only_playable", "Yalnızca oynanabilir filtresi True veya False olmalıdır.")
        games = self._repo.get_all()
        if genre is not None:
            if not isinstance(genre, str) or not genre.strip():
                raise GameValidationError("genre", "Tür filtresi boş olmayan metin olmalıdır.")
            cleaned_genre = genre.strip().lower()
            games = [g for g in games if g.genre.lower() == cleaned_genre]
        if status is not None:
            valid_status = GameBase.validate_status_name(status)
            games = [g for g in games if g.status == valid_status]
        if game_type is not None:
            if not isinstance(game_type, str) or not game_type.strip():
                raise GameValidationError("game_type", "Oyun kategorisi filtresi boş olmayan metin olmalıdır.")
            cleaned_type = game_type.strip().lower()
            games = [g for g in games if g.get_game_type().lower() == cleaned_type]
        if min_tier is not None:
            valid_tier = GameBase.validate_tier_name(min_tier)
            games = [g for g in games if g.min_tier == valid_tier]
        if user_age is not None:
            if isinstance(user_age, bool) or not isinstance(user_age, int) or user_age < 0:
                raise GameValidationError("user_age", "Kullanıcı yaşı negatif olmayan tam sayı olmalıdır.")
            games = [g for g in games if g.is_accessible_for_age(user_age)]
        if only_playable:
            games = [g for g in games if g.is_playable()]
        return games

    # Katalogdaki oyunların türlere göre sayısal dağılımını hesaplar
    def get_genre_distribution(self) -> dict:
        distribution = {}
        for game in self._repo.get_all():
            distribution[game.genre] = distribution.get(game.genre, 0) + 1
        return distribution

    # Katalogdaki oyunların yayın durumlarına göre sayısal dağılımını hesaplar
    def get_status_distribution(self) -> dict:
        distribution = {}
        for game in self._repo.get_all():
            distribution[game.status] = distribution.get(game.status, 0) + 1
        return distribution

    # Katalogdaki oyunların oyun kategorilerine göre sayısal dağılımını hesaplar
    def get_type_distribution(self) -> dict:
        distribution = {}
        for game in self._repo.get_all():
            game_type = game.get_game_type()
            distribution[game_type] = distribution.get(game_type, 0) + 1
        return distribution

    # Katalogdaki oyun sayıları, oynanma toplamı ve dağılımları özetler
    def get_catalog_summary(self) -> dict:
        all_games = self._repo.get_all()
        total_plays = sum(game.play_count for game in all_games)
        return {
            "total_games": len(all_games),
            "playable_games": len(self._repo.get_playable_games()),
            "total_plays": total_plays,
            "by_status": self.get_status_distribution(),
            "by_type": self.get_type_distribution(),
            "by_genre": self.get_genre_distribution(),
        }

    # Mevcut kataloğu belirtilen veya varsayılan JSON dosyasına dışa aktarır
    def export_catalog(self, file_path: str = None) -> None:
        self._repo.save_to_json(file_path)

    # Belirtilen veya varsayılan JSON dosyasından oyunları kataloğa içe aktarır
    def import_catalog(self, file_path: str = None) -> int:
        return self._repo.load_from_json(file_path)