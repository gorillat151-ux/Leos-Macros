import json
import os
from pathlib import Path
import tempfile
from drag_worker import KEYS
from crosshair import DEFAULT_CROSSHAIR

PATH = Path(__file__).resolve().parent.parent / "config" / "settings.json"

DEFAULTS = dict(
    trigger="e",
    select="ä",
    enabled=True,
    overlay=True,
    clock=True,
    elapsed=True,
    counter=False,
    builds=True,
    wood=0,
    stone=0,
    metal=0,
    material_regions=[
        [0.8911458333333333, 0.6472222222222223, 0.0375, 0.08981481481481482],
        [0.928125, 0.6620370370370371, 0.0234375, 0.07314814814814814],
        [0.953125, 0.6648148148148149, 0.0328125, 0.06666666666666667],
    ],
    position="Top left",
    delay_ms=16,
    crosshair={
        "enabled": True,
        "shape": "Cross",
        "size": 4,
        "thickness": 2,
        "gap": 3,
        "outline": True,
        "outline_thickness": 1,
        "outline_color": "#aa0003",
        "color": "#ffffff",
        "opacity": 1.0,
        "center_dot": False,
        "center_dot_size": 2,
        "rotation": 0,
        "offset_x": 0,
        "offset_y": 0,
    },
)

POSITIONS = ("Top left", "Top right", "Bottom left", "Bottom right")


def _validate_crosshair(data) -> dict:
    result = DEFAULT_CROSSHAIR.copy()
    if not isinstance(data, dict):
        return result
    if isinstance(data.get("enabled"), bool):
        result["enabled"] = data["enabled"]
    if data.get("shape") in (
        "Cross", "Dot", "Circle", "Cross + Dot", "T-Shape", "Plus Thin", "Chevron"
    ):
        result["shape"] = data["shape"]
    for key, lo, hi in (
        ("size", 1, 80),
        ("thickness", 1, 20),
        ("gap", 0, 40),
        ("outline_thickness", 0, 8),
        ("center_dot_size", 1, 12),
        ("rotation", 0, 359),
        ("offset_x", -200, 200),
        ("offset_y", -200, 200),
    ):
        v = data.get(key)
        if type(v) is int and lo <= v <= hi:
            result[key] = v
    if isinstance(data.get("outline"), bool):
        result["outline"] = data["outline"]
    if isinstance(data.get("center_dot"), bool):
        result["center_dot"] = data["center_dot"]
    for key in ("color", "outline_color"):
        c = data.get(key)
        if isinstance(c, str) and c.startswith("#") and len(c) in (4, 7, 9):
            result[key] = c
    op = data.get("opacity")
    if isinstance(op, (int, float)) and 0.0 <= float(op) <= 1.0:
        result["opacity"] = float(op)
    return result


def validate(data):
    result = {
        "trigger": DEFAULTS["trigger"],
        "select": DEFAULTS["select"],
        "enabled": DEFAULTS["enabled"],
        "overlay": DEFAULTS["overlay"],
        "clock": DEFAULTS["clock"],
        "elapsed": DEFAULTS["elapsed"],
        "counter": DEFAULTS["counter"],
        "builds": DEFAULTS["builds"],
        "wood": DEFAULTS["wood"],
        "stone": DEFAULTS["stone"],
        "metal": DEFAULTS["metal"],
        "material_regions": [region.copy() for region in DEFAULTS["material_regions"]],
        "position": DEFAULTS["position"],
        "delay_ms": DEFAULTS["delay_ms"],
        "crosshair": DEFAULTS["crosshair"].copy(),
    }
    if not isinstance(data, dict):
        return result

    for key in ("trigger", "select"):
        if data.get(key) in KEYS:
            result[key] = data[key]
    for key in ("enabled", "overlay", "clock", "elapsed", "counter", "builds"):
        if isinstance(data.get(key), bool):
            result[key] = data[key]
    for key in ("wood", "stone", "metal"):
        value = data.get(key)
        if type(value) is int and 0 <= value <= 9999:
            result[key] = value
    regions = data.get("material_regions")
    if isinstance(regions, list) and len(regions) == 3:
        if all(isinstance(r, list) and len(r) == 4
               and all(type(v) in (float, int) and 0 <= v <= 1 for v in r)
               and r[2] > 0 and r[3] > 0 and r[0] + r[2] <= 1.00001
               and r[1] + r[3] <= 1.00001 for r in regions):
            result["material_regions"] = regions
    delay = data.get("delay_ms")
    if type(delay) is int and 0 <= delay <= 80:
        result["delay_ms"] = delay
    if data.get("position") in POSITIONS:
        result["position"] = data["position"]
    if result["trigger"] == result["select"]:
        result["trigger"], result["select"] = "e", "ä"

    result["crosshair"] = _validate_crosshair(data.get("crosshair", DEFAULTS["crosshair"]))
    return result


def load():
    try:
        return validate(json.loads(PATH.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError):
        return validate({})


def save(settings):
    PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=PATH.parent, delete=False
        ) as file:
            temp = Path(file.name)
            json.dump(validate(settings), file, indent=2, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, PATH)
    finally:
        if temp:
            temp.unlink(missing_ok=True)
