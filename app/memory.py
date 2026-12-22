"""Update the project's Obsidian note with an explicitly supplied summary."""
from pathlib import Path
import os
import tempfile
import time

VAULT = Path(__file__).resolve().parent.parent / "Obsidian Memory"
NOTE = VAULT / "Fortnite Drag.md"
START = "<!-- drag-session:start -->"
END = "<!-- drag-session:end -->"

def update_note(path, summary):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        temporary = None
        try:
            old = path.read_text(encoding="utf-8-sig") if path.exists() else "# Fortnite Drag\n"
            block = f"{START}\n{summary.strip()}\n{END}"
            if START in old and END in old:
                before, rest = old.split(START, 1)
                _, after = rest.split(END, 1)
                new = before + block + after
            else:
                new = old.rstrip() + "\n\n" + block + "\n"
            if new == old:
                return
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(new)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(0.1 * (attempt + 1))
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

if __name__ == "__main__":
    import sys
    update_note(NOTE, sys.stdin.read())
    print(NOTE)
