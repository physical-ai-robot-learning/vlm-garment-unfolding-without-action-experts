"""Offline, image-space interpretation of two saved Qwen responses. Python 3.10+."""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data" / "proposal.json"


def locate(scene, frame, label):
    """A mark has meaning only in its own image. No depth or motor coordinates."""
    if type(label) is not int or str(label) not in scene[frame]["marks"]:
        raise ValueError(f"Unknown mark {label} in {frame}")
    x, y = scene[frame]["marks"][str(label)]
    w, h = scene[frame]["size"]
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError("Mark outside the source image")
    return {"view": frame, "mark": label, "pixel": [x, y]}


def interpret(scene):
    """Interpret this example's two-point branch. Never carry an old target forward."""
    plan = scene["survey"]["answer"]
    if plan["action"] != "fling" or plan["first"] not in ("left", "right"):
        raise ValueError("Expected a two-point spread proposal")
    if plan["a"] == plan["b"]:
        raise ValueError("Need two distinct points")
    points = [locate(scene, "survey", plan[k]) for k in ("a", "b")]
    free = "left" if plan["first"] == "right" else "right"
    refresh = scene["refresh"]
    if refresh["hand"] != free:
        raise ValueError("Refreshed view targets the occupied hand")
    chosen = refresh["answer"]["mark"]
    return {
        "initial_pair": points,
        "first_hand": plan["first"],
        "second_hand": free,
        "updated_target": locate(scene, "refresh", chosen),
    }


if __name__ == "__main__":
    print(json.dumps(interpret(json.loads(DATA.read_text(encoding="utf-8"))), indent=2))
