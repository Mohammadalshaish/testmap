# testmap: stop setting up the same test twenty-five times

Every tester knows this day. You open a ticket, find twenty-something test cases, and start at the top. Case 1 needs an admin, so you log in as admin and open the settings. Case 2 needs a normal user, so you log out. Case 3 needs the admin again. By lunchtime you have typed the same password eleven times, switched the same toggle back and forth, and tested surprisingly little.

The cases are usually fine. The **order** is the problem.

`testmap` is a small tool, packaged as an agent skill, that reads your test cases, groups the ones that can share a setup, runs the ones that look risky alone, and hands you a road map: what to run first, what to set up, and which cases each run covers.

It is a few hundred lines of Python with no required dependencies.

---

## What it looks like

```
python testmap.py sample-cases.json
```

```
# Test road map

7 cases -> 5 runs

| Run | Stage      | Cases    | Note                            |
|-----|------------|----------|---------------------------------|
| 1   | settings   | S-1, S-2 | shared setup                    |
| 2   | login-page | S-3, S-4 | shared setup                    |
| 3   | sign-in    | S-5      | shared setup                    |
| 4   | sign-in    | S-7      | alone: changes shared settings  |
| 5   | other      | S-6      | alone: security check           |
```

Under the table, each run lists its setup once, then a checkbox for every case. You record the results; the tool does not.

One rule matters more than the grouping: **you still record one result for every case.** Combining setup is fine. Combining verdicts is how bugs hide.

---

## Bring your own test cases

Teams keep cases in very different places, so the tool is not tied to one product.

| Where your cases live | How they are read |
|---|---|
| TestRail | its API |
| Xray Cloud | its API, selected with JQL |
| Qase | its API |
| Your repository | `.feature` files, and Markdown files with a Steps heading |
| Excel or CSV | the file itself |
| Any tool with a simple JSON API | a small config file |
| Your own in-house tool | a plug-in: you write one `load()` function |

Keys and tokens are read from environment variables. They never go into a file in the repository, and you should never paste them into a chat.

The plug-in is the important one. Plenty of teams have a home-grown tool with its own sign-in and its own ideas about paging. Copy `my_tool_template.py`, return a list of cases with an id and a title, and everything else just works.

```python
def load(args):
    return [{"id": "MT-1", "title": "Example case", "priority": "high",
             "preconditions": ["A user exists"], "steps": ["Open", "Save"], "expected": "Saved"}]
```

---

## As an agent skill

Drop the folder into your agent's skills directory (for Claude Code, `~/.claude/skills/testmap`). Then ask for testing the way you normally would:

- "test ticket 3333"
- "can you verify that the new password reset works"
- "QA the last release before we ship it"

The skill tells the agent to work out what you mean, fetch the cases, show the road map, and then test in that order. In a first check, each testing request we tried in a fresh session picked up the skill, including one written in Arabic, and a plain question about testing theory correctly did not.

The agent decides when to use a skill, so this is very likely rather than guaranteed. If you want a standing rule, add one line to your instructions file:

```
Before doing any testing or verification, use the testmap skill.
```

---

## It gets to know your project

Keyword grouping is a blunt instrument. In our benchmark of 425 invented cases, the default rules made 93 runs, and 68 of them mixed cases that need different setups. On paper that looks efficient. In practice it saves nothing.

So the tool keeps what is learned about each project in a `.testmap` folder:

- `rules.json`: what to keep apart, such as feature or user type, plus corrections for single cases
- `notes.md`: why each rule exists

The skill asks the agent to read your notes, docs and any search tool it has before mapping, and to write back what turned out to be wrong after testing. The script applies the rules automatically.

With two project rules (keep user types apart, keep features apart), the same cases became **125 runs**, and none of them mixed setups. More runs, and a far better plan.

This is not model training. It is two files you can open, read, argue with and delete.

---

## What we measured, and what we did not

We counted **setup changes**: one each time a case needs different preconditions from the case tested just before it, with the first case counting as one. On 425 invented cases in random order:

| Order | Setup changes |
|---|---|
| As listed (random) | 402 |
| Default rules only | 408 |
| Default rules plus two project rules (user type, feature) | 85 |

Run it yourself: `python benchmark/run.py`. Building the plan took about 0.01 seconds. Fetching from your tool takes as long as your tool takes.

Read those numbers with care. The default rules alone did not help. We wrote the two project rules by hand for this data. And with only 20 different setups in it, a list already sorted by setup would need just 20 changes; testmap needs more because it also orders by stage and runs risky cases alone.

We have **not** measured how much testing time it saves, so we will not give you a percentage. The saving comes from doing shared setup once. Expect more from it when setup is slow (creating users, funding accounts, changing configuration) and little when every case needs its own world.

If you measure it, we would love to hear the number, especially if it is disappointing.

---

## Honest limits

- It does not run tests or decide pass and fail. You or your agent do.
- It matches words, not meaning. Risky cases, such as security checks, are found by keywords in the title and can be missed, so review the road map before you trust it.
- The TestRail, Xray and Qase readers follow the public documentation and are tested against local stand-ins, not real accounts. Expect to fix something on first real use.
- Qase priorities are numbers, so pass `--priority-map`, or every case counts as medium.
- One Xray search can match at most 100 tests.
- The default rules are written for web applications in English. Change `rules.json` to fit yours.

---

## Try it

```
git clone https://github.com/Mohammadalshaish/testmap
cd testmap
python testmap.py sample-cases.json
```

Then point it at a ticket of your own and see whether the order it suggests is better than the one you would have followed. If it is not, open the road map, find the run that is wrong, and tell it why. That is the whole idea.

Built with Claude Code.
