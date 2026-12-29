"""Load test cases straight from where they live into cases.json.

  python source.py repo FOLDER                      .feature and .md files in a repository
  python source.py qase PROJECT_CODE                needs TESTMAP_QASE_TOKEN
  python source.py xray "project = ABC" [more JQL]  needs TESTMAP_XRAY_ID and TESTMAP_XRAY_SECRET
  python source.py api config.json                  any tool with a simple JSON API
  python source.py custom my_tool.py [args]         your own tool, see my_tool_template.py

Add --out cases.json. TestRail has source_testrail.py; Excel/CSV files use load.py.
"""
import argparse
import importlib.util
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from load import lines


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # never carry credentials to another address
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def call(url, headers=None, body=None):
    parts = urllib.parse.urlparse(url)
    if parts.scheme != "https" and parts.hostname != "127.0.0.1":
        sys.exit(f"error: only https addresses are allowed: {parts.scheme}://{parts.hostname}")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with OPENER.open(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"error: {parts.hostname} answered {e.code} for {parts.path}")
    except urllib.error.URLError as e:
        sys.exit(f"error: cannot reach {parts.hostname}: {e.reason}")


def env(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"error: environment variable {name} is not set")
    return value


def case(cid, title, priority="", preconditions=(), steps=(), expected=""):
    p = str(priority or "").lower()
    p = "high" if re.search("blocker|critical|highest|high|p0|p1", p) else "low" if re.search("low|trivial|p3|p4", p) else "medium"
    as_list = lambda v: lines(v) if isinstance(v, str) else [str(x) for x in (v or []) if x]
    return {"id": str(cid), "title": str(title or ""), "priority": p, "preconditions": as_list(preconditions),
            "steps": as_list(steps), "expected": str(expected or "")}


# ---- files in a repository -------------------------------------------------

def from_feature(path, name):
    out, background, current, tags, part, feature_tags = [], [], None, [], None, []
    in_background = False
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        head = re.match(r"(Feature|Background|Scenario Outline|Scenario Template|Scenario|Example|Examples|Rule):\s*(.*)", line)
        if line.startswith("@"):
            tags += line.split()
        elif head:
            kind = head.group(1)
            if kind == "Feature":
                feature_tags, tags = tags, []
            elif kind == "Background":
                current, in_background = None, True
            elif kind.startswith("Scenario") or kind == "Example":
                priority = " ".join(feature_tags + tags)
                current = case(f"{name}:{len(out) + 1}", head.group(2), priority, background)
                out.append(current)
                tags, part, in_background = [], None, False
            else:
                part = None
        else:
            step = re.match(r"(Given|When|Then|And|But|\*)\s+(.*)", line)
            if not step:
                continue
            word, text = step.groups()
            part = {"Given": "preconditions", "When": "steps", "Then": "expected"}.get(word, part)
            if in_background:
                background.append(text)
            elif current is not None:
                if part == "expected":
                    current["expected"] = "\n".join(filter(None, [current["expected"], text]))
                else:
                    current[part or "steps"].append(text)
    return out


def from_markdown(path, name):
    title, section, parts = "", None, {"preconditions": [], "steps": [], "expected": []}
    priority = ""
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        head = re.match(r"(#+)\s+(.*)", line)
        if head:
            word = head.group(2).strip().lower()
            section = ("preconditions" if word.startswith("precondition") else "steps" if "steps" in word
                       else "expected" if word.startswith("expected") else None)
            if not title and len(head.group(1)) == 1:
                title = head.group(2).strip()
        elif section:
            parts[section].append(line)
        found = re.match(r"\s*(tags|priority)\s*:\s*(.*)", line, re.I)
        if found:
            priority += " " + found.group(2)
    if not any(s.strip() for s in parts["steps"]):
        return []  # not a test case (README, notes)
    text = {k: "\n".join(v).strip() for k, v in parts.items()}
    return [case(name, title or path.stem, priority, text["preconditions"], text["steps"], text["expected"])]


def repo(folder):
    root = Path(folder)
    if not root.is_dir():
        sys.exit(f"error: not a folder: {folder}")
    out = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if not path.is_file() or any(p.startswith(".") or p == "node_modules" for p in rel.parts):
            continue
        if path.suffix == ".feature":
            out += from_feature(path, rel.as_posix())
        elif path.suffix == ".md":
            out += from_markdown(path, rel.as_posix())
    return out


# ---- test management tools -------------------------------------------------

def qase(code, priority_map):
    base = os.environ.get("TESTMAP_QASE_URL", "https://api.qase.io")
    headers = {"Token": env("TESTMAP_QASE_TOKEN")}
    names = dict(pair.split("=") for pair in priority_map.split(",")) if priority_map else {}
    out, offset = [], 0
    while True:
        result = call(f"{base}/v1/case/{urllib.parse.quote(code)}?limit=100&offset={offset}", headers)["result"]
        for c in result["entities"]:
            steps = c.get("steps") or []
            out.append(case(f"{code}-{c['id']}", c["title"], names.get(str(c.get("priority"))), c.get("preconditions") or "",
                            [s.get("action") for s in steps],
                            "\n".join(filter(None, (s.get("expected_result") for s in steps)))))
        offset += len(result["entities"])
        if not result["entities"] or offset >= result.get("filtered", result["total"]):
            return out


XRAY_QUERY = """query($jql: String, $start: Int) { getTests(jql: $jql, limit: 100, start: $start) {
  total results { issueId gherkin unstructured steps { action data result }
    preconditions(limit: 20) { results { definition } }
    jira(fields: ["key", "summary", "priority"]) } } }"""


def xray(queries):
    base = os.environ.get("TESTMAP_XRAY_URL", "https://xray.cloud.getxray.app")
    token = call(f"{base}/api/v2/authenticate", body={"client_id": env("TESTMAP_XRAY_ID"), "client_secret": env("TESTMAP_XRAY_SECRET")})
    out = {}
    for jql in queries:
        start = 0
        while True:
            reply = call(f"{base}/api/v2/graphql", {"Authorization": f"Bearer {token}"},
                         {"query": XRAY_QUERY, "variables": {"jql": jql, "start": start}})
            if reply.get("errors"):
                sys.exit(f"error: Xray: {reply['errors'][0].get('message')}")
            page = reply["data"]["getTests"]
            for t in page["results"]:
                jira = t.get("jira") or {}
                steps = t.get("steps") or []
                text = t.get("gherkin") or t.get("unstructured") or ""
                cid = jira.get("key") or t["issueId"]
                out[cid] = case(cid, jira.get("summary"), (jira.get("priority") or {}).get("name"),
                                [p.get("definition") for p in (t.get("preconditions") or {}).get("results", [])],
                                [" ".join(filter(None, (s.get("action"), s.get("data")))) for s in steps] or text,
                                "\n".join(filter(None, (s.get("result") for s in steps))))
            start += len(page["results"])
            if not page["results"] or start >= page["total"]:
                break
    return list(out.values())


# ---- anything else ---------------------------------------------------------

def dig(data, dotted):
    for key in dotted.split(".") if dotted else []:
        data = data.get(key) if isinstance(data, dict) else None
    return data


def api(config_path):
    """config: url, headers, items, next, fields. ${TESTMAP_...} in headers is read from the environment."""
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    headers = {k: re.sub(r"\$\{(TESTMAP_\w+)\}", lambda m: env(m.group(1)), v) for k, v in cfg.get("headers", {}).items()}
    fields, url, out, seen = cfg["fields"], cfg["url"], [], set()
    host = urllib.parse.urlparse(url).netloc
    while url and url not in seen:
        seen.add(url)
        page = call(url, headers)
        items = dig(page, cfg.get("items", ""))
        if not isinstance(items, list):
            sys.exit("error: 'items' in the config does not point to a list")
        for item in items:
            get = lambda f: dig(item, fields[f]) if f in fields else None
            out.append(case(get("id"), get("title"), get("priority"), get("preconditions"), get("steps"), get("expected")))
        nxt = dig(page, cfg["next"]) if cfg.get("next") else None
        url = urllib.parse.urljoin(url, nxt) if nxt else None
        if url and urllib.parse.urlparse(url).netloc != host:
            sys.exit("error: the next page points to another host")
    return out


# ---- your own tool ---------------------------------------------------------

def custom(path, args):
    """Run load(args) from a Python file that the user wrote. It runs with their rights."""
    spec = importlib.util.spec_from_file_location("testmap_custom", path)
    if spec is None or not Path(path).is_file():
        sys.exit(f"error: not a Python file: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [case(c.get("id"), c.get("title"), c.get("priority"), c.get("preconditions"), c.get("steps"), c.get("expected"))
            for c in module.load(args)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("kind", choices=["repo", "qase", "xray", "api", "custom"])
    ap.add_argument("target", nargs="+")
    ap.add_argument("--priority-map", help="qase only, for example 1=high,2=medium,3=low (check your project)")
    ap.add_argument("--out", default="cases.json")
    args = ap.parse_args()
    first = args.target[0]
    cases = {"repo": lambda: repo(first), "qase": lambda: qase(first, args.priority_map),
             "xray": lambda: xray(args.target), "api": lambda: api(first), "custom": lambda: custom(first, args.target[1:])}[args.kind]()
    if not cases:
        sys.exit("error: no test cases found")
    ids = [c["id"] for c in cases]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated or "None" in ids or not all(c["title"] for c in cases):
        sys.exit(f"error: every case needs a title and a unique id. Repeated or missing: {', '.join(repeated[:10])}")
    Path(args.out).write_text(json.dumps(cases, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(cases)} cases -> {args.out}; {sum(not c['steps'] for c in cases)} without steps")


if __name__ == "__main__":
    main()
