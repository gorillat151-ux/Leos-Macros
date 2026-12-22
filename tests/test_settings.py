import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import settings_store as store

class SettingsTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(store, "PATH", Path(folder) / "settings.json"):
            data = store.validate({
                "trigger": "f",
                "select": "g",
                "overlay": False,
                "position": "Top right",
            })
            store.save(data)
            loaded = store.load()
            self.assertEqual(loaded["trigger"], "f")
            self.assertEqual(loaded["select"], "g")
            self.assertEqual(loaded["overlay"], False)
            self.assertEqual(loaded["position"], "Top right")
            self.assertIn("crosshair", loaded)

    def test_invalid_and_corrupt(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(store, "PATH", Path(folder) / "settings.json"):
            store.PATH.write_text("{", encoding="utf-8")
            loaded = store.load()
            self.assertEqual(loaded["trigger"], store.DEFAULTS["trigger"])
            self.assertEqual(store.validate({"trigger": "e", "select": "e"})["select"], "ä")

    def test_crosshair_defaults(self):
        data = store.validate({})
        self.assertIn("shape", data["crosshair"])
        self.assertEqual(data["crosshair"]["shape"], "Cross")

if __name__ == "__main__":
    unittest.main()
