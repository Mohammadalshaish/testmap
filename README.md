# testmap

Groups test cases into a few runs that share setup, and prints a road map. One Python file, no dependencies.

Load cases from where they live, then map them. See the table in `SKILL.md`.

```
python source.py repo tests/            # .feature and .md files
python source.py xray "project = ABC"
python source.py qase CODE
python source.py api my-tool.json       # any JSON API, see api-example.json
python source.py custom my_tool.py      # your own tool, see my_tool_template.py
python source_testrail.py 1 --suite 2
python load.py export.xlsx              # Excel needs openpyxl
```

The TestRail, Xray and Qase readers follow each tool's documentation and are tested against local stand-ins, not real accounts.

Then map it:

```
python testmap.py sample-cases.json
python testmap.py cases.json --rules rules.json --max 6 --out roadmap.md
```

- Cases are placed in a stage by keyword rules (`rules.json`), then ordered by priority.
- Cases matching `run_alone` get their own run. Risky cases, such as security checks, are found by keywords in the **title** only, so some are missed ("Viewer cannot delete a project" is one) and some ordinary cases are marked by mistake. Review the plan, and correct single cases in `.testmap/rules.json`: `{"cases": {"ID": {"alone": "security check"}}}`, or `"alone": ""` to undo a mark.
- What an agent learns about a project is kept in `.testmap/rules.json` there and applied automatically (see `SKILL.md`).
- Every case appears exactly once, and the tool stops if that is not true. It also stops if two cases have the same id.
- Each case has its own checkbox. You record the result; the tool does not record results.
- The grouping is a draft made from keywords. Review it before testing.

`SKILL.md` lets an agent use it as a skill. The sample cases are invented.

## Benchmark

```
python benchmark/run.py
```

A **setup change** is counted each time a case needs different preconditions from the case tested just before it; the first case counts as one.

425 invented cases, shuffled with a fixed seed:

| Order | Setup changes |
|---|---|
| As listed (random) | 402 |
| Default rules only | 408 |
| Default rules plus two project rules (user type, feature) | 85 |

Building the plan took about 0.01 seconds; that depends on your computer.

- The default rules alone did not help here: 68 of their 93 runs mixed different setups. The gain came from the two project rules, which were written by hand for this data.
- The cases have only 20 different setups, so a list already sorted by setup would need 20 changes. testmap needs more because it also orders by stage and runs risky cases alone.
- This counts setup changes, not testing time.

## Tests

```
python -m unittest discover tests
```

## Automatic use

An agent picks the skill from its description, which is usually enough but not guaranteed. To make it a standing rule, add this line to your agent's instructions file (for Claude Code, `CLAUDE.md`):

```
Before doing any testing or verification, use the testmap skill.
```
