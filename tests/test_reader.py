import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cookie_clicker_optimizer.cli import main
from cookie_clicker_optimizer.display import render
from cookie_clicker_optimizer.paths import parse_library_paths
from cookie_clicker_optimizer.reader import SnapshotReader
from cookie_clicker_optimizer.schema import SnapshotError, validate_snapshot


def snapshot():
    return {
        "schema_version": 1, "game_version": "2.053", "exported_at_ms": 100000,
        "cookies": 1234.5, "cps": 12.3, "on_ascend": False,
        "buildings": [{"id": 0, "name": "Cursor", "display_name": "Cursor",
                       "amount": 3, "next_price": 23}],
        "upgrades": [{"id": 1, "name": "Upgrade", "display_name": "Melhoria",
                      "price": 1500, "pool": ""}],
    }


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "data.txt"
        self.reader = SnapshotReader(self.path)

    def write(self, data=None):
        self.path.write_text(json.dumps(snapshot() if data is None else data), encoding="utf-8")

    def test_missing_file_then_recovery(self):
        self.assertIsNone(self.reader.read(now=100).snapshot)
        self.write()
        result = self.reader.read(now=101)
        self.assertIsNone(result.error)
        self.assertFalse(result.stale)
        self.assertEqual(result.snapshot["cookies"], 1234.5)

    def test_partial_write_keeps_cache_and_recovers(self):
        self.write()
        self.reader.read(now=100)
        self.path.write_text('{"schema_version":', encoding="utf-8")
        result = self.reader.read(now=102)
        self.assertIsNotNone(result.error)
        self.assertEqual(result.snapshot["cps"], 12.3)
        self.assertIn("cache", render(result, self.path))
        self.write()
        self.assertIsNone(self.reader.read(now=103).error)

    def test_cache_becomes_stale_when_file_disappears(self):
        self.write()
        self.reader.read(now=100)
        self.path.unlink()
        result = self.reader.read(now=111)
        self.assertTrue(result.stale)
        self.assertIn("DADOS ANTIGOS", render(result, self.path))

    def test_old_file_detected_even_on_first_read(self):
        self.write()
        self.assertTrue(self.reader.read(now=120).stale)

    def test_inconsistent_v2_suspends_ranking_then_recovers(self):
        from test_optimizer import snapshot as v2_snapshot
        data = v2_snapshot()
        self.write(data)
        self.reader.read(now=100)
        data["buildings"][0]["current_total_cps"] *= 2
        self.write(data)
        result = self.reader.read(now=101)
        self.assertIn("CPS total inconsistente", result.error)
        output = render(result, self.path)
        self.assertIn("Ranking suspenso", output)
        self.assertNotIn("MAIS EFICIENTE AGORA", output)
        self.write(v2_snapshot())
        result = self.reader.read(now=102)
        self.assertIsNone(result.error)
        self.assertIn("MAIS EFICIENTE AGORA", render(result, self.path))

    def test_freshness_limit_and_future_timestamp_suspend_v2_ranking(self):
        from test_optimizer import snapshot as v2_snapshot
        self.write(v2_snapshot())
        for now in (110.001, 90):
            result = self.reader.read(now=now)
            self.assertIn("Ranking suspenso", render(result, self.path))
        self.assertFalse(self.reader.read(now=110).stale)

    def test_future_timestamp_is_not_fresh(self):
        self.write()
        result = self.reader.read(now=90)
        self.assertTrue(result.stale)
        self.assertIn("futuro", result.error)

    def test_invalid_utf8_and_permission_error(self):
        self.path.write_bytes(b"\xff")
        self.assertIsNotNone(self.reader.read(now=100).error)
        with patch.object(Path, "read_text", side_effect=PermissionError("temporário")):
            self.assertIsNotNone(self.reader.read(now=100).error)

    def test_invalid_schema_does_not_replace_valid_cache(self):
        self.write()
        self.reader.read(now=100)
        invalid = snapshot()
        invalid["schema_version"] = 99
        self.write(invalid)
        result = self.reader.read(now=101)
        self.assertIn("incompatíveis", result.error)
        self.assertEqual(result.snapshot["schema_version"], 1)

    def test_once_returns_failure_for_missing_or_stale_data(self):
        with patch("builtins.print"):
            self.assertEqual(main(["--file", str(self.path), "--once"]), 1)
            self.write()
            self.assertEqual(main(["--file", str(self.path), "--once"]), 1)
            with patch("cookie_clicker_optimizer.reader.time.time", return_value=101):
                self.assertEqual(main(["--file", str(self.path), "--once"]), 0)


class ContractTests(unittest.TestCase):
    def test_reject_bad_numbers_and_missing_fields(self):
        for value in (None, True, -1, float("nan"), float("inf"), "123", 10**400):
            with self.subTest(value=value):
                data = snapshot()
                data["cookies"] = value
                with self.assertRaises(SnapshotError):
                    validate_snapshot(data)

    def test_empty_store_supported(self):
        data = snapshot()
        data["upgrades"] = []
        self.assertEqual(validate_snapshot(data)["upgrades"], [])

    def test_duplicate_building_rejected(self):
        data = snapshot()
        data["buildings"] *= 2
        with self.assertRaises(SnapshotError):
            validate_snapshot(data)

    def test_steam_library_windows_paths(self):
        text = r'"libraryfolders" { "0" { "path" "E:\\SteamLibrary" } }'
        self.assertEqual(parse_library_paths(text), [Path(r"E:\SteamLibrary")])

    @unittest.skipUnless(shutil.which("node"), "Node opcional não disponível")
    def test_actual_mod_output_matches_python_contract(self):
        script = Path(__file__).with_name("test_mod.cjs")
        output = subprocess.check_output(["node", str(script), "--snapshot"], encoding="utf-8")
        data = validate_snapshot(json.loads(output))
        self.assertEqual(data["buildings"][0]["next_price"], 17)
        self.assertEqual(data["upgrades"][0]["price"], 456)
        self.assertEqual(data["schema_version"], 2)
        self.assertEqual(data["buildings"][0]["current_cps_per_unit"], 4)
        self.assertEqual(data["buildings"][0]["current_total_cps"], 12)
        self.assertTrue(data["buildings"][0]["unlocked"])


if __name__ == "__main__":
    unittest.main()
