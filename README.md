# plan-trace-timeline

See an approval run as a timeline — what happened, in what order,
how long the human took between steps, and where the run stalled.

A long run leaves one big `trace.jsonl` (the format from
[`plan-trace`](https://github.com/anubhav9369/plan-trace): one JSON
event per line with `step_id`, `ts`, `modality`, `kind`, `ref`,
`note`). Raw JSONL hides the shape of the run. This tool sorts the
events by time, groups them by day, shows the elapsed time since
the previous event, and flags gaps longer than a threshold — the
places where someone was waiting, or the run sat idle overnight.

## Usage

```bash
python3 plan_trace_timeline.py <trace.jsonl> [--gap-minutes N] [--json] [--out FILE]
```

| Flag | Does ... |
|---|---|
| `--gap-minutes N` | flag gaps longer than N minutes (default 60) |
| `--json` | print the timeline as JSON instead of text |
| `--out FILE` | write the output to a file instead of stdout |

Exit codes: `0` = rendered, `3` = INVALID input (missing file, bad
JSON, event missing `step_id` / `ts`, unparseable `ts`, empty
trace, non-positive `--gap-minutes`).

## Example

`examples/trace.jsonl` holds one run of 8 events across 3 steps and
2 days, with a 2h 15m wait for the s2 approval and an overnight gap
before the next-day review. `examples/timeline.txt` is its output:

```bash
python3 plan_trace_timeline.py examples/trace.jsonl
```

```text
Timeline: 8 events, 3 steps, span 23h 00m

2026-12-10
  09:00:00  s1     propose   text   [plan.md] -- draft the summary
  09:04:30  s1     approve   text   (+4m 30s) -- looks right
  ...
  11:20:00  s2     approve   audio  (+2h 15m) -- approved after lunch  <-- long gap
```

Part of the trustworthy-agentic-AI trace tooling for BRJP26100123
(explainable plans, human-in-the-loop approval, audit traces).
