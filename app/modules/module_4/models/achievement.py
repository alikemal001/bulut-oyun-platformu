from app.modules.module_4.models.base import AchievementBase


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
        self._target_chapter = self._require_int(value, "target_chapter", min_value=1)

    # Verilen bolum sayisina gore acilma kosulunu kontrol eder
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        return self._meets_int_threshold(progress_value, self.target_chapter)

    # Hedef bolume ulasmak icin kalan bolum sayisini hesaplar
    def remaining_chapters(self, current_chapter: int) -> int:
        return self._remaining_to_target(current_chapter, self.target_chapter, "current_chapter")

    # Hikaye basarimi icin kisa durum ozeti dondurur
    def get_summary(self) -> str:
        return f"Story #{self.achievement_id} | Ch.{self.target_chapter} | {self.status}"

    # Hikaye basarimini sozluk yapisina cevirir
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["target_chapter"] = self._target_chapter
        return data

    # Sozluk verisinden StoryAchievement nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "StoryAchievement":
        fields = cls._base_fields_from_dict(data)
        return cls(**fields, target_chapter=data["target_chapter"])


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
        self._required_count = self._require_int(value, "required_count", min_value=1)

    # Yapilan eylem sayisi hedefe ulastiysa True dondurur
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        return self._meets_int_threshold(progress_value, self.required_count)

    # Hedef eylem sayisina kalan adedi dondurur
    def remaining_actions(self, current_count: int) -> int:
        return self._remaining_to_target(current_count, self.required_count, "current_count")

    # Beceri basarimi icin kisa durum ozeti dondurur
    def get_summary(self) -> str:
        return f"Skill #{self.achievement_id} | Target:{self.required_count} | {self.status}"

    # Beceri basarimini sozluk yapisina cevirir
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["required_count"] = self._required_count
        return data

    # Sozluk verisinden SkillAchievement nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "SkillAchievement":
        fields = cls._base_fields_from_dict(data)
        return cls(**fields, required_count=data["required_count"])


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
        self._required_friends = self._require_int(value, "required_friends", min_value=1)

    # Sosyal etkilesim sayisi hedefe ulastiysa acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        return self._meets_int_threshold(progress_value, self.required_friends)

    # Sosyal basarimin ozet bilgisini dondurur
    def get_summary(self) -> str:
        return f"[Social] {self.achievement_id} (Arkadas {self.required_friends}) - {self.status}"

    # Sosyal basarimi sozluk yapisina cevirir
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["required_friends"] = self._required_friends
        return data

    # Sozluk verisinden SocialAchievement nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "SocialAchievement":
        fields = cls._base_fields_from_dict(data)
        return cls(**fields, required_friends=data["required_friends"])


# Gizli kosul saglandiginda acilan ve acilana kadar basligi gizlenen basarim sinifidir
class SecretAchievement(AchievementBase):
    # Gizli basarimi hedef tetikleyici kodu ve istege bagli baslikla olusturur
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        secret_code: str,
        title: str | None = None,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.secret_code = secret_code
        self.title = title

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

    # Gizli basarim acilana kadar basligi maskeleyerek dondurur
    @property
    def title(self) -> str:
        if self.status != "unlocked":
            return "Gizli Basarim"
        return self._title if self._title is not None else self.achievement_id

    # Gizli basarimin gercek basligini dogrulayarak ayarlar
    @title.setter
    def title(self, value: str | None) -> None:
        if value is None:
            self._title = None
            return
        if not isinstance(value, str) or not value.strip():
            raise ValueError("title bos olmayan bir metin olmalidir.")
        self._title = value.strip()

    # Girilen gizli kod eslesiyorsa acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: str) -> bool:
        if not isinstance(progress_value, str):
            raise ValueError("progress_value metin olmalidir.")
        return progress_value.strip() == self.secret_code

    # Gizli basarimin durumuna gore ozet metnini dondurur
    def get_summary(self) -> str:
        return f"[Secret] {self.title} - {self.status}"

    # Gizli basarimi sozluk yapisina cevirir
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["secret_code"] = self._secret_code
        if self._title is not None:
            data["title"] = self._title
        return data

    # Sozluk verisinden SecretAchievement nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "SecretAchievement":
        fields = cls._base_fields_from_dict(data)
        return cls(**fields, secret_code=data["secret_code"], title=data.get("title"))


# Belirli bir etkinlik doneminde acilan basarim sinifidir
class EventAchievement(AchievementBase):
    # Etkinlik basarimini etkinlik kodu ve hedef skorla baslatir
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        event_code: str,
        required_score: int,
        bonus_multiplier: float = 1.0,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.event_code = event_code
        self.required_score = required_score
        self.bonus_multiplier = bonus_multiplier

    # Etkinlik kodunu dondurur
    @property
    def event_code(self) -> str:
        return self._event_code

    # Etkinlik kodunu bos olmayan metin olarak dogrulayip atar
    @event_code.setter
    def event_code(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("event_code bos olmayan bir metin olmalidir.")
        self._event_code = value.strip()

    # Etkinlik icin gereken skoru dondurur
    @property
    def required_score(self) -> int:
        return self._required_score

    # Etkinlik skoru hedefini pozitif tam sayi olarak ayarlar
    @required_score.setter
    def required_score(self, value: int) -> None:
        self._required_score = self._require_int(value, "required_score", min_value=1)

    # Etkinlik bonus carpanini dondurur
    @property
    def bonus_multiplier(self) -> float:
        return self._bonus_multiplier

    # Etkinlik bonus carpanini pozitif sayi olarak dogrulayip atar
    @bonus_multiplier.setter
    def bonus_multiplier(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError("bonus_multiplier pozitif bir sayi olmalidir.")
        self._bonus_multiplier = float(value)

    # Etkinlikte elde edilen skor hedefe ulastiysa acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        return self._meets_int_threshold(progress_value, self.required_score)

    # Hedef skora kalan puan farkini dondurur
    def remaining_score(self, current_score: int) -> int:
        return self._remaining_to_target(current_score, self.required_score, "current_score")

    # Carpan uygulanmis tahmini etkinlik puanini hesaplar
    def effective_points(self) -> int:
        return int(round(self.points * self.bonus_multiplier))

    # Etkinlik basariminda carpan uygulanmis puani dondurur
    def get_awarded_points(self) -> int:
        return self.effective_points()

    # Etkinlik basariminin ozet bilgisini dondurur
    def get_summary(self) -> str:
        return f"[Event:{self.event_code}] {self.achievement_id} | Req:{self.required_score} | {self.status}"

    # Etkinlik basarimini sozluk yapisina cevirir
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["event_code"] = self._event_code
        data["required_score"] = self._required_score
        data["bonus_multiplier"] = self._bonus_multiplier
        return data

    # Sozluk verisinden EventAchievement nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "EventAchievement":
        fields = cls._base_fields_from_dict(data)
        return cls(
            **fields,
            event_code=data["event_code"],
            required_score=data["required_score"],
            bonus_multiplier=data.get("bonus_multiplier", 1.0),
        )


# Ust uste tamamlanan gun veya seri kosuluyla acilan basarim sinifidir
class StreakAchievement(AchievementBase):
    # Seri basarimini hedef seri adedi ve en yuksek seri kaydiyla baslatir
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        target_streak: int,
        best_streak: int = 0,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.target_streak = target_streak
        self.best_streak = best_streak

    # Hedef seri sayisini dondurur
    @property
    def target_streak(self) -> int:
        return self._target_streak

    # Hedef seri sayisini pozitif tam sayi olarak ayarlar
    @target_streak.setter
    def target_streak(self, value: int) -> None:
        self._target_streak = self._require_int(value, "target_streak", min_value=1)

    # Oyuncunun kaydettigi en uzun seriyi dondurur
    @property
    def best_streak(self) -> int:
        return self._best_streak

    # En uzun seri degerini negatif olmayan tam sayi olarak ayarlar
    @best_streak.setter
    def best_streak(self, value: int) -> None:
        self._best_streak = self._require_int(value, "best_streak", min_value=0)

    # Yeni seri degeri geldiginde en uzun seriyi gunceller
    def update_best_streak(self, streak_value: int) -> int:
        val = self._require_int(streak_value, "streak_value", min_value=0)
        if val > self._best_streak:
            self._best_streak = val
        return self._best_streak

    # Mevcut seri hedefe esit veya buyukse acilma kosulunu dogrular
    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        val = self._require_int(progress_value, "progress_value", min_value=0)
        self.update_best_streak(val)
        return val >= self.target_streak

    # Hedef seriyi tamamlamak icin kalan adimi hesaplar
    def remaining_streak(self, current_streak: int) -> int:
        return self._remaining_to_target(current_streak, self.target_streak, "current_streak")

    # Seri basariminin ozet bilgisini dondurur
    def get_summary(self) -> str:
        return f"[Streak] {self.achievement_id} | {self.target_streak} days (Best:{self.best_streak}) | {self.status}"

    # Seri basarimini sozluk yapisina cevirir
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["target_streak"] = self._target_streak
        data["best_streak"] = self._best_streak
        return data

    # Sozluk verisinden StreakAchievement nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "StreakAchievement":
        fields = cls._base_fields_from_dict(data)
        return cls(
            **fields,
            target_streak=data["target_streak"],
            best_streak=data.get("best_streak", 0),
        )


# Belirli ogelerin toplanmasiyla acilan koleksiyon basarim sinifidir
class CollectionAchievement(AchievementBase):
    # Koleksiyon basarimini gerekli oge listesiyle olusturur
    def __init__(
        self,
        achievement_id: str,
        player_id: str | int,
        game_id: str | int,
        points: int,
        required_items: list[str],
        collected_items: list[str] | None = None,
        status: str = "locked",
    ) -> None:
        super().__init__(achievement_id, player_id, game_id, points, status)
        self.required_items = required_items
        self._collected_items: list[str] = []
        if collected_items is not None:
            for item in collected_items:
                self.add_collected_item(item)

    # Koleksiyon icin gerekli ogelerin kopyasini dondurur
    @property
    def required_items(self) -> list[str]:
        return list(self._required_items)

    # Gerekli oge listesini bos olmayan benzersiz metinler olarak ayarlar
    @required_items.setter
    def required_items(self, values: list[str]) -> None:
        if not isinstance(values, list) or not values:
            raise ValueError("required_items bos olmayan bir liste olmalidir.")
        cleaned: list[str] = []
        for item in values:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("required_items icindeki her oge bos olmayan metin olmalidir.")
            norm = item.strip()
            if norm not in cleaned:
                cleaned.append(norm)
        self._required_items = cleaned

    # Toplanmis ogelerin kopyasini dondurur
    @property
    def collected_items(self) -> list[str]:
        return list(self._collected_items)

    # Yeni toplanan ogeyi gerekli ogeler icindeyse listeye ekler
    def add_collected_item(self, item_name: str) -> bool:
        if not isinstance(item_name, str) or not item_name.strip():
            raise ValueError("item_name bos olmayan bir metin olmalidir.")
        norm = item_name.strip()
        if norm not in self._required_items:
            return False
        if norm not in self._collected_items:
            self._collected_items.append(norm)
        return True

    # Verilen oge sayisi veya koleksiyon listesi hedefi karsiliyorsa True dondurur
    def evaluate_unlock_condition(self, progress_value: int | list[str]) -> bool:
        if isinstance(progress_value, bool):
            raise ValueError("progress_value gecersiz.")
        if isinstance(progress_value, int):
            return progress_value >= len(self._required_items)
        if isinstance(progress_value, list):
            matched = {
                item.strip()
                for item in progress_value
                if isinstance(item, str) and item.strip() in self._required_items
            }
            return len(matched) >= len(self._required_items)
        raise ValueError("progress_value tam sayi veya liste olmalidir.")

    # Eksik kalan oge sayisini dondurur
    def missing_count(self) -> int:
        return max(0, len(self._required_items) - len(self._collected_items))

    # Koleksiyon basariminin ozet bilgisini dondurur
    def get_summary(self) -> str:
        done = len(self._collected_items)
        total = len(self._required_items)
        return f"[Collection] {self.achievement_id} | {done}/{total} | {self.status}"

    # Koleksiyon basarimini sozluk yapisina cevirir
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["required_items"] = list(self._required_items)
        data["collected_items"] = list(self._collected_items)
        return data

    # Sozluk verisinden CollectionAchievement nesnesi uretir
    @classmethod
    def from_dict(cls, data: dict) -> "CollectionAchievement":
        fields = cls._base_fields_from_dict(data)
        return cls(
            **fields,
            required_items=data["required_items"],
            collected_items=data.get("collected_items"),
        )
