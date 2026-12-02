from base import AchievementBase


# Hikaye ilerlemesine gore acilan basarim sinifidir
class StoryAchievement(AchievementBase):
    # Hikaye basarimini hedef bolum veya asama degeriyle olusturur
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

    # Hedef bolum degerini dondurur
    @property
    def target_chapter(self) -> int:
        return self._target_chapter

    # Hedef bolum numarasini pozitif tam sayi olarak ayarlar
    @target_chapter.setter
    def target_chapter(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError("target_chapter 1 veya daha buyuk bir tam sayi olmalidir.")
        self._target_chapter = value

    # Mevcut ilerleme degeri hedef bolume ulactiysa acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        if isinstance(progress_value, bool) or not isinstance(progress_value, int):
            raise ValueError("progress_value tam sayi olmalidir.")
        return progress_value >= self.target_chapter

    # Hikaye basariminin ozet bilgisini dondurur
    def get_summary(self) -> str:
        return f"[Story] {self.achievement_id} (Bolum {self.target_chapter}) - {self.status}"


# Beceri veya eylem sayacina gore acilan basarim sinifidir
class SkillAchievement(AchievementBase):
    # Beceri basarimini hedef eylem sayisiyla olusturur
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

    # Gerekli eylem sayisini dondurur
    @property
    def required_count(self) -> int:
        return self._required_count

    # Gerekli eylem sayisini pozitif tam sayi olarak ayarlar
    @required_count.setter
    def required_count(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError("required_count 1 veya daha buyuk bir tam sayi olmalidir.")
        self._required_count = value

    # Ilerleme degeri gerekli sayiya ulastiysa acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        if isinstance(progress_value, bool) or not isinstance(progress_value, int):
            raise ValueError("progress_value tam sayi olmalidir.")
        return progress_value >= self.required_count

    # Beceri basariminin ozet bilgisini dondurur
    def get_summary(self) -> str:
        return f"[Skill] {self.achievement_id} (Hedef {self.required_count}) - {self.status}"