"""Plug in your own test management tool: copy this file and fill in load().

Run:  python source.py custom my_tool.py [any arguments] --out cases.json

load() may use anything: your API, database, SDK or files. Return a list of dicts.
"title" and a unique "id" are required; the rest is optional. "preconditions" and
"steps" may be a list or text with one item per line. Read secrets from
environment variables, never write them here.
"""


def load(args):
    return [
        {"id": "MT-1", "title": "Example case", "priority": "high",
         "preconditions": ["A user exists"], "steps": ["Open", "Save"], "expected": "Saved"},
    ]
