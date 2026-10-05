import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from cookie_clicker_optimizer.display import render
from cookie_clicker_optimizer.formatting import format_number
from cookie_clicker_optimizer.optimizer import rank_buildings
from cookie_clicker_optimizer.reader import ReadResult, SnapshotReader
from cookie_clicker_optimizer.strategy import analyze_strategy
from test_optimizer import building


def snapshot(*, cookies=200, cps=10, candidates=None):
    return {"schema_version": 2, "game_version": "2.053", "exported_at_ms": 100000,
            "cookies": cookies, "cps": cps, "on_ascend": False, "upgrades": [],
            "buildings": [building(0, "Alvo", 1000, 100, amount=0),
                          *(candidates if candidates is not None else [building(1, "Banco", 100, 5)])]}


def fresh(data):
    return ReadResult(data, 1, False, None)


class StrategyTests(unittest.TestCase):
    def test_regression_grandma_cps_is_added_without_losing_a_thousand_factor(self):
        # The reported target's unit CPS was not supplied. This fixture value only
        # keeps Shipment first in the efficiency ranking; it never enters path timing.
        target = building(8, "Carregamento", 15_601_000_000, 1_000_000_000, amount=0)
        for unit_cps, expected_cps, expected_time, formatted_cps, expected_best in (
            (957_581, 22_463_581, 362.33710911897793, "957,581 K", 1),
            (957.581, 21_506_957.581, 378.45376173478957, "957,581", None),
        ):
            with self.subTest(unit_cps=unit_cps):
                data = snapshot(cookies=7_500_000_000, cps=21_506_000, candidates=[])
                data["buildings"] = [target, building(1, "Vovó", 38_389_000, unit_cps)]
                original = copy.deepcopy(data)
                result = analyze_strategy(fresh(data))
                self.assertIsNone(result.warning)
                self.assertEqual(result.target.id, 8)
                self.assertAlmostEqual(result.wait_seconds, 376.68557611829254, places=9)
                grandma = next(s for s in result.scenarios if s.candidate_id == 1)
                self.assertEqual(grandma.simulated_balance, 7_461_611_000)
                self.assertEqual(grandma.simulated_cps, expected_cps)
                self.assertGreater(grandma.simulated_cps, data["cps"])
                self.assertAlmostEqual(grandma.time_seconds, expected_time, places=9)
                # Explicitly reject the suspected bug: deducting the price but
                # leaving production unchanged would take about 378.471 seconds.
                no_cps_gain_time = (15_601_000_000 - 7_461_611_000) / 21_506_000
                self.assertNotAlmostEqual(grandma.time_seconds, no_cps_gain_time, places=3)
                self.assertEqual(result.scenarios[0].candidate_id, expected_best)
                self.assertEqual(format_number(unit_cps), formatted_cps)
                output = render(fresh(data), "regression.txt")
                grandma_row = next(line for line in output.splitlines()
                                   if line.startswith("Comprar Vovó primeiro"))
                self.assertIn("362,337" if unit_cps == 957_581 else "378,454", grandma_row)
                self.assertEqual(data, original)

    def test_waiting_is_faster(self):
        result = analyze_strategy(fresh(snapshot(cps=100)))
        self.assertIsNone(result.warning)
        self.assertIsNone(result.scenarios[0].candidate_id)
        self.assertEqual(result.wait_seconds, 8)
        self.assertEqual(result.saved_seconds, 0)
        self.assertAlmostEqual(result.scenarios[1].time_seconds, 900 / 105)

    def test_one_purchase_is_faster_and_inputs_are_unchanged(self):
        data = snapshot()
        original = copy.deepcopy(data)
        ranking = rank_buildings(data)
        ranking_before = list(ranking)
        result = analyze_strategy(fresh(data), ranking)
        self.assertEqual(result.target.id, 0)
        self.assertEqual(result.wait_seconds, 80)
        best = result.scenarios[0]
        self.assertEqual(best.candidate_name, "Banco")
        self.assertEqual(best.simulated_balance, 100)
        self.assertEqual(best.simulated_cps, 15)
        self.assertEqual(best.time_seconds, 60)
        self.assertEqual(result.saved_seconds, 20)
        self.assertEqual(data, original)
        self.assertEqual(ranking, ranking_before)
        self.assertEqual(rank_buildings(data), ranking_before)

    def test_multiple_affordable_candidates_choose_fastest(self):
        data = snapshot(candidates=[building(3, "Fábrica", 50, 1),
                                    building(1, "Banco", 100, 5),
                                    building(2, "Templo", 200, 10)])
        result = analyze_strategy(fresh(data))
        self.assertEqual([s.candidate_name for s in result.scenarios],
                         ["Templo", "Banco", "Fábrica", None])
        self.assertEqual(result.scenarios[0].time_seconds, 50)
        self.assertEqual(result.saved_seconds, 30)

    def test_target_already_affordable_including_exact_balance(self):
        for cookies in (1000, 1200):
            result = analyze_strategy(fresh(snapshot(cookies=cookies)))
            self.assertTrue(result.target_affordable)
            self.assertEqual(result.scenarios, ())
            self.assertIsNone(result.wait_seconds)
            output = render(fresh(snapshot(cookies=cookies)), "data.txt")
            self.assertIn("ALVO JÁ COMPRÁVEL", output)
            self.assertNotIn("Comprar Banco primeiro", output)
            self.assertNotIn("MELHOR CAMINHO", output)

    def test_no_affordable_intermediate_candidate(self):
        result = analyze_strategy(fresh(snapshot(cookies=50)))
        self.assertEqual(len(result.scenarios), 1)
        self.assertIsNone(result.scenarios[0].candidate_id)
        self.assertEqual(result.wait_seconds, 95)

    def test_zero_global_cps_does_not_recommend(self):
        data = snapshot(cps=0)
        result = analyze_strategy(fresh(data))
        self.assertIn("CPS global atual é zero", result.warning)
        self.assertEqual(result.scenarios, ())
        output = render(fresh(data), "data.txt")
        self.assertIn("Análise estratégica suspensa", output)
        self.assertNotIn("MELHOR CAMINHO", output)

    def test_exact_tie_prefers_waiting(self):
        data = snapshot(candidates=[building(1, "Banco", 100, 1.25)])
        result = analyze_strategy(fresh(data))
        self.assertEqual([s.time_seconds for s in result.scenarios], [80, 80])
        self.assertIsNone(result.scenarios[0].candidate_id)
        output = render(fresh(data), "data.txt")
        self.assertIn("EMPATE", output)
        self.assertIn("Esperar → Alvo", output)
        self.assertEqual(result.saved_seconds, 0)

    def test_purchase_tie_is_ordered_by_id(self):
        data = snapshot(cookies=500, candidates=[building(2, "Banco", 100, 10),
                                                building(1, "Templo", 400, 20)])
        # The target and Banco have equal efficiency: original rank's ID tie-break stays intact.
        result = analyze_strategy(fresh(data))
        self.assertEqual(result.target.id, 0)
        self.assertEqual([s.candidate_id for s in result.scenarios], [1, 2, None])
        self.assertEqual([s.time_seconds for s in result.scenarios], [30, 30, 50])

    def test_new_read_changes_best_path_and_target(self):
        first = snapshot()
        second = snapshot(cps=100)
        second["exported_at_ms"] = 101000
        reader = SnapshotReader(Path("mock.txt"))
        with patch.object(Path, "read_text", side_effect=[json.dumps(first), json.dumps(second)]):
            first_result = reader.read(now=100)
            second_result = reader.read(now=101)
        self.assertEqual(analyze_strategy(first_result).scenarios[0].candidate_name, "Banco")
        self.assertIsNone(analyze_strategy(second_result).scenarios[0].candidate_id)
        self.assertIn("Banco → Alvo", render(first_result, "mock.txt"))
        self.assertIn("Esperar → Alvo", render(second_result, "mock.txt"))
        second["buildings"][1]["next_price"] = 1
        changed = analyze_strategy(fresh(second))
        self.assertEqual(changed.target.name, "Banco")
        self.assertTrue(changed.target_affordable)

    def test_locked_and_unaffordable_candidates_are_excluded(self):
        data = snapshot(candidates=[building(1, "Caro", 201, 10),
                                    building(2, "Bloqueado", 1, 100, unlocked=False),
                                    building(3, "Sem produção", 100, 0)])
        result = analyze_strategy(fresh(data))
        self.assertEqual([s.candidate_name for s in result.scenarios], [None, "Sem produção"])
        self.assertEqual(result.scenarios[1].time_seconds, 90)

    def test_ordering_uses_full_precision_not_displayed_seconds(self):
        data = snapshot(candidates=[building(1, "Banco", 100, 5),
                                    building(2, "Templo", 100, 5.00000001)])
        result = analyze_strategy(fresh(data))
        self.assertEqual(result.scenarios[0].candidate_id, 2)
        self.assertLess(result.scenarios[0].time_seconds, 60)
        self.assertEqual(result.scenarios[1].time_seconds, 60)

    def test_stale_missing_or_invalid_read_suppresses_strategy(self):
        for result in (ReadResult(None, None, True, "ausente"),
                       ReadResult(snapshot(), 11, True, None),
                       ReadResult(snapshot(), 1, False, "JSON parcial")):
            self.assertIsNotNone(analyze_strategy(result).warning)
            self.assertNotIn("MELHOR CAMINHO", render(result, "data.txt"))

    def test_inconsistent_totals_prices_and_cps_suppress_strategy(self):
        for field, value in (("current_total_cps", 999), ("next_price", 0),
                             ("current_cps_per_unit", float("nan"))):
            data = snapshot()
            data["buildings"][1][field] = value
            result = analyze_strategy(fresh(data))
            self.assertIsNotNone(result.warning)
            self.assertEqual(result.scenarios, ())
            self.assertNotIn("MELHOR CAMINHO", render(fresh(data), "data.txt"))

    def test_simulated_cps_overflow_is_reported(self):
        data = snapshot(cookies=1e308, cps=1e308, candidates=[])
        data["buildings"] = [building(0, "Alvo", 1.7e308, 1.7e308, amount=0),
                             building(1, "Banco", 1e308, 1e308, amount=0)]
        result = analyze_strategy(fresh(data))
        self.assertIn("intervalo numérico", result.warning)
        self.assertEqual(result.scenarios, ())

    def test_legacy_ascension_and_empty_ranking_are_unavailable(self):
        for field, value in (("schema_version", 1), ("on_ascend", True), ("buildings", [])):
            data = snapshot()
            data[field] = value
            self.assertIsNotNone(analyze_strategy(fresh(data)).warning)

    def test_display_explains_approximation_and_orders_paths(self):
        output = render(fresh(snapshot()), "data.txt")
        self.assertIn("ALVO MAIS EFICIENTE: Alvo", output)
        self.assertIn("current_cps_per_unit", output)
        self.assertIn("sem ΔCPS real, upgrades ou mudanças de buffs", output)
        self.assertIn("Banco → Alvo", output)
        self.assertIn("Economia de tempo em relação a esperar: 20s", output)
        strategy = output.split("Caminho até o alvo:")[1]
        self.assertLess(strategy.index("Comprar Banco primeiro"), strategy.index("Esperar"))


if __name__ == "__main__":
    unittest.main()
