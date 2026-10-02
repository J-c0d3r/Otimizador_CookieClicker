import copy
from dataclasses import replace
import unittest
from unittest.mock import patch

from cookie_clicker_optimizer.cli import main
from cookie_clicker_optimizer.display import render
from cookie_clicker_optimizer.formatting import format_number, format_seconds, format_duration, SUFFIXES
from cookie_clicker_optimizer.optimizer import RankingError, rank_buildings, validate_ranking
from cookie_clicker_optimizer.reader import ReadResult
from cookie_clicker_optimizer.schema import SnapshotError, validate_snapshot
from test_optimizer import building, snapshot


class FormattingTests(unittest.TestCase):
    def test_requested_examples_and_decimal_comma(self):
        for number, expected in [(1324235440, "1,324 B"), (140875468, "140,875 M"),
                                 (17614702, "17,615 M"), (1000, "1,000 K"),
                                 (1e12, "1,000 T"), (12.3456, "12,346"), (0, "0,000")]:
            with self.subTest(number=number):
                self.assertEqual(format_number(number), expected)

    def test_all_suffixes_and_rounding_boundary(self):
        for index, suffix in enumerate(SUFFIXES[1:], 1):
            self.assertEqual(format_number(1000 ** index), f"1,000 {suffix}")
        self.assertEqual(format_number(999999.6), "1,000 M")
        self.assertEqual(format_number(999.9996), "1,000 K")
        self.assertEqual(format_number(-1324235440), "-1,324 B")

    def test_scientific_fallback_and_invalid_numbers(self):
        self.assertEqual(format_number(1e36), "1,000e+36")
        self.assertEqual(format_number(0.0001), "1,000e-04")
        for function in (format_number, format_seconds, format_duration):
            for value in (float("inf"), float("nan")):
                with self.assertRaises(ValueError):
                    function(value)

    def test_human_time_examples_and_carry(self):
        for seconds, expected in [(1153.949, "19m 14s"), (4618.418, "1h 16m 58s"),
                                  (59.5, "1m 0s"), (3599.9, "1h 0s"),
                                  (86399.9, "1d 0s"), (90061, "1d 1h 1m 1s"),
                                  (0.49, "0s"), (0.5, "1s"), (0, "0s")]:
            with self.subTest(seconds=seconds):
                self.assertEqual(format_duration(seconds), expected)
        self.assertEqual(format_seconds(1153.949), "1.153,949")
        self.assertEqual(format_seconds(4618.418), "4.618,418")
        with self.assertRaises(ValueError):
            format_duration(-1)


class ConsistencyTests(unittest.TestCase):
    def test_zero_and_negative_price_rejected(self):
        for price in (0, -1):
            data = snapshot()
            data["buildings"][0]["next_price"] = price
            with self.assertRaises(SnapshotError):
                validate_snapshot(data)
            output = render(ReadResult(data, 1, False, None), "data.txt")
            self.assertIn("AVISO: Ranking suspenso", output)
            self.assertNotIn("MAIS EFICIENTE AGORA", output)

    def test_total_cps_tolerance_and_inconsistency(self):
        data = snapshot()
        data["buildings"][0]["current_total_cps"] *= 1 + 1e-10
        validate_snapshot(data)
        data["buildings"][0]["current_total_cps"] *= 1.01
        with self.assertRaisesRegex(SnapshotError, "CPS total inconsistente"):
            validate_snapshot(data)
        self.assertIn("CPS total inconsistente", render(ReadResult(data, 1, False, None), "data.txt"))

    def test_corrupted_efficiency_or_order_suppresses_recommendation(self):
        data = snapshot()
        good = rank_buildings(data)
        for bad in ([replace(good[0], efficiency=1), good[1]], list(reversed(good)),
                    [replace(good[0], current_cps_per_unit=0), good[1]],
                    [replace(good[0], next_price=good[0].next_price + 1), good[1]],
                    [replace(good[0], efficiency=float("nan")), good[1]], [good[0]],
                    [good[0], good[0]]):
            with self.subTest(ranking=bad):
                with self.assertRaises(RankingError):
                    validate_ranking(data, bad)
                with patch("cookie_clicker_optimizer.display.rank_buildings", return_value=bad):
                    output = render(ReadResult(data, 1, False, None), "data.txt")
                self.assertIn("AVISO: Ranking suspenso", output)
                self.assertNotIn("MAIS EFICIENTE AGORA", output)

    def test_precision_and_bank_never_change_order(self):
        data = snapshot()
        # Different exact efficiencies intentionally display as the same three-decimal text.
        data["buildings"] = [building(1, "Cheap", 1.0000002, 1),
                             building(2, "Expensive", 1000.0001, 1000)]
        data["cookies"] = 2
        original = copy.deepcopy(data)
        ranking = rank_buildings(data)
        self.assertEqual([item.id for item in ranking], [2, 1])
        self.assertEqual(ranking[0].efficiency, 1000.0001 / 1000)
        output = render(ReadResult(data, 1, False, None), "data.txt")
        first_row = next(line for line in output.splitlines() if line.startswith("> Expensive"))
        second_row = next(line for line in output.splitlines() if line.startswith("  Cheap"))
        self.assertIn("FALTA SALDO", first_row)
        self.assertIn("COMPRÁVEL", second_row)
        self.assertEqual(data, original)
        data["cookies"] = 1000.0001
        self.assertEqual([item.id for item in rank_buildings(data)], [2, 1])
        output = render(ReadResult(data, 1, False, None), "data.txt")
        self.assertIn("COMPRÁVEL", next(line for line in output.splitlines() if line.startswith("> Expensive")))

    def test_default_cli_polls_every_second(self):
        with patch("cookie_clicker_optimizer.cli.SnapshotReader") as reader, \
                patch("cookie_clicker_optimizer.cli.time.sleep", side_effect=KeyboardInterrupt) as sleep, \
                patch("builtins.print"):
            reader.return_value.read.return_value = ReadResult(snapshot(), 1, False, None)
            self.assertEqual(main(["--file", "unused.txt", "--no-clear"]), 0)
            sleep.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
