# testmap

Groups test cases into a few runs that share setup, and prints a road map. One Python file, no dependencies.

Load a TestRail export, Excel file or CSV (Excel needs `openpyxl`):

```
python load.py export.xlsx --out cases.json
```

Or read straight from TestRail (set `TESTRAIL_URL`, `TESTRAIL_USER`, `TESTRAIL_API_KEY`):

```
python source_testrail.py PROJECT_ID --suite SUITE_ID --out cases.json
```

Then map it:

```
python testmap.py sample-cases.json
python testmap.py cases.json --rules rules.json --max 6 --out roadmap.md
```

- Cases are placed in a stage by keyword rules (`rules.json`), then ordered by priority.
- Cases matching `run_alone` get their own run.
- Every case appears exactly once, and the tool stops if that is not true.
- The grouping is a draft made from keywords. Review it before testing.

`SKILL.md` lets an agent use it as a skill. The sample cases are invented.
