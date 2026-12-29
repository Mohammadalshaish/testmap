---
name: testmap
description: Group test cases from any source (TestRail, Xray, Qase, repo files, Excel/CSV or an in-house tool) into a few runs that share setup, and print a run road map. Use when asked to test a ticket (for example "test ticket 3333"), or to plan, speed up or combine test execution.
---

# testmap

**When asked to test a ticket:** load that ticket's cases, map them, show the road map, then carry on testing in that order.
- A bare number like 3333: take the project prefix from the current project or conversation. If there is none, ask.
- The ticket has no cases: say so. This skill groups cases; it does not write them. Offer to write them first.
- No access to the test tool or tracker: say what is missing and how to connect it. Never invent cases.

0. **Work out the selection from the request.** Turn plain words into what the source needs: ticket keys, a JQL, a project and suite, a folder or a file. "The tickets ready for QA" or "this sprint" means looking them up in the issue tracker, if connected. "Everything about login" means using the source's search, or loading more and filtering by title.
   Before mapping, say what you selected and how many cases it has. Ask only if two readings would give different cases.
1. **Ask where the test cases live**, unless the user already said. Any tool is fine.
2. Load them into `cases.json`, in a local folder that is not committed. Keys and tokens go in environment variables that the user sets; never ask for them in chat.

   | Source | Command |
   |---|---|
   | TestRail | `python source_testrail.py PROJECT --suite SUITE` (`TESTRAIL_URL`, `TESTRAIL_USER`, `TESTRAIL_API_KEY`) |
   | Xray Cloud | `python source.py xray "JQL"` (`TESTMAP_XRAY_ID`, `TESTMAP_XRAY_SECRET`). One JQL can match at most 100 tests; pass several. |
   | Qase | `python source.py qase CODE` (`TESTMAP_QASE_TOKEN`). Check the project's priority numbers and pass `--priority-map`, or all cases are medium. |
   | Cases in a repository | `python source.py repo FOLDER` (`.feature` files, and `.md` files with a Steps heading) |
   | Any other tool with a JSON API | write a config like `api-example.json`, then `python source.py api config.json` |
   | An in-house tool (own sign-in, database, SDK) | copy `my_tool_template.py`, fill in `load()`, then `python source.py custom my_tool.py`. Offer to write it from the tool's API docs; keep secrets in environment variables. Only run a plug-in file that the user wrote or has read. |
   | Excel / CSV file | `python load.py file.xlsx` (needs a title column) |

   Add `--out cases.json` to each. If there is no API access, ask for a CSV or Excel export.
3. Check the printed count against the source, and report cases without steps.
4. Run `python testmap.py cases.json --out roadmap.md`.
5. Read the road map. Adjust `rules.json` if cases landed in the wrong stage.
6. Execute run by run. Record one result and its evidence for **each case**, not one per run.

Cases that change shared settings or test security run alone, so one failure does not block others.
Keyword rules are a first draft: check the grouping before you rely on it.
