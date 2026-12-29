---
name: testmap
description: Group many test cases into a few runs that share setup, and print a run road map. Use when asked to plan, speed up or combine test execution.
---

# testmap

1. Export the test cases to a JSON file: a list of `id`, `title`, `priority`, `preconditions`, `steps`, `expected`.
2. Run `python testmap.py cases.json --out roadmap.md`.
3. Read the road map. Adjust `rules.json` if cases landed in the wrong stage.
4. Execute run by run. Record one result and its evidence for **each case**, not one per run.

Cases that change shared settings or test security run alone, so one failure does not block others.
Keyword rules are a first draft: check the grouping before you rely on it.
