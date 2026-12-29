"""Load test cases straight from TestRail (API v2) into cases.json.

Set these environment variables first (never put the key in a file in the repo):
  TESTRAIL_URL      for example https://yourcompany.testrail.io
  TESTRAIL_USER     your login email
  TESTRAIL_API_KEY  from TestRail: My Settings > API Keys

Usage:  python source_testrail.py PROJECT_ID [--suite SUITE_ID] --out cases.json
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from load import lines
from source import OPENER  # does not follow redirects, so the key never reaches another address


def fetcher():
    try:
        base, user, key = (os.environ[n] for n in ("TESTRAIL_URL", "TESTRAIL_USER", "TESTRAIL_API_KEY"))
    except KeyError as missing:
        sys.exit(f"error: environment variable {missing} is not set")
    parts = urllib.parse.urlparse(base)
    if parts.scheme != "https" and parts.hostname != "127.0.0.1":
        sys.exit("error: TESTRAIL_URL must start with https://")
    auth = "Basic " + base64.b64encode(f"{user}:{key}".encode()).decode()

    def get(path):
        url = f"{base.rstrip('/')}/index.php?/api/v2/{path}"
        req = urllib.request.Request(url, headers={"Authorization": auth, "Content-Type": "application/json"})
        try:
            with OPENER.open(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f"error: TestRail answered {e.code} for {path}")
        except urllib.error.URLError as e:
            sys.exit(f"error: cannot reach TestRail: {e.reason}")

    return get


def all_cases(get, project, suite):
    path = f"get_cases/{project}" + (f"&suite_id={suite}" if suite else "")
    while path:
        page = get(path)
        if isinstance(page, list):  # older TestRail: one plain list
            yield from page
            return
        yield from page["cases"]
        nxt = (page.get("_links") or {}).get("next")
        path = nxt.split("/api/v2/", 1)[1] if nxt else None


def convert(case, priorities):
    name = priorities.get(case.get("priority_id"), "").lower()
    priority = "high" if name in ("critical", "high") else "low" if name == "low" else "medium"
    separated = case.get("custom_steps_separated") or []
    steps = [s for step in separated for s in lines(step.get("content") or "")] or lines(case.get("custom_steps") or "")
    expected = "\n".join(filter(None, (s.get("expected") for s in separated))) or case.get("custom_expected") or ""
    return {"id": f"C{case['id']}", "title": case["title"], "priority": priority,
            "preconditions": lines(case.get("custom_preconds") or ""), "steps": steps, "expected": expected}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("project", type=int)
    ap.add_argument("--suite", type=int)
    ap.add_argument("--out", default="cases.json")
    args = ap.parse_args()
    get = fetcher()
    priorities = {p["id"]: p["name"] for p in get("get_priorities")}
    cases = [convert(c, priorities) for c in all_cases(get, args.project, args.suite)]
    Path(args.out).write_text(json.dumps(cases, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(cases)} cases -> {args.out}; {sum(not c['steps'] for c in cases)} without steps")


if __name__ == "__main__":
    main()
