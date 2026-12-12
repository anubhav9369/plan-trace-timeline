import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from plan_trace_timeline import build_timeline, fmt_gap, load_trace, main, render_text

EXAMPLE = os.path.join(os.path.dirname(__file__), "..", "examples", "trace.jsonl")


def write_trace(rows):
    fh = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    for row in rows:
        fh.write(row if isinstance(row, str) else json.dumps(row))
        fh.write("\n")
    fh.close()
    return fh.name


class TimelineTest(unittest.TestCase):
    def test_example_counts(self):
        timeline = build_timeline(load_trace(EXAMPLE))
        self.assertEqual(timeline["total"], 8)
        self.assertEqual(timeline["steps"], ["s1", "s2", "s3"])

    def test_events_sorted_by_time(self):
        path = write_trace([
            {"step_id": "s2", "ts": "2026-12-10T10:00:00Z", "kind": "approve"},
            {"step_id": "s1", "ts": "2026-12-10T09:00:00Z", "kind": "propose"},
        ])
        timeline = build_timeline(load_trace(path))
        self.assertEqual([e["step_id"] for e in timeline["events"]], ["s1", "s2"])

    def test_first_event_has_no_gap(self):
        timeline = build_timeline(load_trace(EXAMPLE))
        self.assertIsNone(timeline["events"][0]["gap_seconds"])

    def test_gap_seconds_measured(self):
        timeline = build_timeline(load_trace(EXAMPLE))
        self.assertEqual(timeline["events"][1]["gap_seconds"], 270)

    def test_long_gaps_flagged(self):
        timeline = build_timeline(load_trace(EXAMPLE))
        self.assertEqual(len(timeline["long_gaps"]), 2)  # lunch wait + overnight

    def test_threshold_changes_flags(self):
        timeline = build_timeline(load_trace(EXAMPLE), gap_threshold=3 * 3600)
        self.assertEqual(len(timeline["long_gaps"]), 1)  # only overnight

    def test_span(self):
        timeline = build_timeline(load_trace(EXAMPLE))
        self.assertEqual(timeline["span_seconds"], 23 * 3600)

    def test_fmt_gap(self):
        self.assertEqual(fmt_gap(45), "45s")
        self.assertEqual(fmt_gap(270), "4m 30s")
        self.assertEqual(fmt_gap(8100), "2h 15m")

    def test_render_groups_by_day_and_flags(self):
        text = render_text(build_timeline(load_trace(EXAMPLE)))
        self.assertIn("2026-12-10", text)
        self.assertIn("2026-12-11", text)
        self.assertIn("<-- long gap", text)

    def test_missing_step_id_invalid(self):
        path = write_trace([{"ts": "2026-12-10T09:00:00Z"}])
        self.assertEqual(main([path]), 3)

    def test_bad_json_and_empty_invalid(self):
        self.assertEqual(main([write_trace(["not json"])]), 3)
        self.assertEqual(main([write_trace([])]), 3)

    def test_bad_gap_minutes_invalid(self):
        self.assertEqual(main([EXAMPLE, "--gap-minutes", "0"]), 3)


if __name__ == "__main__":
    unittest.main()
