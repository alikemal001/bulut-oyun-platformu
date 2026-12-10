from .exceptions import GameNotFoundError, GameNotPlayableError, GameValidationError
from .repository.repo import Repo
from .service import GameCatalogService


class Module1Gateway:
    # Diğer modüller için katalog servisi üzerinden ortak erişim noktası başlatır
    def __init__(self, service: GameCatalogService = None) -> None:
        if service is not None and not isinstance(service, GameCatalogService):
            raise GameValidationError("service", "Servis nesnesi GameCatalogService türünden olmalıdır.")
        self._service = service if service is not None else GameCatalogService()

    @property
    # Bağlı katalog servisini döndürür
    def service(self) -> GameCatalogService:
        return self._service

    # Ortak ID sözlüğündeki tüm oyun kimliği ve başlık eşleşmelerini döndürür
    def get_registered_ids(self) -> dict:
        return dict(Repo.oyunlar)

    # Şu an oynanabilir durumda olan oyunların kimlik listesini döndürür
    def get_playable_game_ids(self) -> list:
        return [game.game_id for game in self._service.list_playable_games()]

    # Verilen oyun kimliğinin katalogda kayıtlı olup olmadığını güvenli şekilde kontrol eder
    def game_exists(self, game_id: str) -> bool:
        try:
            return self._service.find_game(game_id) is not None
        except GameValidationError:
            return False

    # Diğer modüllerin salt okunur kullanması için oyun bilgilerini sözlük olarak döndürür
    def get_game_snapshot(self, game_id: str) -> dict:
        game = self._service.get_game(game_id)
        return game.to_dict()

    # Modül 2 için oturum başlatma uygunluğunu hata fırlatmadan standart yanıtla kontrol eder
    def can_start_session(self, game_id: str, user_age: int) -> dict:
        try:
            return self._service.check_session_eligibility(game_id, user_age)
        except (GameNotFoundError, GameValidationError) as exc:
            return {
                "eligible": False,
                "game_id": game_id,
                "reason": str(exc),
                "requirements": {},
            }

    # Modül 2 oturum başlattığında oyunun oynanma sayacını güvenli şekilde artırır
    def notify_session_started(self, game_id: str) -> dict:
        try:
            play_count = self._service.record_game_play(game_id, 1)
            return {
                "recorded": True,
                "game_id": game_id,
                "play_count": play_count,
                "reason": "Oturum başlangıcı kaydedildi.",
            }
        except (GameNotFoundError, GameNotPlayableError, GameValidationError) as exc:
            return {
                "recorded": False,
                "game_id": game_id,
                "play_count": 0,
                "reason": str(exc),
            }

    # Modül 2 için oyunun bulut yayın gereksinimlerini döndürür
    def get_stream_requirements(self, game_id: str) -> dict:
        return self._service.get_game_requirements(game_id)

    # Modül 4 için oyunun ve isteğe bağlı hikâye bölümünün başarım açısından geçerliliğini doğrular
    def verify_achievement_context(self, game_id: str, chapter_no: int = None) -> dict:
        try:
            game = self._service.get_game(game_id)
        except (GameNotFoundError, GameValidationError) as exc:
            return {
                "valid": False,
                "game_id": game_id,
                "game_type": None,
                "reason": str(exc),
            }

        if chapter_no is None:
            return {
                "valid": True,
                "game_id": game.game_id,
                "game_type": game.get_game_type(),
                "reason": "Oyun başarım kaydı için geçerli.",
            }

        try:
            is_valid_chapter = self._service.validate_story_chapter(game_id, chapter_no)
        except GameValidationError as exc:
            return {
                "valid": False,
                "game_id": game.game_id,
                "game_type": game.get_game_type(),
                "reason": str(exc),
            }

        return {
            "valid": is_valid_chapter,
            "game_id": game.game_id,
            "game_type": game.get_game_type(),
            "reason": "Bölüm başarım kaydı için geçerli." if is_valid_chapter else "Geçersiz bölüm numarası.",
        }