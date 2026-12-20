"""Rebuild run-level counts from the public list of cycle indices. Python 3.10+."""
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median, quantiles

EVENTS = ("round", "approach", "close", "ok_left", "ok_right", "miss", "lift", "lay", "back", "release")
COUNTS = ("right_first", "left_first", "invalid", "other", "point_id", "no_marks")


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


def parse_events(row):
    n = int(row["cycles"])
    events = {k: list(map(int, row[k].split())) for k in EVENTS}
    for key, indices in events.items():
        if indices != sorted(set(indices)) or any(i < 0 or i >= n for i in indices):
            raise ValueError(f"Invalid {key} events in {row['case']}")
    return events


def rounds(row, events):
    edges = [0, *events["round"], int(row["cycles"])]
    for start, stop in zip(edges, edges[1:]):
        if start < stop:
            yield {k: [i for i in v if start <= i < stop] for k, v in events.items()}


def approval_gaps(segment):
    """One value per qualifying release, using its last qualifying lift.

    Distances are differences of logged row indices, not durations or model ages.
    """
    for end in segment["release"]:
        for lift in reversed(segment["lift"]):
            if lift >= end or not all(any(lift <= i < end for i in segment[k])
                                      for k in ("lay", "back")):
                continue
            left = [i for i in segment["ok_left"] if i < lift]
            right = [i for i in segment["ok_right"] if i < lift]
            if left and right:
                yield abs(left[-1] - right[-1])
                break


def analyze(row):
    """Count a run once per criterion, regardless of the number of rounds."""
    events = parse_events(row)
    out = Counter(accepted=1, cycles=int(row["cycles"]), release_events=len(events["release"]))
    for key in ("approach", "close", "miss", "lift", "lay", "back", "release"):
        out[key + "_runs"] = int(bool(events[key]))
    out["either_runs"] = int(bool(events["ok_left"] or events["ok_right"]))
    out["both_same_round_runs"] = out["chain_runs"] = 0
    for segment in rounds(row, events):
        if not segment["ok_left"] or not segment["ok_right"]:
            continue
        out["both_same_round_runs"] = 1
        if next(approval_gaps(segment), None) is not None:
            out["chain_runs"] = 1
    return out


def wrist_audit():
    rows = read("observations")
    setup = read("scoring")[0]
    threshold = float(setup["threshold"])
    if len(rows) != int(setup["queries"]) or len({r["group"] for r in rows}) != int(setup["source_runs"]):
        raise ValueError("Inconsistent wrist benchmark size")
    counts = {hand: Counter() for hand in ("left", "right")}
    groups = set()
    for r in rows:
        c = counts[r["hand"]]
        c["total"] += 1
        label = r["reference"]
        if label == "uncertain":
            c["uncertain"] += 1
            continue
        if label not in ("held", "empty"):
            raise ValueError("Invalid reference label")
        groups.add(r["group"])
        held = float(r["score"]) >= threshold
        c[("t" if held == (label == "held") else "f") + ("p" if held else "n")] += 1
    for ref in read("wrist"):
        for k in ("total", "uncertain", "tp", "tn", "fp", "fn"):
            if counts[ref["hand"]][k] != int(ref[k]):
                raise ValueError(f"Check wrist {k}")
    times = [float(r["wall_ms"]) for r in rows]
    summary = dict(scored_runs=len(groups), p50_ms=round(median(times), 4),
                   p95_ms=round(quantiles(times, n=100, method="inclusive")[94], 4))
    if any(float(setup[k]) != v for k, v in summary.items()):
        raise ValueError("Check scored groups or latency")
    return dict(by_hand={h: {k: c[k] for k in ("total", "uncertain", "tp", "tn", "fp", "fn")}
                         for h, c in counts.items()}, **summary)


def audit():
    records = read("events")
    if len({r["case"] for r in records}) != len(records):
        raise ValueError("Duplicate run ID")
    dates = {}
    for expected in read("runs"):
        day = expected["date"].replace("-", "")
        actual = Counter()
        for r in records:
            if r["day"] == day:
                actual.update(analyze(r))
        for k, v in actual.items():
            if v != int(expected[k]):
                raise ValueError(f"Check {day} / {k}")
        dates[day] = actual
    if sum(d["accepted"] for d in dates.values()) != len(records):
        raise ValueError("A recording has an unknown day")
    gaps = [g for row in records for segment in rounds(row, parse_events(row))
            for g in approval_gaps(segment)]
    return {"dates": dates, "wrist": wrist_audit(),
            "planner_events": {k: sum(int(r[k]) for r in records) for k in COUNTS},
            "qualifying_releases": len(gaps),
            "approval_gap_rows": {"min": min(gaps), "median": median(gaps), "max": max(gaps)}
            if gaps else None}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
