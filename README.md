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

The API readers follow each tool's documentation and are tested against local stand-ins, not real accounts.

Then map it:

```
python testmap.py sample-cases.json
python testmap.py cases.json --rules rules.json --max 6 --out roadmap.md
```

- Cases are placed in a stage by keyword rules (`rules.json`), then ordered by priority.
- Cases matching `run_alone` get their own run.
- What an agent learns about a project is kept in `.testmap/rules.json` there and applied automatically (see `SKILL.md`).
- Every case appears exactly once, and the tool stops if that is not true.
- The grouping is a draft made from keywords. Review it before testing.

`SKILL.md` lets an agent use it as a skill. The sample cases are invented.

## Automatic use

An agent picks the skill from its description, which is usually enough but not guaranteed. To make it a standing rule, add this line to your agent's instructions file (for Claude Code, `CLAUDE.md`):

```
Before doing any testing or verification, use the testmap skill.
```
