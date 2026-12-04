from base import AchievementBase


# Hikaye bolumu tamamlandiginda acilan basarim sinifidir
class StoryAchievement(AchievementBase):
    # Hikaye basarimini hedef bolum numarasiyla baslatir
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        target_chapter: int,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.target_chapter = target_chapter

    # Hedeflenen hikaye bolumunu dondurur
    @property
    def target_chapter(self) -> int:
        return self._target_chapter

    # Hedeflenen hikaye bolumunu dogrulayarak atar
    @target_chapter.setter
    def target_chapter(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError("target_chapter pozitif bir tam sayi olmalidir.")
        self._target_chapter = value

    # Verilen bolum sayisina gore acilma kosulunu kontrol eder
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        if isinstance(progress_value, bool) or not isinstance(progress_value, int):
            raise ValueError("progress_value tam sayi olmalidir.")
        return progress_value >= self.target_chapter

    # Hedef bolume ulasmak icin kalan bolum sayisini hesaplar
    def remaining_chapters(self, current_chapter: int) -> int:
        if isinstance(current_chapter, bool) or not isinstance(current_chapter, int):
            raise ValueError("current_chapter tam sayi olmalidir.")
        return max(0, self.target_chapter - current_chapter)

    # Hikaye basarimi icin kisa durum ozeti dondurur
    def get_summary(self) -> str:
        return f"Story #{self.achievement_id} | Ch.{self.target_chapter} | {self.status}"


# Tekrarli aksiyon veya beceri sayacina bagli basarim sinifidir
class SkillAchievement(AchievementBase):
    # Beceri basarimini gerekli eylem adediyle baslatir
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        required_count: int,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.required_count = required_count

    # Gereken eylem sayisini dondurur
    @property
    def required_count(self) -> int:
        return self._required_count

    # Gereken eylem sayisini dogrulayarak atar
    @required_count.setter
    def required_count(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError("required_count pozitif bir tam sayi olmalidir.")
        self._required_count = value

    # Yapilan eylem sayisi hedefe ulastiysa True dondurur
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        if isinstance(progress_value, bool) or not isinstance(progress_value, int):
            raise ValueError("progress_value tam sayi olmalidir.")
        return progress_value >= self.required_count

    # Hedef eylem sayisina kalan adedi dondurur
    def remaining_actions(self, current_count: int) -> int:
        if isinstance(current_count, bool) or not isinstance(current_count, int):
            raise ValueError("current_count tam sayi olmalidir.")
        return max(0, self.required_count - current_count)

    # Beceri basarimi icin kisa durum ozeti dondurur
    def get_summary(self) -> str:
        return f"Skill #{self.achievement_id} | Target:{self.required_count} | {self.status}"
    
# Sosyal etkilesim kosuluyla acilan basarim sinifidir
class SocialAchievement(AchievementBase):
    # Sosyal basarimi gerekli arkadas veya etkilesim sayisiyla olusturur
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        required_friends: int,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.required_friends = required_friends

    # Gerekli arkadas veya etkilesim sayisini dondurur
    @property
    def required_friends(self) -> int:
        return self._required_friends

    # Gerekli arkadas sayisini pozitif tam sayi olarak ayarlar
    @required_friends.setter
    def required_friends(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError("required_friends 1 veya daha buyuk bir tam sayi olmalidir.")
        self._required_friends = value

    # Sosyal etkilesim sayisi hedefe ulastiysa acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        if isinstance(progress_value, bool) or not isinstance(progress_value, int):
            raise ValueError("progress_value tam sayi olmalidir.")
        return progress_value >= self.required_friends

    # Sosyal basarimin ozet bilgisini dondurur
    def get_summary(self) -> str:
        return f"[Social] {self.achievement_id} (Arkadas {self.required_friends}) - {self.status}"


# Gizli kosul saglandiginda acilan basarim sinifidir
class SecretAchievement(AchievementBase):
    # Gizli basarimi hedef tetikleyici kodu ve puan degeriyle olusturur
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        secret_code: str,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.secret_code = secret_code

    # Gizli tetikleyici kodunu dondurur
    @property
    def secret_code(self) -> str:
        return self._secret_code

    # Gizli tetikleyici kodu bos olmayan metin olarak ayarlar
    @secret_code.setter
    def secret_code(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("secret_code bos olmayan bir metin olmalidir.")
        self._secret_code = value.strip()

    # Girilen gizli kod eslesiyorsa acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: str) -> bool:
        if not isinstance(progress_value, str):
            raise ValueError("progress_value metin olmalidir.")
        return progress_value.strip() == self.secret_code

    # Gizli basarimin durumuna gore ozet metnini dondurur
    def get_summary(self) -> str:
        label = "Gizli Basarim" if self.status != "unlocked" else self.achievement_id
        return f"[Secret] {label} - {self.status}"