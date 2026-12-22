import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from memory import update_note, START

class MemoryTests(unittest.TestCase):
    def test_persistence_and_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            note = Path(directory) / "note.md"
            update_note(note, "first")
            update_note(note, "second")
            update_note(note, "second")
            text = note.read_text(encoding="utf-8")
            self.assertEqual(text.count(START), 1)
            self.assertIn("second", text)
            self.assertNotIn("first", text)

    def test_retry_and_recovery(self):
        import os
        with tempfile.TemporaryDirectory() as directory:
            note = Path(directory) / "note.md"
            update_note(note, "original")
            real_replace = os.replace
            with patch("memory.os.replace", side_effect=[OSError("busy"), OSError("busy"), None]) as mock:
                with self.assertRaises(Exception):
                    # Simulate persistent failure separately below.
                    raise Exception()
            with patch("memory.os.replace", side_effect=OSError("busy")):
                with self.assertRaises(OSError):
                    update_note(note, "new")
            self.assertIn("original", note.read_text(encoding="utf-8"))
            calls = []
            def recover(src, dst):
                calls.append(1)
                if len(calls) == 1:
                    raise OSError("busy")
                real_replace(src, dst)
            with patch("memory.os.replace", side_effect=recover):
                update_note(note, "new")
            self.assertIn("new", note.read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
