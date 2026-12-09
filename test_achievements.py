import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from achievement import (
    CollectionAchievement,
    EventAchievement,
    SecretAchievement,
    SkillAchievement,
    SocialAchievement,
    StoryAchievement,
    StreakAchievement,
)
from base import AchievementBase
from progress import AchievementProgress
from repository import AchievementLeaderboard, AchievementRepository
from social_service import SocialAchievementService


# Duck-typing ve sinir durum testleri icin minimum basarim taklit sinifi
class _MinimalDuckAchievement:
    def __init__(self, achievement_id: str, player_id: str, game_id: str, points: int, target: int) -> None:
        self.achievement_id = achievement_id
        self.player_id = player_id
        self.game_id = game_id
        self.points = points
        self.target = target
        self.status = "locked"

    def evaluate_unlock_condition(self, progress_value: int) -> bool:
        return progress_value >= self.target


# AchievementBase temel sinifi, kapsulleme ve yasam dongusu testleri
class TestAchievementBase(unittest.TestCase):
    # Kimlik alanlarinin bosluk temizligi ve int->str donusumunu dogrular
    def test_initialization_and_id_normalization(self):
        item = StoryAchievement("  ach_1 ", 101, " game_2 ", 50, target_chapter=3)
        self.assertEqual(item.achievement_id, "ach_1")
        self.assertEqual(item.player_id, "101")
        self.assertEqual(item.game_id, "game_2")
        self.assertEqual(item.points, 50)
        self.assertEqual(item.status, "locked")
        self.assertFalse(item.is_unlocked())

    # Gecersiz kimlik tiplerinin ValueError firlattigini dogrular
    def test_invalid_ids_raise_value_error(self):
        for bad in (None, "", "   ", True, False, 1.5, [], {}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    StoryAchievement(bad, "p1", "g1", 10, 1)
                with self.assertRaises(ValueError):
                    StoryAchievement("a1", bad, "g1", 10, 1)
                with self.assertRaises(ValueError):
                    StoryAchievement("a1", "p1", bad, 10, 1)

    # Puan ve durum setter dogrulamalarini sinir degerlerle test eder
    def test_points_and_status_validation(self):
        item = StoryAchievement("a1", "p1", "g1", 0, 1)
        self.assertEqual(item.points, 0)
        item.points = 25
        self.assertEqual(item.points, 25)
        for bad_points in (-1, -100, True, False, "10", 2.5, None):
            with self.subTest(bad_points=bad_points):
                with self.assertRaises(ValueError):
                    item.points = bad_points
        for valid_status in ("locked", "in_progress", "unlocked", "revoked"):
            item.status = valid_status
            self.assertEqual(item.status, valid_status)
        for bad_status in ("pending", "UNLOCKED", "", None, 1, True):
            with self.subTest(bad_status=bad_status):
                with self.assertRaises(ValueError):
                    item.status = bad_status

    # Durum gecis kurallarini ve gecersiz gecis istisnalarini test eder
    def test_status_lifecycle_transitions(self):
        item = StoryAchievement("a1", "p1", "g1", 10, 1)
        item.mark_in_progress()
        self.assertEqual(item.status, "in_progress")
        with self.assertRaises(ValueError):
            item.mark_in_progress()
        with self.assertRaises(ValueError):
            item.revoke()
        item.unlock()
        self.assertTrue(item.is_unlocked())
        self.assertEqual(item.status, "unlocked")
        with self.assertRaises(ValueError):
            item.unlock()
        item.revoke()
        self.assertEqual(item.status, "revoked")
        self.assertFalse(item.is_unlocked())
        with self.assertRaises(ValueError):
            item.unlock()
        with self.assertRaises(ValueError):
            item.mark_in_progress()
        with self.assertRaises(ValueError):
            item.revoke()
        direct = StoryAchievement("a2", "p1", "g1", 10, 1)
        direct.unlock()
        self.assertTrue(direct.is_unlocked())

    # Esitlik karsilastirmasi, statik/sinif metotlari ve soyut sinif kisitlarini test eder
    def test_equality_and_static_and_class_methods(self):
        a = StoryAchievement("a1", "p1", "g1", 10, 1)
        b = SkillAchievement("a1", "p1", "g1", 99, 5)
        c = StoryAchievement("a1", "p2", "g1", 10, 1)
        d = StoryAchievement("a1", "p1", "g2", 10, 1)
        e = StoryAchievement("a2", "p1", "g1", 10, 1)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertNotEqual(a, d)
        self.assertNotEqual(a, e)
        self.assertNotEqual(a, "not_an_achievement")
        self.assertEqual(AchievementBase.combine_points(10, 20), 30)
        self.assertEqual(AchievementBase.combine_points(-10, 15), 15)
        self.assertEqual(AchievementBase.combine_points(15, -10), 15)
        self.assertEqual(AchievementBase.combine_points(-3, -7), 0)
        for bad in ((True, 1), (1, False), ("5", 1), (None, 2), (1.5, 2)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    AchievementBase.combine_points(*bad)
        self.assertEqual(
            AchievementBase.allowed_statuses(),
            ("locked", "in_progress", "unlocked", "revoked"),
        )
        with self.assertRaises(TypeError):
            AchievementBase("a1", "p1", "g1", 10)
        with self.assertRaises(TypeError):
            AchievementBase.from_dict(a.to_dict())
        with self.assertRaises(ValueError):
            StoryAchievement.from_dict(["not", "a", "dict"])
        with self.assertRaises(KeyError):
            StoryAchievement.from_dict({"achievement_id": "a1"})


# Tum basarim alt siniflarinin davranis ve cok bicimlilik testleri
class TestAchievementSubclasses(unittest.TestCase):
    # StoryAchievement bolum dogrulamasi ve kalan bolum hesabini test eder
    def test_story_achievement(self):
        ach = StoryAchievement("st_1", "p1", "g1", 20, target_chapter=5)
        self.assertEqual(ach.target_chapter, 5)
        self.assertFalse(ach.evaluate_unlock_condition(0))
        self.assertFalse(ach.evaluate_unlock_condition(4))
        self.assertTrue(ach.evaluate_unlock_condition(5))
        self.assertTrue(ach.evaluate_unlock_condition(8))
        self.assertEqual(ach.remaining_chapters(0), 5)
        self.assertEqual(ach.remaining_chapters(2), 3)
        self.assertEqual(ach.remaining_chapters(7), 0)
        self.assertEqual(ach.get_summary(), "Story #st_1 | Ch.5 | locked")
        rebuilt = StoryAchievement.from_dict(ach.to_dict())
        self.assertEqual(rebuilt.to_dict(), ach.to_dict())
        for bad in (0, -2, True, False, "5", 1.5, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    StoryAchievement("st_1", "p1", "g1", 20, target_chapter=bad)
        for bad_prog in (True, False, "5", 2.5, None):
            with self.subTest(bad_prog=bad_prog):
                with self.assertRaises(ValueError):
                    ach.evaluate_unlock_condition(bad_prog)
                with self.assertRaises(ValueError):
                    ach.remaining_chapters(bad_prog)

    # SkillAchievement hedef eylem sayisi ve ozet uretimini test eder
    def test_skill_achievement(self):
        ach = SkillAchievement("sk_1", "p1", "g1", 30, required_count=10)
        self.assertEqual(ach.required_count, 10)
        self.assertFalse(ach.evaluate_unlock_condition(9))
        self.assertTrue(ach.evaluate_unlock_condition(10))
        self.assertEqual(ach.remaining_actions(4), 6)
        self.assertEqual(ach.remaining_actions(15), 0)
        self.assertEqual(ach.get_summary(), "Skill #sk_1 | Target:10 | locked")
        ach.mark_in_progress()
        self.assertEqual(ach.get_summary(), "Skill #sk_1 | Target:10 | in_progress")
        rebuilt = SkillAchievement.from_dict(ach.to_dict())
        self.assertEqual(rebuilt.to_dict(), ach.to_dict())
        for bad in (0, -1, True, False, "10"):
            with self.assertRaises(ValueError):
                ach.required_count = bad
        for bad_prog in (True, False, "3", None):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_prog)
            with self.assertRaises(ValueError):
                ach.remaining_actions(bad_prog)

    # SocialAchievement arkadas/etkilesim esigi ve hata yonetimini test eder
    def test_social_achievement(self):
        ach = SocialAchievement("so_1", "p1", "g1", 15, required_friends=3)
        self.assertEqual(ach.required_friends, 3)
        self.assertFalse(ach.evaluate_unlock_condition(2))
        self.assertTrue(ach.evaluate_unlock_condition(3))
        self.assertTrue(ach.evaluate_unlock_condition(10))
        self.assertEqual(ach.get_summary(), "[Social] so_1 (Arkadas 3) - locked")
        rebuilt = SocialAchievement.from_dict(ach.to_dict())
        self.assertEqual(rebuilt.to_dict(), ach.to_dict())
        for bad in (0, -5, False, True, "3"):
            with self.assertRaises(ValueError):
                ach.required_friends = bad
        for bad_prog in (True, False, "3", None):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_prog)

    # SecretAchievement gizli kod eslesmesi ve ozet maskelemeyi test eder
    def test_secret_achievement(self):
        ach = SecretAchievement("se_1", "p1", "g1", 40, secret_code="  KONAMI  ")
        self.assertEqual(ach.secret_code, "KONAMI")
        self.assertFalse(ach.evaluate_unlock_condition("WRONG"))
        self.assertFalse(ach.evaluate_unlock_condition("konami"))
        self.assertTrue(ach.evaluate_unlock_condition(" KONAMI "))
        self.assertEqual(ach.get_summary(), "[Secret] Gizli Basarim - locked")
        ach.mark_in_progress()
        self.assertEqual(ach.get_summary(), "[Secret] Gizli Basarim - in_progress")
        ach.unlock()
        self.assertEqual(ach.get_summary(), "[Secret] se_1 - unlocked")
        rebuilt = SecretAchievement.from_dict(ach.to_dict())
        self.assertEqual(rebuilt.to_dict(), ach.to_dict())
        for bad in ("", "   ", 123, None, True):
            with self.assertRaises(ValueError):
                ach.secret_code = bad
        for bad_prog in (123, None, ["KONAMI"]):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_prog)

    # EventAchievement carpan, etkin puan ve skor kosulunu test eder
    def test_event_achievement(self):
        ach = EventAchievement(
            "ev_1", "p1", "g1", 35, event_code=" WINTER_26 ", required_score=500, bonus_multiplier=1.5
        )
        self.assertEqual(ach.event_code, "WINTER_26")
        self.assertEqual(ach.required_score, 500)
        self.assertEqual(ach.bonus_multiplier, 1.5)
        self.assertEqual(ach.effective_points(), 52)
        default_mult = EventAchievement("ev_2", "p1", "g1", 40, event_code="SUM", required_score=100)
        self.assertEqual(default_mult.bonus_multiplier, 1.0)
        self.assertEqual(default_mult.effective_points(), 40)
        self.assertFalse(ach.evaluate_unlock_condition(499))
        self.assertTrue(ach.evaluate_unlock_condition(500))
        self.assertEqual(ach.remaining_score(320), 180)
        self.assertEqual(ach.remaining_score(700), 0)
        self.assertEqual(ach.get_summary(), "[Event:WINTER_26] ev_1 | Req:500 | locked")
        rebuilt = EventAchievement.from_dict(ach.to_dict())
        self.assertEqual(rebuilt.to_dict(), ach.to_dict())
        for bad_code in ("", " ", 99, None):
            with self.assertRaises(ValueError):
                ach.event_code = bad_code
        for bad_score in (0, -10, True, "500"):
            with self.assertRaises(ValueError):
                ach.required_score = bad_score
        for bad_mult in (0, -1.0, True, False, "1.5"):
            with self.assertRaises(ValueError):
                ach.bonus_multiplier = bad_mult
        with self.assertRaises(ValueError):
            ach.evaluate_unlock_condition(False)
        with self.assertRaises(ValueError):
            ach.remaining_score("500")

    # StreakAchievement en yuksek seri guncellemesi ve kalan gun hesabini test eder
    def test_streak_achievement(self):
        ach = StreakAchievement("sr_1", "p1", "g1", 50, target_streak=7, best_streak=2)
        self.assertEqual(ach.target_streak, 7)
        self.assertEqual(ach.best_streak, 2)
        self.assertEqual(ach.update_best_streak(4), 4)
        self.assertEqual(ach.update_best_streak(3), 4)
        self.assertFalse(ach.evaluate_unlock_condition(5))
        self.assertEqual(ach.best_streak, 5)
        self.assertTrue(ach.evaluate_unlock_condition(7))
        self.assertEqual(ach.best_streak, 7)
        self.assertEqual(ach.remaining_streak(4), 3)
        self.assertEqual(ach.remaining_streak(9), 0)
        self.assertEqual(ach.get_summary(), "[Streak] sr_1 | 7 days (Best:7) | locked")
        rebuilt = StreakAchievement.from_dict(ach.to_dict())
        self.assertEqual(rebuilt.to_dict(), ach.to_dict())
        for bad_target in (0, -1, True):
            with self.assertRaises(ValueError):
                ach.target_streak = bad_target
        for bad_best in (-1, False, "2"):
            with self.assertRaises(ValueError):
                ach.best_streak = bad_best
        for bad_streak in (-1, True, "3"):
            with self.assertRaises(ValueError):
                ach.update_best_streak(bad_streak)
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_streak)
        with self.assertRaises(ValueError):
            ach.remaining_streak(True)

    # CollectionAchievement tekillestirme, kopya korumasi ve liste/sayi kosulunu test eder
    def test_collection_achievement(self):
        ach = CollectionAchievement(
            "co_1",
            "p1",
            "g1",
            60,
            required_items=[" sword ", "shield", "sword", "helm"],
            collected_items=["shield", "unknown"],
        )
        self.assertEqual(ach.required_items, ["sword", "shield", "helm"])
        self.assertEqual(ach.collected_items, ["shield"])
        self.assertEqual(ach.missing_count(), 2)
        req_copy = ach.required_items
        req_copy.append("fake")
        col_copy = ach.collected_items
        col_copy.append("fake")
        self.assertEqual(ach.required_items, ["sword", "shield", "helm"])
        self.assertEqual(ach.collected_items, ["shield"])
        self.assertFalse(ach.add_collected_item("potion"))
        self.assertTrue(ach.add_collected_item(" sword "))
        self.assertTrue(ach.add_collected_item("sword"))
        self.assertEqual(ach.collected_items, ["shield", "sword"])
        self.assertEqual(ach.missing_count(), 1)
        self.assertFalse(ach.evaluate_unlock_condition(2))
        self.assertTrue(ach.evaluate_unlock_condition(3))
        self.assertFalse(ach.evaluate_unlock_condition(["sword", "potion", 999]))
        self.assertTrue(ach.evaluate_unlock_condition(["sword", " shield ", "helm", "helm"]))
        self.assertEqual(ach.get_summary(), "[Collection] co_1 | 2/3 | locked")
        rebuilt = CollectionAchievement.from_dict(ach.to_dict())
        self.assertEqual(rebuilt.to_dict(), ach.to_dict())
        for bad_list in ([], "sword", ["", "a"], [123], None):
            with self.assertRaises(ValueError):
                CollectionAchievement("co_1", "p1", "g1", 10, required_items=bad_list)
        for bad_item in ("", "  ", 42, None):
            with self.assertRaises(ValueError):
                ach.add_collected_item(bad_item)
        for bad_prog in (True, False, "sword", 3.14, None):
            with self.assertRaises(ValueError):
                ach.evaluate_unlock_condition(bad_prog)

    # Tum alt siniflar uzerinden polimorfik metot ve serilestirme davranisini test eder
    def test_polymorphic_dispatch_across_all_subclasses(self):
        cases = [
            (StoryAchievement("p_st", "u1", "g1", 10, target_chapter=2), 2),
            (SkillAchievement("p_sk", "u1", "g1", 20, required_count=5), 5),
            (SocialAchievement("p_so", "u1", "g1", 30, required_friends=4), 4),
            (SecretAchievement("p_se", "u1", "g1", 40, secret_code="OPEN"), "OPEN"),
            (EventAchievement("p_ev", "u1", "g1", 50, event_code="E1", required_score=100), 100),
            (StreakAchievement("p_sr", "u1", "g1", 60, target_streak=3), 3),
            (CollectionAchievement("p_co", "u1", "g1", 70, required_items=["k1", "k2"]), ["k1", "k2"]),
        ]
        summaries = []
        for ach, trigger in cases:
            self.assertIsInstance(ach, AchievementBase)
            self.assertTrue(ach.evaluate_unlock_condition(trigger))
            ach.unlock()
            summaries.append(ach.get_summary())
            cloned = type(ach).from_dict(ach.to_dict())
            self.assertEqual(cloned, ach)
            self.assertTrue(cloned.is_unlocked())
        self.assertEqual(len(summaries), 7)
        self.assertTrue(all("unlocked" in s for s in summaries))


# AchievementProgress ilerleme takibi ve dogrulama testleri
class TestAchievementProgress(unittest.TestCase):
    # Ilerleme ekleme, zaman damgasi, tarihce ve yuzde hesabini test eder
    def test_progress_lifecycle_and_completion_rate(self):
        prog = AchievementProgress("kill_10", 101, " game_1 ", target=10, points=50)
        self.assertEqual(prog.player_id, "101")
        self.assertEqual(prog.game_id, "game_1")
        self.assertEqual(prog.completion_rate, 0.0)
        self.assertFalse(prog.add_progress())
        self.assertEqual(prog.current, 1)
        self.assertEqual(prog.completion_rate, 10.0)
        self.assertFalse(prog.add_progress(3))
        self.assertEqual(prog.current, 4)
        self.assertEqual(prog.completion_rate, 40.0)
        self.assertFalse(prog.unlocked)
        self.assertIsNone(prog.unlocked_at)
        self.assertTrue(prog.add_progress(8))
        self.assertEqual(prog.current, 10)
        self.assertEqual(prog.completion_rate, 100.0)
        self.assertTrue(prog.unlocked)
        self.assertIsNotNone(prog.unlocked_at)
        parsed_ts = datetime.fromisoformat(prog.unlocked_at)
        self.assertIsNotNone(parsed_ts.tzinfo)
        first_unlock_ts = prog.unlocked_at
        self.assertEqual(prog.history, [1, 3, 8])
        self.assertFalse(prog.add_progress(3))
        self.assertEqual(prog.history, [1, 3, 8])
        self.assertEqual(prog.unlocked_at, first_unlock_ts)

    # Tamamlanma yuzdesinde ondalik yuvarlama ve target<=0 korumasini test eder
    def test_completion_rate_rounding_and_guard(self):
        prog = AchievementProgress("step_3", "p1", "g1", target=3, points=15)
        prog.add_progress(1)
        self.assertEqual(prog.completion_rate, 33.3)
        prog.target = 0
        self.assertEqual(prog.completion_rate, 0.0)

    # Gecersiz ilerleme alanlari ve miktarlari icin ValueError bekler
    def test_progress_validation_errors(self):
        for bad_id in ("", " ", None, True, 1.2):
            with self.assertRaises(ValueError):
                AchievementProgress(bad_id, "p1", "g1", target=5, points=10)
            with self.assertRaises(ValueError):
                AchievementProgress("a1", bad_id, "g1", target=5, points=10)
            with self.assertRaises(ValueError):
                AchievementProgress("a1", "p1", bad_id, target=5, points=10)
        for bad_target in (0, -3, True, False, "5"):
            with self.assertRaises(ValueError):
                AchievementProgress("a1", "p1", "g1", target=bad_target, points=10)
        for bad_points in (-1, False, True, "10"):
            with self.assertRaises(ValueError):
                AchievementProgress("a1", "p1", "g1", target=5, points=bad_points)
        for bad_current in (-1, True, "0"):
            with self.assertRaises(ValueError):
                AchievementProgress("a1", "p1", "g1", target=5, points=10, current=bad_current)
        prog = AchievementProgress("a1", "p1", "g1", target=5, points=10)
        for bad_amount in (0, -2, True, False, 1.5, "1"):
            with self.assertRaises(ValueError):
                prog.add_progress(bad_amount)


# AchievementRepository ve AchievementLeaderboard testleri
class TestRepositoryAndLeaderboard(unittest.TestCase):
    # Testlerde kullanilacak ornek kayitlari ve depoyu hazirlar
    def setUp(self):
        self.a1 = StoryAchievement("st_1", "p1", "g1", 10, target_chapter=1, status="unlocked")
        self.a2 = SkillAchievement("sk_1", "p1", "g1", 40, required_count=5, status="locked")
        self.a3 = StoryAchievement("st_1", "p2", "g1", 10, target_chapter=1, status="unlocked")
        self.a4 = SocialAchievement("so_1", "p2", "g2", 30, required_friends=2, status="unlocked")
        self.repo = AchievementRepository([self.a1, self.a2, self.a3, self.a4])

    # Depo ekleme, sorgulama, silme ve kopya korumasini test eder
    def test_repository_crud_and_queries(self):
        self.assertEqual(len(self.repo.get_all()), 4)
        self.assertIs(self.repo.get_by_id("st_1", player_id="p2", game_id="g1"), self.a3)
        self.assertIs(self.repo.get_by_id("st_1"), self.a1)
        self.assertIsNone(self.repo.get_by_id("missing"))
        self.assertIsNone(self.repo.get_by_id("st_1", player_id="p1", game_id="g2"))
        self.assertEqual(len(self.repo.get_by_player("p1")), 2)
        self.assertEqual(len(self.repo.get_by_player("unknown")), 0)
        self.assertEqual(len(self.repo.get_by_game("g1")), 3)
        self.assertEqual(len(self.repo.get_by_game("g2")), 1)
        with self.assertRaises(ValueError):
            self.repo.add(StoryAchievement("st_1", "p1", "g1", 10, target_chapter=1))
        prog = AchievementProgress("pr_1", 303, "g1", target=2, points=15)
        self.repo.add(prog)
        self.assertIs(self.repo.get_by_id("pr_1", player_id=303), prog)
        self.assertTrue(self.repo.remove("sk_1", player_id="p1", game_id="g1"))
        self.assertFalse(self.repo.remove("sk_1", player_id="p1", game_id="g1"))
        self.assertEqual(len(self.repo.get_all()), 4)
        all_copy = self.repo.get_all()
        all_copy.clear()
        self.assertEqual(len(self.repo.get_all()), 4)
        for bad_id in ("", " ", None, True):
            with self.assertRaises(ValueError):
                self.repo.get_by_id(bad_id)
            with self.assertRaises(ValueError):
                self.repo.get_by_player(bad_id)
            with self.assertRaises(ValueError):
                self.repo.get_by_game(bad_id)

    # Karma kayitlar, puan esitligi bozma ve oyun istatistiklerini test eder
    def test_leaderboard_with_mixed_records_and_ties(self):
        prog_unlocked = AchievementProgress("pr_1", "p3", "g1", target=2, points=10)
        prog_unlocked.add_progress(2)
        prog_locked = AchievementProgress("pr_2", "p3", "g1", target=5, points=25)
        prog_locked.add_progress(2)
        tie_a = StoryAchievement("t1", "p4", "g1", 5, target_chapter=1, status="unlocked")
        tie_b = SkillAchievement("t2", "p4", "g1", 5, required_count=1, status="unlocked")
        revoked = EventAchievement("ev_r", "p4", "g1", 90, event_code="E", required_score=1, status="revoked")
        board = AchievementLeaderboard(
            [self.a1, self.a2, self.a3, self.a4, prog_unlocked, prog_locked, tie_a, tie_b, revoked]
        )
        g1_rankings = board.rankings(game_id="g1")
        self.assertEqual([row["player_id"] for row in g1_rankings], ["p4", "p1", "p2", "p3"])
        self.assertEqual([row["rank"] for row in g1_rankings], [1, 2, 3, 4])
        self.assertEqual(g1_rankings[0]["points"], 10)
        self.assertEqual(g1_rankings[0]["unlocked_count"], 2)
        self.assertEqual(g1_rankings[1]["completion_pct"], 50.0)
        self.assertEqual(g1_rankings[2]["completion_pct"], 100.0)
        global_top = board.top_player()
        self.assertEqual(global_top["player_id"], "p2")
        self.assertEqual(global_top["points"], 40)
        self.assertEqual(global_top["unlocked_count"], 2)
        self.assertEqual(board.by_rank(1, game_id="g1")["player_id"], "p4")
        self.assertIsNone(board.by_rank(99))
        stats = board.game_stats("g1")
        self.assertEqual(stats, {"game_id": "g1", "total_records": 8, "unlocked_records": 5, "total_points": 40})
        empty_stats = board.game_stats("no_game")
        self.assertEqual(empty_stats, {"game_id": "no_game", "total_records": 0, "unlocked_records": 0, "total_points": 0})
        from_repo_board = AchievementLeaderboard.from_repository(self.repo)
        self.assertEqual(from_repo_board.top_player("g2")["player_id"], "p2")
        empty_board = AchievementLeaderboard([])
        self.assertEqual(empty_board.rankings(), [])
        self.assertIsNone(empty_board.top_player())
        self.assertEqual(empty_board.player_summary("p1")["completion_pct"], 0.0)
        for bad_rank in (0, -1, True, False, "1"):
            with self.assertRaises(ValueError):
                board.by_rank(bad_rank)


# SocialAchievementService ve uc uca entegrasyon senaryo testleri
class TestSocialAchievementServiceAndIntegration(unittest.TestCase):
    # Servis kurulumu, acma kosullari, paylasim ve akis guvenligini test eder
    def test_service_unlock_share_and_feed_guards(self):
        with self.assertRaises(TypeError):
            SocialAchievementService("invalid_repo")
        story = StoryAchievement("st_1", "p1", "g1", 20, target_chapter=2)
        in_prog = SkillAchievement("sk_p", "p1", "g1", 10, required_count=3, status="in_progress")
        secret = SecretAchievement("se_1", "p1", "g1", 30, secret_code="ALPHA")
        revoked = SkillAchievement("sk_1", "p1", "g1", 15, required_count=1, status="revoked")
        collection = CollectionAchievement("co_1", "p2", "g1", 50, required_items=["a", "b"])
        duck = _MinimalDuckAchievement("dk_1", "p2", "g1", 25, target=4)
        prog_obj = AchievementProgress("pr_only", "p2", "g1", target=2, points=10)
        repo = AchievementRepository([story, in_prog, secret, revoked, collection, duck, prog_obj])
        svc = SocialAchievementService(repo)
        self.assertFalse(svc.try_unlock("non_existent", 1))
        self.assertFalse(svc.try_unlock("pr_only", 2))
        self.assertFalse(svc.try_unlock("st_1", 1))
        self.assertFalse(svc.try_unlock("sk_1", 5))
        self.assertTrue(svc.try_unlock("st_1", 2))
        self.assertTrue(story.is_unlocked())
        self.assertFalse(svc.try_unlock("st_1", 3))
        self.assertTrue(svc.try_unlock("sk_p", 3))
        self.assertTrue(svc.try_unlock("se_1", "ALPHA"))
        self.assertTrue(svc.try_unlock("co_1", ["a", "b"]))
        self.assertTrue(svc.try_unlock("dk_1", 4))
        self.assertEqual(duck.status, "unlocked")
        shared = svc.share_achievement("st_1", note="  Ilk bolum bitti!  ", player_id="p1", game_id="g1")
        self.assertEqual(shared["action"], "shared")
        self.assertEqual(shared["note"], "Ilk bolum bitti!")
        shared_non_str = svc.share_achievement("co_1", note=12345, player_id="p2", game_id="g1")
        self.assertEqual(shared_non_str["note"], "")
        self.assertIsNone(svc.share_achievement("missing"))
        p1_feed = svc.get_player_feed(" p1 ")
        self.assertEqual(len(p1_feed), 4)
        self.assertEqual(len(svc.get_player_feed("p2")), 3)
        self.assertEqual(len(svc.get_feed()), 7)
        feed_copy = svc.get_feed()
        feed_copy.clear()
        self.assertEqual(len(svc.get_feed()), 7)
        for bad_pid in ("", " ", None, True, False):
            with self.assertRaises(ValueError):
                svc.get_player_feed(bad_pid)

    # Coklu oyuncu, coklu oyun, serilestirme ve liderlik tablosu entegrasyonunu test eder
    def test_end_to_end_multiplayer_integration(self):
        records = [
            StoryAchievement("ep1", "usr_1", "space_ops", 15, target_chapter=1),
            EventAchievement("win26", "usr_1", "space_ops", 35, event_code="W26", required_score=200, bonus_multiplier=2.0),
            StoryAchievement("ep1", "usr_2", "space_ops", 15, target_chapter=1),
            StreakAchievement("daily3", "usr_2", "space_ops", 25, target_streak=3),
            CollectionAchievement("relics", "usr_1", "fantasy", 40, required_items=["orb", "ring"]),
        ]
        repo = AchievementRepository(records)
        svc = SocialAchievementService(repo)
        self.assertTrue(svc.try_unlock("ep1", 1, player_id="usr_1", game_id="space_ops"))
        self.assertTrue(svc.try_unlock("win26", 250, player_id="usr_1", game_id="space_ops"))
        self.assertTrue(svc.try_unlock("ep1", 1, player_id="usr_2", game_id="space_ops"))
        self.assertFalse(svc.try_unlock("daily3", 2, player_id="usr_2", game_id="space_ops"))
        self.assertEqual(repo.get_by_id("daily3", player_id="usr_2").best_streak, 2)
        self.assertTrue(svc.try_unlock("daily3", 3, player_id="usr_2", game_id="space_ops"))
        self.assertTrue(svc.try_unlock("relics", ["orb", "ring"], player_id="usr_1", game_id="fantasy"))
        svc.share_achievement("win26", note="Etkinlik rekoru!", player_id="usr_1", game_id="space_ops")
        board = AchievementLeaderboard.from_repository(repo)
        space_board = board.rankings(game_id="space_ops")
        self.assertEqual(space_board[0]["player_id"], "usr_1")
        self.assertEqual(space_board[0]["points"], 50)
        self.assertEqual(space_board[1]["player_id"], "usr_2")
        self.assertEqual(space_board[1]["points"], 40)
        global_board = board.rankings()
        self.assertEqual(global_board[0]["player_id"], "usr_1")
        self.assertEqual(global_board[0]["points"], 90)
        self.assertEqual(global_board[0]["completion_pct"], 100.0)
        serialized = [item.to_dict() for item in repo.get_all()]
        self.assertEqual(len(serialized), 5)
        self.assertEqual(len(svc.get_player_feed("usr_1")), 4)
        self.assertEqual(len(svc.get_player_feed("usr_2")), 2)


if __name__ == "__main__":
    unittest.main()
