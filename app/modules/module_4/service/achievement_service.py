from app.modules.module_4.models.achievement import CollectionAchievement, StreakAchievement
from app.modules.module_4.models.base import AchievementBase
from app.modules.module_4.models.progress import AchievementProgress
from app.modules.module_4.repository.game_repository import AchievementRepository
from app.modules.module_4.repository.player_repository import PlayerAchievementRepository


# player_achievements.json'da kayitli olup sablonu bulunmayan kazanimlar icin hafif kayit
class _PersistedUnlockRecord:
    # Kalici kazanim kaydini oyuncu, oyun, basarim ve puan bilgileriyle olusturur
    def __init__(self, achievement_id: str, player_id: str, game_id: str, points: int) -> None:
        self.achievement_id = achievement_id
        self.player_id = player_id
        self.game_id = game_id
        self.points = max(0, int(points))
        self.status = "unlocked"

    # Kaydin acik oldugunu dondurur
    def is_unlocked(self) -> bool:
        return True

    # Kazanilan puani dondurur
    def get_awarded_points(self) -> int:
        return self.points


# Basarim kayitlarina gore oyuncu puan ozetlerini ve liderlik siralamasini uretir
class AchievementLeaderboard:
    # Basarim kayit listesini saklayarak liderlik tablosu olusturur
    def __init__(self, records: list) -> None:
        self.records = list(records)

    # Belirli bir oyuncunun puan ve tamamlanma ozetini hesaplar
    def player_summary(self, player_id: str | int, game_id: str | int | None = None) -> dict:
        clean_player_id = AchievementBase._normalize_id(player_id, "player_id")
        clean_game_id = (
            AchievementBase._normalize_id(game_id, "game_id")
            if game_id is not None
            else None
        )
        filtered = [
            item
            for item in self.records
            if AchievementBase._normalize_id(item.player_id, "player_id") == clean_player_id
            and (
                clean_game_id is None
                or AchievementBase._normalize_id(item.game_id, "game_id") == clean_game_id
            )
        ]
        unlocked_items = [item for item in filtered if self._is_unlocked(item)]
        total_points = sum(self._awarded_points(item) for item in unlocked_items)
        system_templates = [
            item
            for item in self.records
            if AchievementBase._normalize_id(item.player_id, "player_id") == "system"
            and (
                clean_game_id is None
                or AchievementBase._normalize_id(item.game_id, "game_id") == clean_game_id
            )
        ]
        if system_templates:
            unique_keys = {
                (
                    AchievementBase._normalize_id(item.game_id, "game_id"),
                    AchievementBase._normalize_id(item.achievement_id, "achievement_id"),
                )
                for item in (filtered + system_templates)
            }
            total_count = len(unique_keys)
        else:
            total_count = len(filtered)
        unlocked_count = len(unlocked_items)
        completion_pct = round((unlocked_count / total_count) * 100, 1) if total_count else 0.0
        return {
            "player_id": clean_player_id,
            "game_id": clean_game_id,
            "points": total_points,
            "unlocked_count": unlocked_count,
            "total_count": total_count,
            "completion_pct": completion_pct,
        }

    # Oyuncularin puan ve acilan basarim sayisina gore siralamasini dondurur
    def rankings(
        self,
        game_id: str | int | None = None,
        include_players: list[str | int] | None = None,
    ) -> list[dict]:
        clean_game_id = (
            AchievementBase._normalize_id(game_id, "game_id")
            if game_id is not None
            else None
        )
        player_set = {
            AchievementBase._normalize_id(item.player_id, "player_id")
            for item in self.records
            if AchievementBase._normalize_id(item.player_id, "player_id") != "system"
            and (
                clean_game_id is None
                or AchievementBase._normalize_id(item.game_id, "game_id") == clean_game_id
            )
        }
        if include_players:
            for pid in include_players:
                clean_pid = AchievementBase._normalize_id(pid, "player_id")
                if clean_pid != "system":
                    player_set.add(clean_pid)
        players = sorted(player_set)
        board = [self.player_summary(pid, game_id=clean_game_id) for pid in players]
        board.sort(key=lambda entry: (-entry["points"], -entry["unlocked_count"], entry["player_id"]))
        for rank, entry in enumerate(board, start=1):
            entry["rank"] = rank
        return board

    # Liderlik tablosundaki en yuksek puanli oyuncuyu dondurur
    def top_player(self, game_id: str | int | None = None) -> dict | None:
        board = self.rankings(game_id=game_id)
        return board[0] if board else None

    # Liderlik tablosundaki ilk N oyuncuyu (varsayilan ilk 3) dondurur
    def top_players(
        self,
        limit: int = 3,
        game_id: str | int | None = None,
        include_players: list[str | int] | None = None,
    ) -> list[dict]:
        clean_limit = AchievementBase._require_int(limit, "limit", min_value=1)
        return self.rankings(game_id=game_id, include_players=include_players)[:clean_limit]

    # Belirli bir oyun icin toplam basarim ve puan istatistigi dondurur
    def game_stats(self, game_id: str | int) -> dict:
        clean_game_id = AchievementBase._normalize_id(game_id, "game_id")
        game_items = [
            item
            for item in self.records
            if AchievementBase._normalize_id(item.game_id, "game_id") == clean_game_id
        ]
        unlocked_items = [item for item in game_items if self._is_unlocked(item)]
        return {
            "game_id": clean_game_id,
            "total_records": len(game_items),
            "unlocked_records": len(unlocked_items),
            "total_points": sum(self._awarded_points(item) for item in unlocked_items),
        }

    # Verilen sira numarasina gore oyuncu kaydini dondurur
    def by_rank(self, rank: int, game_id: str | int | None = None) -> dict | None:
        clean_rank = AchievementBase._require_int(rank, "rank", min_value=1)
        for entry in self.rankings(game_id=game_id):
            if entry["rank"] == clean_rank:
                return entry
        return None

    # Verilen repository kayitlarindan liderlik tablosu nesnesi uretir
    @classmethod
    def from_repository(cls, repository: AchievementRepository) -> "AchievementLeaderboard":
        return cls(repository.get_all())

    # Hem AchievementBase hem AchievementProgress icin kilit durumunu kontrol eder
    @staticmethod
    def _is_unlocked(item) -> bool:
        if hasattr(item, "is_unlocked") and callable(item.is_unlocked):
            return bool(item.is_unlocked())
        if hasattr(item, "status"):
            return getattr(item, "status", None) == "unlocked"
        return bool(getattr(item, "unlocked", False))

    # Basarimin kazandirdigi puani polimorfik olarak dondurur
    @staticmethod
    def _awarded_points(item) -> int:
        if hasattr(item, "get_awarded_points") and callable(item.get_awarded_points):
            return int(item.get_awarded_points())
        return int(getattr(item, "points", 0))


# Basarim tanimlama, acma, geri alma, puan hesabi ve oturum entegrasyonunu yonetir
class AchievementService:
    # Oyun basarim ve oyuncu basarim depolarini baglayarak servisi baslatir
    def __init__(
        self,
        game_repository: AchievementRepository,
        player_repository: PlayerAchievementRepository,
    ) -> None:
        if not isinstance(game_repository, AchievementRepository):
            raise TypeError("Gecerli bir AchievementRepository nesnesi bekleniyor.")
        if not isinstance(player_repository, PlayerAchievementRepository):
            raise TypeError("Gecerli bir PlayerAchievementRepository nesnesi bekleniyor.")
        self._game_repo = game_repository
        self._player_repo = player_repository
        self._sync_from_player_repo()

    # player_achievements.json icindeki kazanimlari oyun deposundaki kayitlarla senkronize eder
    def _sync_from_player_repo(self) -> list:
        for item in self._game_repo.get_all():
            if self._player_repo.has_unlocked(item.player_id, item.game_id, item.achievement_id):
                item.status = "unlocked"

        sentez_kayitlar: list = []
        progress_keys = {
            (
                AchievementBase._normalize_id(p.achievement_id, "achievement_id"),
                AchievementBase._normalize_id(p.player_id, "player_id"),
                AchievementBase._normalize_id(p.game_id, "game_id"),
            )
            for p in self._game_repo.progress_records
        }

        for pid, games in self._player_repo.read_all().items():
            for gid, ach_ids in games.items():
                detaylar = self._player_repo.get_player_achievement_details(pid, game_id=gid)
                for aid in ach_ids:
                    mevcut = self._game_repo.get_by_id(aid, player_id=pid, game_id=gid)
                    if mevcut is not None:
                        mevcut.status = "unlocked"
                        continue
                    if (aid, pid, gid) in progress_keys:
                        continue
                    sablon = self._game_repo.get_by_id(
                        aid, player_id="system", game_id=gid
                    ) or self._game_repo.get_by_id(aid, game_id=gid)
                    if sablon is not None and isinstance(sablon, AchievementBase):
                        sablon_veri = sablon.to_dict()
                        sablon_veri["player_id"] = pid
                        sablon_veri["status"] = "unlocked"
                        if "collected_items" in sablon_veri:
                            sablon_veri["collected_items"] = list(sablon_veri.get("required_items", []))
                        if "best_streak" in sablon_veri:
                            sablon_veri["best_streak"] = sablon_veri.get("target_streak", 0)
                        klon = type(sablon).from_dict(sablon_veri)
                        self._game_repo.add(klon)
                        continue
                    detay = detaylar.get(aid, {})
                    puan = detay.get("points", 0)
                    sentez_kayitlar.append(_PersistedUnlockRecord(aid, pid, gid, puan))
        return sentez_kayitlar

    # Benzersiz 6 haneli ID ile yeni basarim tanimlar ve 1. JSON'a kaydeder
    def define_achievement(
        self,
        achievement_cls: type[AchievementBase],
        player_id: str | int,
        game_id: str | int,
        points: int,
        **kwargs,
    ) -> AchievementBase:
        return self._game_repo.create_achievement(
            achievement_cls=achievement_cls,
            player_id=player_id,
            game_id=game_id,
            points=points,
            **kwargs,
        )

    # Kosul saglandiginda basarimi acar ve 2. JSON'a kaydeder; baska oyuncunun onceden olusturdugu oyun basarimini da klonlayip acabilir
    def unlock_achievement(
        self,
        achievement_id: str,
        progress_value: int | str | list[str],
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ) -> bool:
        item = self._game_repo.get_by_id(
            achievement_id, player_id=player_id, game_id=game_id
        )
        # Bu oyuncu icin ayri kayit yoksa oyuna tanimli ortak basarim sablonunu bulup bu oyuncu icin klonla
        klonlandi = False
        if item is None and player_id is not None:
            sablon = self._game_repo.get_by_id(
                achievement_id, player_id="system", game_id=game_id
            ) or self._game_repo.get_by_id(achievement_id, game_id=game_id)
            if sablon is not None and isinstance(sablon, AchievementBase):
                if self._player_repo.has_unlocked(player_id, sablon.game_id, sablon.achievement_id):
                    raise ValueError("Ayni basarim ikinci kez acilamaz.")
                sablon_veri = sablon.to_dict()
                sablon_veri["player_id"] = AchievementBase._normalize_id(player_id, "player_id")
                sablon_veri["status"] = "locked"
                if "collected_items" in sablon_veri:
                    sablon_veri["collected_items"] = []
                if "best_streak" in sablon_veri:
                    sablon_veri["best_streak"] = 0
                item = type(sablon).from_dict(sablon_veri)
                klonlandi = True

        if item is None or not hasattr(item, "evaluate_unlock_condition"):
            return False
        if getattr(item, "status", None) == "unlocked" or self._player_repo.has_unlocked(
            item.player_id, item.game_id, item.achievement_id
        ):
            raise ValueError("Ayni basarim ikinci kez acilamaz.")
        if getattr(item, "status", None) == "revoked":
            raise ValueError("Geri alinmis basarim dogrudan acilamaz.")

        # Koleksiyon ve seri basarimlarinda kismi ilerlemeyi de koruyup kaydet
        kismi_guncellendi = False
        if isinstance(item, CollectionAchievement) and isinstance(progress_value, list):
            for oge in progress_value:
                if isinstance(oge, str) and oge.strip() and item.add_collected_item(oge):
                    kismi_guncellendi = True
            kosul_saglandi = item.evaluate_unlock_condition(item.collected_items)
        else:
            onceki_seri = item.best_streak if isinstance(item, StreakAchievement) else None
            kosul_saglandi = item.evaluate_unlock_condition(progress_value)
            if isinstance(item, StreakAchievement) and item.best_streak != onceki_seri:
                kismi_guncellendi = True
            if (
                kosul_saglandi
                and isinstance(item, CollectionAchievement)
                and isinstance(progress_value, int)
            ):
                for req in item.required_items:
                    item.add_collected_item(req)

        if not kosul_saglandi:
            if kismi_guncellendi:
                if item.status == "locked":
                    item.mark_in_progress()
                if klonlandi:
                    self._game_repo.add(item)
                self._game_repo.save_state()
            return False
        if klonlandi:
            self._game_repo.add(item)
        self.apply_unlock_and_persist(item, self._player_repo)
        self._game_repo.save_state()
        return True

    # Acik durumdaki basarimi geri alir ve 2. JSON kaydindan cikarir
    def revoke_achievement(
        self,
        achievement_id: str,
        player_id: str | int | None = None,
        game_id: str | int | None = None,
    ) -> bool:
        item = self._game_repo.get_by_id(
            achievement_id, player_id=player_id, game_id=game_id
        )
        if item is None:
            return False
        if hasattr(item, "revoke"):
            item.revoke()
        else:
            item.status = "revoked"
        self._player_repo.revoke_unlocked(item.player_id, item.game_id, item.achievement_id)
        self._game_repo.save_state()
        return True

    # Oyuncunun belirli bir oyundaki veya tum oyunlardaki toplam basarim puanini hesaplar
    def calculate_player_points(
        self,
        player_id: str | int,
        game_id: str | int | None = None,
        extra_records: list | None = None,
    ) -> int:
        board = self._build_leaderboard(extra_records=extra_records)
        return board.player_summary(player_id, game_id=game_id)["points"]

    # Tamamlanan oyun oturumuna gore ilerleme kayitlarini ve hedeflenen basarimlari gunceller
    def update_progress_from_session(
        self,
        player_id: str | int,
        game_id: str | int,
        duration_minutes: int,
        progress_records: list[AchievementProgress] | None = None,
        target_achievement_ids: list[str] | None = None,
    ) -> list[str]:
        clean_pid = AchievementBase._normalize_id(player_id, "player_id")
        clean_gid = AchievementBase._normalize_id(game_id, "game_id")
        minutes = AchievementBase._require_int(duration_minutes, "duration_minutes", min_value=1)
        newly_unlocked: list[str] = []

        hedef_progress = progress_records if progress_records is not None else self._game_repo.progress_records
        if hedef_progress:
            for prog in hedef_progress:
                if not isinstance(prog, AchievementProgress):
                    raise TypeError("progress_records icindeki her oge AchievementProgress olmalidir.")
                if prog.player_id != clean_pid or prog.game_id != clean_gid:
                    continue
                if prog.add_progress(minutes):
                    if not self._player_repo.has_unlocked(clean_pid, clean_gid, prog.achievement_id):
                        self._player_repo.record_unlocked(
                            clean_pid,
                            clean_gid,
                            prog.achievement_id,
                            details={
                                "achievement_id": prog.achievement_id,
                                "ach_type": "AchievementProgress",
                                "points": prog.get_awarded_points(),
                                "target_minutes": prog.target,
                                "status": "unlocked",
                            },
                        )
                    newly_unlocked.append(prog.achievement_id)

        if target_achievement_ids is not None:
            for ach_id in target_achievement_ids:
                item = self._game_repo.get_by_id(ach_id, player_id=clean_pid, game_id=clean_gid)
                if item is None or getattr(item, "status", None) in ("unlocked", "revoked"):
                    continue
                if hasattr(item, "evaluate_unlock_condition") and item.evaluate_unlock_condition(minutes):
                    self.apply_unlock_and_persist(item, self._player_repo)
                    newly_unlocked.append(item.achievement_id)
        self._game_repo.save_state()
        return newly_unlocked

    # Tum kayitlar uzerinden liderlik tablosu siralamasini uretir
    def generate_leaderboard(
        self,
        game_id: str | int | None = None,
        extra_records: list | None = None,
        include_players: list[str | int] | None = None,
    ) -> list[dict]:
        return self._build_leaderboard(extra_records=extra_records).rankings(
            game_id=game_id, include_players=include_players
        )

    # Liderlik tablosundaki ilk N oyuncuyu dondurur
    def get_top_players(
        self,
        limit: int = 3,
        game_id: str | int | None = None,
        extra_records: list | None = None,
        include_players: list[str | int] | None = None,
    ) -> list[dict]:
        return self._build_leaderboard(extra_records=extra_records).top_players(
            limit=limit, game_id=game_id, include_players=include_players
        )

    # Belirli bir oyun icin toplam basarim ve puan istatistiklerini dondurur
    def get_game_stats(
        self,
        game_id: str | int,
        extra_records: list | None = None,
    ) -> dict:
        return self._build_leaderboard(extra_records=extra_records).game_stats(game_id)

    # Depodaki, player_achievements.json'daki ve istege bagli ek kayitlardan liderlik tablosu olusturur
    def _build_leaderboard(self, extra_records: list | None = None) -> AchievementLeaderboard:
        sentez_kayitlar = self._sync_from_player_repo()
        birlesik: list = list(self._game_repo.get_all())
        gorulen = {
            (
                AchievementBase._normalize_id(item.achievement_id, "achievement_id"),
                AchievementBase._normalize_id(item.player_id, "player_id"),
                AchievementBase._normalize_id(item.game_id, "game_id"),
            )
            for item in birlesik
        }
        ek_liste = list(self._game_repo.progress_records)
        if extra_records:
            ek_liste.extend(extra_records)
        ek_liste.extend(sentez_kayitlar)
        for item in ek_liste:
            anahtar = (
                AchievementBase._normalize_id(item.achievement_id, "achievement_id"),
                AchievementBase._normalize_id(item.player_id, "player_id"),
                AchievementBase._normalize_id(item.game_id, "game_id"),
            )
            if anahtar not in gorulen:
                gorulen.add(anahtar)
                birlesik.append(item)
        return AchievementLeaderboard(birlesik)

    # Basarim nesnesinin kilidini acar ve varsa oyuncu kazanim deposuna puan/tur detaylariyla yazar
    @staticmethod
    def apply_unlock_and_persist(
        item,
        player_repository: PlayerAchievementRepository | None = None,
    ) -> None:
        if hasattr(item, "unlock"):
            item.unlock()
        else:
            item.status = "unlocked"
        if player_repository is not None and not player_repository.has_unlocked(
            item.player_id, item.game_id, item.achievement_id
        ):
            detay = {
                "achievement_id": item.achievement_id,
                "ach_type": item.__class__.__name__,
                "points": AchievementLeaderboard._awarded_points(item),
                "status": "unlocked",
            }
            player_repository.record_unlocked(
                item.player_id,
                item.game_id,
                item.achievement_id,
                details=detay,
            )
