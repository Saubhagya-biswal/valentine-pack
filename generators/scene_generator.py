"""Spot-the-difference and hidden-object puzzles (exact positions kept as data)."""


def _overlap(a, b, gap=0.0):
    return (a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2 < (a["r"] + b["r"] + gap) ** 2


def build_differences(props, count):
    """Every prop has x, y, r (panel units), 'a' and 'b'. a != b means a difference."""
    diffs = [p for p in props if p["a"] != p["b"]]
    if len(diffs) != count:
        raise ValueError(f"Expected {count} differences, data has {len(diffs)}")
    for i, p in enumerate(diffs):
        for q in diffs[i + 1:]:
            if _overlap(p, q):
                raise ValueError(f"Differences {p['kind']} and {q['kind']} overlap")
    return {"props": props, "solution": [{"kind": p["kind"], "x": p["x"], "y": p["y"], "r": p.get("spot", p["r"])} for p in diffs]}


def build_hidden_objects(objects, count, width, height, safe=4):
    """Object x, y are fractions of the scene. Returned in scene units."""
    placed = [{"x": o["x"] * width, "y": o["y"] * height, "r": o["r"], "rot": o.get("rot", 0)} for o in objects]
    if len(placed) != count:
        raise ValueError(f"Expected {count} objects, data has {len(placed)}")
    for i, p in enumerate(placed):
        if not (p["r"] + safe <= p["x"] <= width - p["r"] - safe and p["r"] + safe <= p["y"] <= height - p["r"] - safe):
            raise ValueError(f"Object {i + 1} is too close to the edge")
        for q in placed[i + 1:]:
            if _overlap(p, q, 6):
                raise ValueError("Hidden objects overlap")
    return {"objects": placed, "width": width, "height": height}
