"""load: turn a test case export (TestRail CSV, Excel or CSV) into cases.json.

Usage:  python load.py export.xlsx --out cases.json

Columns are matched by name, so extra columns are ignored. A row with no id and
no title continues the case above it (TestRail exports with separated steps).
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

COLUMNS = {
    "id": ["id", "case id", "test case id", "tc id", "key"],
    "title": ["title", "test case", "name", "summary", "scenario"],
    "priority": ["priority"],
    "preconditions": ["preconditions", "precondition", "pre-conditions"],
    "steps": ["steps", "steps (step)", "test steps", "steps to reproduce"],
    "expected": ["expected result", "expected", "steps (expected result)", "expected results"],
}


def rows_from(path, sheet=None):
    if path.suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as f:
            return [row for row in csv.reader(f)]
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            sys.exit("error: reading Excel needs openpyxl (pip install openpyxl), or save the sheet as CSV")
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = book[sheet] if sheet else book.worksheets[0]
        return [["" if v is None else str(v) for v in row] for row in ws.iter_rows(values_only=True)]
    sys.exit("error: give a .csv, .xlsx or .xlsm file")


def lines(value):
    return [re.sub(r"^\s*(\d+[.)]|[-*•])\s+", "", s).strip() for s in value.splitlines() if s.strip()]


def convert(rows):
    if not rows:
        sys.exit("error: the file is empty")
    header = [h.strip().lower() for h in rows[0]]
    col = {}
    for field, names in COLUMNS.items():
        for name in names:
            if name in header:
                col[field] = header.index(name)
                break
    if "title" not in col:
        sys.exit(f"error: no title column. Columns found: {', '.join(header)}")

    cases = []
    for row in rows[1:]:
        get = lambda f: row[col[f]].strip() if f in col and col[f] < len(row) else ""
        if not get("title") and not get("id"):
            if cases:
                cases[-1]["steps"] += lines(get("steps"))
                cases[-1]["expected"] = "\n".join(filter(None, [cases[-1]["expected"], get("expected")]))
            continue
        priority = get("priority").lower()
        priority = "high" if re.search("critical|high|p0|p1", priority) else "low" if re.search("low|p3|p4", priority) else "medium"
        cases.append({"id": get("id") or f"ROW-{len(cases) + 1}", "title": get("title"), "priority": priority,
                      "preconditions": lines(get("preconditions")), "steps": lines(get("steps")),
                      "expected": get("expected")})

    ids = [c["id"] for c in cases]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        sys.exit(f"error: repeated case ids: {', '.join(repeated[:10])}")
    return cases


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("export")
    ap.add_argument("--sheet", help="Excel sheet name (default: first)")
    ap.add_argument("--out", default="cases.json")
    args = ap.parse_args()
    cases = convert(rows_from(Path(args.export), args.sheet))
    Path(args.out).write_text(json.dumps(cases, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(cases)} cases -> {args.out}; {sum(not c['steps'] for c in cases)} without steps")


if __name__ == "__main__":
    main()
