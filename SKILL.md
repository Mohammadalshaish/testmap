---
name: testmap
description: Group many test cases from TestRail or Excel/CSV into a few runs that share setup, and print a run road map. Use when asked to plan, speed up or combine test execution.
---

# testmap

1. **Ask where the test cases come from**, unless the user already said: TestRail or an Excel/CSV file.
2. Load them into `cases.json`, in a local folder that is not committed:
   - **TestRail:** read it directly. Ask for the project id (and suite id), then `python source_testrail.py PROJECT --suite SUITE --out cases.json`. It needs `TESTRAIL_URL`, `TESTRAIL_USER` and `TESTRAIL_API_KEY` set as environment variables; ask the user to set them, never to paste the key in chat. If there is no API access, use a CSV export with `load.py`.
   - **Excel / CSV:** ask for the file path (and sheet name if not the first), then `python load.py file.xlsx --out cases.json`. It needs a title column.
3. Check the printed count against the source, and report cases without steps.
4. Run `python testmap.py cases.json --out roadmap.md`.
5. Read the road map. Adjust `rules.json` if cases landed in the wrong stage.
6. Execute run by run. Record one result and its evidence for **each case**, not one per run.

Cases that change shared settings or test security run alone, so one failure does not block others.
Keyword rules are a first draft: check the grouping before you rely on it.
