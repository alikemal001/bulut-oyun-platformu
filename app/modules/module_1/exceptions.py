class CatalogError(Exception):
    #Temel katalog hatasını mesajla başlatır
    def __init__(self,message: str):
        super().__init__(message)
        self.message = message

class GameValidationError(CatalogError):
    # Hatalı alan adı ve açıklama ile doğrulama hatası oluşturur
    def __init__(self, field: str, message: str):
        self.field = field
        super().__init__(f"Geçersiz '{field}' değeri: {message}")

class GameNotFoundError(CatalogError):
    # Bulunamayan oyun kimliğiyle hata oluşturur
    def __init__(self, game_id: str):
        self.game_id = game_id
        super().__init__(f"'{game_id}' kimliğine sahip oyun bulunamadı.")

class DuplicateGameError(CatalogError):
    # Çakışan oyun kimliğiyle hata oluşturur
    def __init__(self, game_id: str):
        self.game_id = game_id
        super().__init__(f"'{game_id}' kimliğine sahip oyun zaten mevcut.")

class InvalidStatusTransitionError(CatalogError):
    # Mevcut ve hedef durum bilgisiyle geçiş hatası oluşturur
    def __init__(self, current_status: str, target_status: str):
        self.current_status = current_status
        self.target_status = target_status
        super().__init__(f"Oyun durumu '{current_status}' durumundan '{target_status}' durumuna geçirilemez.")

class GameNotPlayableError(CatalogError):
    # Oynanamayan oyunun kimliği ve mevcut durumuyla hata oluşturur
    def __init__(self, game_id: str, current_status: str):
        self.game_id = game_id
        self.current_status = current_status
        super().__init__(f"'{game_id}' oyunu şu an '{current_status}' durumunda olduğu için oynanamaz.")
