"""Recompute the published aggregates and replay symbolic actions. Pure Python 3.10+."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path

DATA = Path(__file__).parent / "data"


def read(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def counts(table, except_key):
    rows = read(table)
    columns = rows[0].keys() - {except_key}
    return {k: sum(int(r[k]) for r in rows) for k in sorted(columns)}


def metrics():
    runs = counts("runs", "date")
    w = counts("wrist", "hand")
    n = w["tp"] + w["tn"] + w["fp"] + w["fn"]
    if w["total"] != n + w["uncertain"]:
        raise ValueError("Wrist labels do not partition the samples")
    if not (runs["chain_runs"] <= runs["release_runs"] <= runs["accepted"]):
        raise ValueError("Inconsistent run counts")
    return {
        "archive": runs,
        "wrist": dict(w, scored=n, coverage=n / w["total"],
                      accuracy=(w["tp"] + w["tn"]) / n,
                      recall=w["tp"] / (w["tp"] + w["fn"]),
                      specificity=w["tn"] / (w["tn"] + w["fp"])),
    }


@dataclass(frozen=True)
class Observation:
    left: str
    right: str
    # Supplied geometric context. The public trace has no robot coordinates.
    phase: str
    age: float
    visible: bool = True
    operator_review: bool = False


def intent(o: Observation, max_age: float = 2.0) -> str:
    """Educational discrete planner. No actuator or network interface."""
    if o.operator_review:
        return "pause for review"
    if not isfinite(max_age) or max_age <= 0:
        raise ValueError("max_age must be finite and positive")
    if not o.visible or not isfinite(o.age) or not 0 <= o.age <= max_age:
        return "request a fresh view"
    if o.phase not in {"acquire", "raised", "supported", "released"}:
        return "request geometry"
    if {o.left, o.right} - {"holding", "empty"}:
        return "request a fresh view"
    held = [side for side in ("left", "right") if getattr(o, side) == "holding"]
    if o.phase == "released":
        return "inspect the result" if not held else "review residual contact"
    if len(held) < 2 and o.phase != "acquire":
        return "review possible slip"
    if not held:
        return "locate a first grasp"
    if len(held) == 1:
        free = "left" if held[0] == "right" else "right"
        return f"retain {held[0]} and locate {free}"
    return {"acquire": "check the pair before spreading",
            "raised": "plan a supported return",
            "supported": "propose release for review"}[o.phase]


def replay(max_age=2.0, review_at=None):
    for r in read("example"):
        evidence = Observation(
            r["left_label"], r["right_label"], r["context"],
            float(r["evidence_age_s"]), operator_review=int(r["log_index"]) == review_at,
        )
        yield {"s": float(r["relative_s"]), "recorded": r["event"],
               "reference_intent": intent(evidence, max_age)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-age", type=float, default=2.0, help="offline evidence age limit in seconds")
    parser.add_argument("--review-at", type=int, help="intercept one log index for a human check")
    opts = parser.parse_args()
    print(json.dumps({"metrics": metrics(), "trace": list(replay(opts.max_age, opts.review_at))}, indent=2))
