"""Benchmark: how many setup changes does each test order need?

Run from the repository folder:  python benchmark/run.py

Setup change: counted each time a case needs different preconditions from the
case tested just before it; the first case counts as one.

The 425 cases are invented and shuffled with a fixed seed, so every run gives the
same counts. Only the build time depends on the computer. The two project rules
were written by hand for this data. No testing time is measured.
"""
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import testmap

SEED = 7
USERS = ["admin", "standard user", "read-only user", "guest"]
FEATURES = ["checkout", "reports", "profile", "invoices", "search"]
ACTIONS = ["shows the {f} page", "saves a change in {f}", "rejects an empty form in {f}", "filters the {f} list",
           "exports from {f}", "shows an error in {f} when offline", "keeps {f} data after refresh",
           "sorts the {f} table", "opens {f} settings", "shows the {f} dashboard"]

# The two project rules: keep user types apart, keep features apart.
PROJECT_RULES = {"split_by": [[[u, f"^{u}:"] for u in USERS], [[f, f] for f in FEATURES]]}


def generate():
    rng = random.Random(SEED)
    rows = [(u, f, f"{a.format(f=f)} {device}") for u in USERS for f in FEATURES for a in ACTIONS
            for device in ("on desktop", "on mobile")]
    rows += [(u, f, f"{f} access check cannot be bypassed") for u in USERS for f in FEATURES]
    rows += [("admin", f, f"turning {f} off hides it") for f in FEATURES]
    rng.shuffle(rows)
    return [{"id": f"D-{n}", "title": f"{u}: {title}", "priority": rng.choice(["high", "medium", "low"]),
             "preconditions": [f"Logged in as {u}", f"{f} enabled"], "steps": ["Do it"], "expected": "Works"}
            for n, (u, f, title) in enumerate(rows, 1)]


def setup_changes(cases):
    changes, current = 0, None
    for case in cases:
        if case["preconditions"] != current:
            changes, current = changes + 1, case["preconditions"]
    return changes


def main():
    cases = generate()
    default = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
    print(f"{len(cases)} generated cases, {len({tuple(c['preconditions']) for c in cases})} different setups, seed {SEED}\n")
    print(f"{'Order':<30}{'Setup changes':>14}{'Runs':>6}{'Mixed runs':>12}{'Build time':>12}")
    print(f"{'As listed (random)':<30}{setup_changes(cases):>14}{'-':>6}{'-':>12}{'-':>12}")
    for name, rules in (("Default rules", default), ("Default + 2 project rules", testmap.merge(default, PROJECT_RULES))):
        start = time.perf_counter()
        plan = testmap.build(cases, rules, 6)
        seconds = time.perf_counter() - start
        testmap.check_complete(cases, plan)
        order = [c for _, _, items in plan for c in items]
        mixed = sum(setup_changes(items) > 1 for _, _, items in plan)
        print(f"{name:<30}{setup_changes(order):>14}{len(plan):>6}{mixed:>12}{seconds:>10.3f} s")
    print("\nMixed runs: runs whose cases do not all need the same setup.")


if __name__ == "__main__":
    main()
