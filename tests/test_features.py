"""Offline behavior checks for shortlist selection, snapshots and local review."""
import csv
import json
import unittest

import test_workflow as workflow
from generate_report import build_html
from prospect_data import normalize_report, prepare_history, read_state
from report_exports import build_markdown
from shortlist_snapshot import compare, snapshot


class SelectionTests(unittest.TestCase):
    def test_limit_applies_after_history_and_does_not_consume_unshown_prospects(self):
        data = normalize_report(workflow.fixture())
        state = None
        for n, expected in enumerate(data["prospects"], 1):
            report, state = prepare_history(data, state, new_only=bool(state), limit=1)
            self.assertEqual([p["id"] for p in report["prospects"]], [expected["id"]])
            self.assertEqual(len(state["prospects"]), n)
        report, state = prepare_history(data, state, new_only=True, limit=1)
        self.assertEqual(report["prospects"], [])

    def test_host_cap_uses_source_hosts_after_route_and_stage(self):
        raw = workflow.fixture()
        raw["prospects"][0]["source_url"] = "https://www.example.com/post"
        raw["prospects"][2]["source_url"] = "https://forum.example.com/topic"
        data = normalize_report(raw)
        report, state = prepare_history(data, None, max_per_host=1)
        self.assertEqual([p["score"] for p in report["prospects"]], [90, 59])
        report, _ = prepare_history(data, None, max_per_host=1, require_route=True,
                                    stages=["Problem aware"], min_score=72)
        self.assertEqual([p["score"] for p in report["prospects"]], [72])
        self.assertFalse(report["patterns"])
        self.assertNotIn("Northside", build_markdown(report))

    def test_guide_escapes_text_and_rejects_bad_input(self):
        raw = workflow.fixture()
        raw["prospects"][0]["interview_questions"] = ["<img src=x> [test](x)"]
        report = normalize_report(raw)
        for builder in (build_html, build_markdown):
            self.assertIn("&lt;img", builder(report))
            self.assertNotIn("<img", builder(report))
        for bad in ("question", [None], ["  "]):
            raw["prospects"][0]["interview_questions"] = bad
            with self.assertRaises(ValueError):
                normalize_report(raw)

    def test_comparison_rejects_wrong_scope_dates_and_malformed_rows(self):
        data = normalize_report(workflow.fixture())
        current = snapshot(data)
        for field, value in (("project_key", "other"), ("demo", False), ("generated_at", "2026-07-13"),
                             ("records", {"bad": 1}), ("snapshot_version", 5)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(data, {**current, field: value}, current)
        wrong = snapshot(data)
        next(iter(wrong["records"].values()))["score"] = True
        with self.assertRaises(ValueError):
            compare(data, wrong, current)


class FeatureCLI(workflow.CLIHelpers, unittest.TestCase):
    def history(self, *args, **kwargs):
        return self.run_cli("prospect_history.py", "--state", self.state, *args, **kwargs)

    def test_order_consistent_across_exports_without_history(self):
        raw = workflow.fixture()
        raw["prospects"][1]["signal_date"] = raw["generated_at"]
        self.input.write_text(json.dumps(raw))
        self.run_cli("generate_report.py", self.input, self.folder / "now.md",
                     "--html", self.folder / "now.html", "--csv", self.folder / "now.csv",
                     "--sort-by", "recent", "--stage", "High intent", "--stage", "Problem aware")
        for ext in ("html", "md"):
            text = (self.folder / ("now." + ext)).read_text()
            self.assertLess(text.index("harbor-yoga/payment-question"), text.index("northside/billing-question"))
        with (self.folder / "now.csv").open(newline="") as stream:
            _, first, second, last = list(csv.DictReader(stream))
        self.assertEqual([first["score"], second["score"], last["score"]], ["72", "90", "59"])
        self.assertEqual(second["rank"], "P2")
        self.assertIn("renewal", second["interview_questions"])
        self.assertFalse(self.state.exists())

    def test_bad_filter_or_snapshot_path_has_no_side_effects(self):
        for flag, value in (("--min-score", "49"), ("--min-score", "101"), ("--limit", "0"),
                            ("--max-per-host", "-1"), ("--stage", "other"),
                            ("--snapshot", self.input), ("--snapshot", self.state)):
            output = self.folder / "bad.md"
            self.run_cli("generate_report.py", self.input, output, "--state", self.state,
                         flag, value, success=False)
            self.assertFalse(output.exists())
            self.assertFalse(self.state.exists())

    def test_snapshot_uses_only_selected_records_and_reports_real_changes(self):
        baseline = self.folder / "previous.json"
        self.generate("first.md", "--snapshot", baseline, "--limit", 2)
        text = baseline.read_text()
        self.assertEqual(len(json.loads(text)["records"]), 2)
        for private in ("opener", "source_url", "Northside", "feedback", "interview_questions"):
            self.assertNotIn(private, text)
        raw = workflow.fixture()
        a, b, c = raw["prospects"]
        a["dimensions"]["timing"] = 3
        a["stage"] = "Problem aware"
        a["contact_route"] = {"status": "not_found", "note": "Removed"}
        a["dimensions"]["reachability"] = 1
        raw.update(prospects=[a, c], patterns=[])
        self.input.write_text(json.dumps(raw))
        self.generate("next.md", "--compare", baseline, "--csv", self.folder / "next.csv",
                      "--html", self.folder / "next.html")
        for ext in ("md", "html", "csv"):
            report = (self.folder / ("next." + ext)).read_text()
            self.assertIn("score 90 → 77", report)
            self.assertIn("route no longer verified", report)
            self.assertIn("Added to this shortlist", report)
            if ext != "csv":
                self.assertIn("1 added, 1 changed, 0 unchanged, 1 absent", report)
        self.assertEqual(text, baseline.read_text())
        self.assertNotIn('"change"', self.state.read_text())

    def test_invalid_baseline_does_not_update_history(self):
        self.generate()
        old = self.state.read_bytes()
        output = self.folder / "invalid.md"
        self.run_cli("generate_report.py", self.input, output, "--state", self.state,
                     "--compare", self.folder / "report.md", success=False)
        self.assertEqual(self.state.read_bytes(), old)
        self.assertFalse(output.exists())

    def test_compare_two_saved_snapshots_without_touching_state(self):
        one, two = self.folder / "one.json", self.folder / "two.json"
        self.generate("first.md", "--snapshot", one)
        self.generate("second.md", "--snapshot", two, "--require-route")
        before = self.state.read_bytes()
        result = json.loads(self.run_cli("shortlist_snapshot.py", one, two).stdout)
        self.assertTrue(result["demo"])
        self.assertEqual(len(result["absent"]), 1)
        self.assertEqual(list(result["changes"].values()), ["No tracked changes"] * 2)
        two.write_text("null")
        self.run_cli("shortlist_snapshot.py", one, two, success=False)
        self.assertEqual(self.state.read_bytes(), before)

    def test_review_queue_preserves_feedback_tags_and_contact_status(self):
        self.generate()
        a, b, c = read_state(self.state)["prospects"]
        self.history("tag", a, "pilot", "pilot", "local")
        self.history("tag", a, "--remove", "local")
        self.history("review", a, "2026-08-03")
        self.history("review", b, "2026-08-02")
        self.history("feedback", a, "keep", "--reason", "Fit")
        self.generate("refresh.md")
        self.history("status", b, "replied")
        old = self.state.read_bytes()
        rows = json.loads(self.history("queue", "--due-by", "2026-08-03").stdout)["queue"]
        self.assertEqual([row["id"] for row in rows], [b, a])
        self.assertEqual(rows[1]["tags"], ["pilot"])
        args = ("queue", "--status", "new", "--tag", "pilot", "--feedback", "keep")
        self.assertEqual(json.loads(self.history(*args).stdout)["queue"], [rows[1]])
        stats = json.loads(self.history("stats").stdout)["stats"]
        self.assertEqual(stats["by_status"], {"new": 2, "replied": 1})
        self.assertEqual(stats["by_tag"], {"pilot": 1})
        self.assertEqual(stats["scheduled_reviews"], 2)
        self.assertEqual(stats["current_status_by_source_type"]["Fictional public forum"]["replied"], 1)
        self.history("review", b, "2026-02-29", success=False)
        self.history("tag", c, "  ", success=False)
        self.assertEqual(old, self.state.read_bytes())
        self.history("review", b, "clear")
        self.assertEqual(json.loads(self.history("queue", "--due-by", "2026-08-02").stdout)["queue"], [])
        self.assertEqual(read_state(self.state)["prospects"][b]["status"], "replied")
