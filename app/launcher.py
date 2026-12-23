import sys
import traceback
from pathlib import Path
import ctypes

root = Path(__file__).resolve().parent.parent
log = root / "logs" / "startup.log"
log.parent.mkdir(parents=True, exist_ok=True)
with log.open("a", encoding="utf-8", buffering=1) as stream:
    sys.stdout = stream
    sys.stderr = stream
    try:
        from main import main
        result = main()
    except Exception:
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(None, f"Start fehlgeschlagen. Details: {log}", "Fortnite Drag", 0x10)
        result = 1
sys.exit(result)
