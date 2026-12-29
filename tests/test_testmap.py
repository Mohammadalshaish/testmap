"""Run from the repository folder:  python -m unittest discover tests"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import testmap

RULES = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))

SECURITY = [
    "SQL injection in the login field is rejected",
    "XSS script in profile name is escaped",
    "User cannot open another user's invoice by changing the ID",
    "Security: session token expires after logout",
    "Regular user has no permission to view the admin page",
    "PIN check cannot be bypassed",
    # more
    "CSRF token is required to change the email address",
    "Unauthorized API call returns an error",
    "Customer cannot download other customers' receipts",
    "Expired session sends the user back to the login page",
    "Account locks after five wrong passwords",
    "Path traversal in the file name is refused",
    "Changing the price in the request is detected as tampering",
    "Stored card details are encrypted",
]

ORDINARY = [
    "Login page loads",
    "User can change their profile name",
    "Session list shows the last login date",
    "Admin can open the settings page",
    "Description field accepts 500 characters",
    # more
    "Subscription renews on the same day each month",
    "User can send a message to another user",
    "Expired coupon shows a clear message",
    "Prescription list can be sorted by date",
    "Order number 401 opens the right order",
    "Report can be exported to a different account",
    "Blocked time slots are grey in the calendar",
    "Manuscript upload shows a progress bar",
]


def make(titles):
    return [{"id": f"T-{n}", "title": t} for n, t in enumerate(titles, 1)]


def run_tool(cases, learned=None):
    """Run the command line in an empty project folder and return what it printed."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "cases.json"
        path.write_text(json.dumps(cases), encoding="utf-8")
        if learned:
            (Path(folder) / ".testmap").mkdir()
            (Path(folder) / ".testmap" / "rules.json").write_text(json.dumps(learned), encoding="utf-8")
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["testmap.py", str(path), "--project", folder]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            testmap.main()
        return out.getvalue()


class SecurityRule(unittest.TestCase):
    def test_security_titles_run_alone(self):
        plan = testmap.build(make(SECURITY + ORDINARY), RULES, 6)
        runs = {c["title"]: (reason, len(items)) for _, reason, items in plan for c in items}
        for title in SECURITY:
            with self.subTest(title):
                self.assertEqual(runs[title], ("security check", 1))

    def test_ordinary_titles_are_not_security(self):
        for case in make(ORDINARY):
            with self.subTest(case["title"]):
                self.assertNotEqual(testmap.classify(case, RULES)[1], "security check")

    def test_only_the_title_counts(self):
        case = {"id": "T-1", "title": "Login page loads", "steps": ["Try SQL injection"]}
        self.assertIsNone(testmap.classify(case, RULES)[1])


class EveryCaseOnce(unittest.TestCase):
    def test_every_case_appears_exactly_once(self):
        cases = make((SECURITY + ORDINARY) * 5)
        for size in (1, 2, 6, 100):
            with self.subTest(size=size):
                plan = testmap.build(cases, RULES, size)
                ids = [c["id"] for _, _, items in plan for c in items]
                self.assertCountEqual(ids, [c["id"] for c in cases])

    def test_printed_plan_has_one_checkbox_per_case(self):
        report = run_tool(make(SECURITY + ORDINARY))
        for case in make(SECURITY + ORDINARY):
            self.assertEqual(report.count(f"- [ ] {case['id']}: "), 1)

    def test_stops_when_a_case_is_lost(self):
        lose = lambda cases, rules, size: [("other", None, cases[1:])]
        with mock.patch.object(testmap, "build", lose), self.assertRaisesRegex(SystemExit, "lost or duplicated"):
            run_tool(make(ORDINARY))

    def test_stops_when_a_case_is_planned_twice(self):
        repeat = lambda cases, rules, size: [("other", None, cases + cases[:1])]
        with mock.patch.object(testmap, "build", repeat), self.assertRaisesRegex(SystemExit, "lost or duplicated"):
            run_tool(make(ORDINARY))

    def test_stops_on_duplicate_input_ids_and_names_them(self):
        cases = make(ORDINARY) + [{"id": "T-2", "title": "A different case"}]
        with self.assertRaisesRegex(SystemExit, r"duplicate case id: T-2$"):
            run_tool(cases)


class LearnedRules(unittest.TestCase):
    CASES = [{"id": "A", "title": "admin: page loads"}, {"id": "B", "title": "guest: page loads"},
             {"id": "C", "title": "guest: page prints"}]

    def test_without_learned_rules_the_cases_share_a_run(self):
        self.assertIn("3 cases -> 1 runs", run_tool(self.CASES))

    def test_split_by_keeps_user_types_apart(self):
        report = run_tool(self.CASES, {"split_by": [[["admin", "^admin:"], ["guest", "^guest:"]]]})
        self.assertIn("| other / admin | A |", report)
        self.assertIn("| other / guest | B, C |", report)

    def test_run_alone_and_single_case_correction(self):
        report = run_tool(self.CASES, {"run_alone": [["slow", "prints"]], "cases": {"A": {"alone": "needs a reset"}}})
        self.assertIn("| C | alone: slow |", report)
        self.assertIn("| A | alone: needs a reset |", report)


if __name__ == "__main__":
    unittest.main()
