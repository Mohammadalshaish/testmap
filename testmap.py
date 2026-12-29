"""testmap: group test cases into scenarios and print a run road map.

Usage:  python testmap.py cases.json [--rules rules.json] [--max 6] [--out roadmap.md]

cases.json is a list of objects with: id, title, and optionally priority,
preconditions (list), steps (list), expected (text).
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

PRIORITY = {"high": 0, "medium": 1, "low": 2}


def text_of(case):
    parts = [case.get("title", ""), case.get("expected", "")]
    parts += case.get("preconditions", []) + case.get("steps", [])
    return " ".join(parts).lower()


def first_match(rules, text, default):
    for name, pattern in rules:
        if re.search(pattern, text):
            return name
    return default


def project_rules(start):
    """The nearest .testmap/rules.json at or above start: what was learned about this project."""
    for folder in [start, *start.parents]:
        found = folder / ".testmap" / "rules.json"
        if found.is_file():
            return found
    return None


def merge(base, learned):
    """Learned rules are matched before the defaults; the default run order is kept."""
    out = dict(base)
    out["order"] = [n for n, _ in base["stages"]]
    out["order"] += [n for n, _ in learned.get("stages", []) if n not in out["order"]]
    out["order"] = learned.get("order") or out["order"]
    for key in ("stages", "run_alone"):
        out[key] = learned.get(key, []) + base.get(key, [])
    out["split_by"] = learned.get("split_by", base.get("split_by", []))
    out["cases"] = learned.get("cases", {})
    return out


def split_key(case, rules):
    """Cases only share a run when they agree on every learned dimension (feature, user type, ...)."""
    text = text_of(case)
    return tuple(first_match(dimension, text, "") for dimension in rules.get("split_by", []))


def classify(case, rules):
    # The title says what a case is about; fall back to the full text.
    title, body = case.get("title", "").lower(), text_of(case)
    stage = first_match(rules["stages"], title, None) or first_match(rules["stages"], body, "other")
    alone = first_match(rules.get("run_alone", []), title, None)
    pinned = rules.get("cases", {}).get(case["id"], {})  # a correction for this one case
    return pinned.get("stage", stage), pinned.get("alone", alone)


def build(cases, rules, size):
    order = list(rules.get("order") or [name for name, _ in rules["stages"]])
    groups, alone = {}, []
    for case in cases:
        stage, reason = classify(case, rules)
        if stage not in order:
            order.append(stage)
        if reason:
            alone.append((stage, reason, case))
        else:
            groups.setdefault((stage, split_key(case, rules)), []).append(case)

    rank = lambda c: PRIORITY.get(c.get("priority", "medium"), 1)
    scenarios = []
    for stage in order:
        for (group_stage, key), members in sorted(groups.items()):
            if group_stage != stage:
                continue
            items = sorted(members, key=rank)
            label = " / ".join([stage] + [k for k in key if k])
            for start in range(0, len(items), size):
                scenarios.append((label, None, items[start:start + size]))
        scenarios += [(s, reason, [c]) for s, reason, c in alone if s == stage]
    return scenarios


def check_ids(cases):
    """Stop when two input cases share an id: their results could not be told apart."""
    seen, repeated = set(), []
    for case in cases:
        if case["id"] in seen and case["id"] not in repeated:
            repeated.append(case["id"])
        seen.add(case["id"])
    if repeated:
        sys.exit(f"error: duplicate case id: {', '.join(map(str, repeated))}")


def check_complete(cases, scenarios):
    """Stop unless every input case is in the plan exactly once."""
    covered = [c["id"] for _, _, items in scenarios for c in items]
    if sorted(covered) != sorted(c["id"] for c in cases):
        sys.exit("error: some cases were lost or duplicated")


def render(scenarios, total, millis):
    lines = ["# Test road map", "",
             f"{total} cases -> {len(scenarios)} runs (mapped in {millis:.1f} ms)", "",
             "| Run | Stage | Cases | Note |", "|---|---|---|---|"]
    for n, (stage, reason, items) in enumerate(scenarios, 1):
        ids = ", ".join(c["id"] for c in items)
        lines.append(f"| {n} | {stage} | {ids} | {'alone: ' + reason if reason else 'shared setup'} |")
    for n, (stage, _, items) in enumerate(scenarios, 1):
        lines += ["", f"## Run {n}: {stage}"]
        setup = list(dict.fromkeys(p for c in items for p in c.get("preconditions", [])))
        if setup:
            lines += ["", "Setup:"] + [f"- {p}" for p in setup]
        lines += ["", "Check (record one result per case):"]
        lines += [f"- [ ] {c['id']}: {c['title']}" for c in items]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cases")
    ap.add_argument("--rules", default=str(Path(__file__).with_name("rules.json")))
    ap.add_argument("--max", type=int, default=6, help="most cases in one run")
    ap.add_argument("--project", default=".", help="folder to look in (and above) for .testmap/rules.json")
    ap.add_argument("--out")
    args = ap.parse_args()
    if args.max < 1:
        ap.error("--max must be at least 1")

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    check_ids(cases)
    rules = json.loads(Path(args.rules).read_text(encoding="utf-8"))
    learned = project_rules(Path(args.project).resolve())
    if learned:
        rules = merge(rules, json.loads(learned.read_text(encoding="utf-8")))
        print(f"using learned rules: {learned}", file=sys.stderr)
    start = time.perf_counter()
    scenarios = build(cases, rules, args.max)
    millis = (time.perf_counter() - start) * 1000

    check_complete(cases, scenarios)
    report = render(scenarios, len(cases), millis)
    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
        print(report.split("## Run")[0].rstrip())
    else:
        print(report)


if __name__ == "__main__":
    main()
