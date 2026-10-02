import copy
import unittest

from cookie_clicker_optimizer.display import render
from cookie_clicker_optimizer.optimizer import RankingError, rank_buildings
from cookie_clicker_optimizer.reader import ReadResult
from cookie_clicker_optimizer.schema import SnapshotError, validate_snapshot


def building(identifier, name, price, cps, *, amount=1, unlocked=True):
    return {"id": identifier, "name": name, "display_name": name,
            "amount": amount, "next_price": price, "unlocked": unlocked,
            "current_cps_per_unit": cps, "current_total_cps": amount * cps}


def snapshot():
    return {"schema_version": 2, "game_version": "2.053", "exported_at_ms": 100000,
            "cookies": 0, "cps": 368000, "on_ascend": False, "upgrades": [],
            "buildings": [building(6, "Temple", 1324000000, 109000, amount=30),
                          building(7, "Wizard Tower", 1535000000, 259000, amount=11)]}


class OptimizerTests(unittest.TestCase):
    def test_wizard_tower_beats_temple_using_unit_not_total_cps(self):
        data = validate_snapshot(snapshot())
        original = copy.deepcopy(data)
        ranking = rank_buildings(data)
        self.assertEqual([item.name for item in ranking], ["Wizard Tower", "Temple"])
        self.assertAlmostEqual(ranking[0].efficiency, 5926.640926640927)
        self.assertAlmostEqual(ranking[1].efficiency, 12146.788990825688)
        self.assertEqual(data, original, "ranking must not mutate the snapshot")

    def test_locked_and_zero_cps_excluded_unowned_and_unaffordable_included(self):
        data = snapshot()
        data["buildings"] = [building(0, "Locked", 1, 1000, unlocked=False),
                             building(1, "Zero CPS", 1, 0),
                             building(2, "Unowned", 500, 10, amount=0)]
        ranking = rank_buildings(validate_snapshot(data))
        self.assertEqual([item.name for item in ranking], ["Unowned"])
        self.assertEqual(ranking[0].efficiency, 50)

    def test_ties_have_deterministic_order(self):
        data = snapshot()
        data["buildings"] = [building(3, "Third", 100, 10),
                             building(2, "Second", 10, 1)]
        self.assertEqual([item.id for item in rank_buildings(data)], [2, 3])

    def test_tiny_positive_cps_is_not_rounded_before_division(self):
        data = snapshot()
        data["buildings"] = [building(1, "Tiny", 1, 0.0001)]
        self.assertEqual(rank_buildings(data)[0].efficiency, 10000)
        self.assertIn("1,000e-04", render(ReadResult(data, 1, False, None), "data.txt"))

    def test_overflow_ratio_is_not_ranked(self):
        data = snapshot()
        data["buildings"] = [building(1, "Extreme", 1e308, 1e-308)]
        with self.assertRaises(RankingError):
            rank_buildings(validate_snapshot(data))
        self.assertIn("AVISO: Ranking suspenso", render(ReadResult(data, 1, False, None), "data.txt"))

    def test_changed_snapshot_reorders_ranking(self):
        data = snapshot()
        self.assertEqual(rank_buildings(data)[0].name, "Wizard Tower")
        data["buildings"][0]["next_price"] = 1000
        self.assertEqual(rank_buildings(data)[0].name, "Temple")

    def test_ascension_and_empty_list_have_no_ranking(self):
        data = snapshot()
        data["on_ascend"] = True
        self.assertEqual(rank_buildings(data), [])
        self.assertIn("Ranking suspenso", render(ReadResult(data, 1, False, None), "data.txt"))
        data["on_ascend"] = False
        data["buildings"] = []
        self.assertEqual(rank_buildings(data), [])
        self.assertIn("Nenhuma construção elegível", render(ReadResult(data, 1, False, None), "data.txt"))

    def test_legacy_export_never_invents_unit_cps(self):
        data = snapshot()
        data["schema_version"] = 1
        for item in data["buildings"]:
            for field in ("unlocked", "current_cps_per_unit", "current_total_cps"):
                del item[field]
        validate_snapshot(data)
        self.assertEqual(rank_buildings(data), [])
        self.assertIn("Atualize o mod", render(ReadResult(data, 1, False, None), "data.txt"))

    def test_terminal_highlights_winner_and_preserves_order(self):
        output = render(ReadResult(snapshot(), 1, False, None), "data.txt")
        self.assertIn("MAIS EFICIENTE AGORA: Wizard Tower", output)
        self.assertIn("CPS/unidade", output)
        self.assertLess(output.index("> Wizard Tower"), output.index("  Temple"))

    def test_stale_or_cached_data_does_not_claim_current_recommendation(self):
        for stale, error in [(True, None), (False, "JSON parcial")]:
            with self.subTest(stale=stale, error=error):
                output = render(ReadResult(snapshot(), 11, stale, error), "data.txt")
                self.assertNotIn("MAIS EFICIENTE AGORA", output)
                self.assertIn("AVISO: Ranking suspenso", output)

    def test_schema_rejects_bad_or_missing_new_fields(self):
        for field in ("current_cps_per_unit", "current_total_cps"):
            for value in (None, True, -1, float("nan"), float("inf"), "123"):
                with self.subTest(field=field, value=value):
                    data = snapshot()
                    data["buildings"][0][field] = value
                    with self.assertRaises(SnapshotError):
                        validate_snapshot(data)
            data = snapshot()
            del data["buildings"][0][field]
            with self.assertRaises(SnapshotError):
                validate_snapshot(data)
        for value in (None, 0, "true"):
            data = snapshot()
            data["buildings"][0]["unlocked"] = value
            with self.assertRaises(SnapshotError):
                validate_snapshot(data)


if __name__ == "__main__":
    unittest.main()
