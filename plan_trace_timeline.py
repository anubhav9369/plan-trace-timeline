#!/usr/bin/env python3
"""Render an approval trace as a chronological timeline.

Reads a trace.jsonl (one JSON event per line: step_id, ts, modality,
kind, ref, note) and prints the run as a human-readable timeline:
events in time order, elapsed time since the previous event, and a
flag on gaps longer than a threshold -- the places where a human was
probably waiting, or the run stalled.

Exit codes: 0 = rendered, 3 = INVALID input.
"""
import argparse
import json
import sys
from datetime import datetime, timezone


def parse_ts(value):
    if not isinstance(value, str):
        raise ValueError("ts must be a string")
    text = value.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def load_trace(path):
    events = []
    with open(path, encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {lineno}: bad JSON ({exc.msg})")
            if not isinstance(event, dict):
                raise ValueError(f"line {lineno}: event is not an object")
            for field in ("step_id", "ts"):
                if not event.get(field):
                    raise ValueError(f"line {lineno}: missing {field}")
            try:
                event["_dt"] = parse_ts(event["ts"])
            except ValueError:
                raise ValueError(f"line {lineno}: bad ts {event['ts']!r}")
            events.append(event)
    if not events:
        raise ValueError("empty trace")
    return events


def fmt_gap(seconds):
    seconds = int(round(seconds))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60:02d}s"
    return f"{seconds // 3600}h {(seconds % 3600) // 60:02d}m"


def build_timeline(events, gap_threshold=3600):
    ordered = sorted(events, key=lambda e: e["_dt"])
    rows, gaps = [], []
    prev = None
    for event in ordered:
        gap = None if prev is None else (event["_dt"] - prev).total_seconds()
        long_gap = gap is not None and gap > gap_threshold
        if long_gap:
            gaps.append({"step_id": event["step_id"], "ts": event["ts"],
                         "gap_seconds": int(gap)})
        rows.append({
            "ts": event["ts"], "step_id": event["step_id"],
            "kind": event.get("kind") or "-", "modality": event.get("modality") or "-",
            "ref": event.get("ref"), "note": event.get("note") or "",
            "gap_seconds": None if gap is None else int(gap),
            "long_gap": long_gap,
        })
        prev = event["_dt"]
    span = (ordered[-1]["_dt"] - ordered[0]["_dt"]).total_seconds()
    return {"events": rows, "long_gaps": gaps,
            "total": len(rows), "span_seconds": int(span),
            "gap_threshold_seconds": gap_threshold,
            "steps": sorted({e["step_id"] for e in ordered})}


def render_text(timeline):
    lines = [f"Timeline: {timeline['total']} events, "
             f"{len(timeline['steps'])} steps, span {fmt_gap(timeline['span_seconds'])}"]
    current_day = None
    for row in timeline["events"]:
        day = row["ts"][:10]
        if day != current_day:
            lines.append(f"\n{day}")
            current_day = day
        gap = "" if row["gap_seconds"] is None else f" (+{fmt_gap(row['gap_seconds'])})"
        flag = "  <-- long gap" if row["long_gap"] else ""
        ref = f" [{row['ref']}]" if row["ref"] else ""
        note = f" -- {row['note']}" if row["note"] else ""
        lines.append(f"  {row['ts'][11:19]}  {row['step_id']:<6} "
                     f"{row['kind']:<9} {row['modality']:<6}{gap}{ref}{note}{flag}")
    lines.append(f"\nLong gaps (>{fmt_gap(timeline['gap_threshold_seconds'])}): "
                 f"{len(timeline['long_gaps'])}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace")
    parser.add_argument("--gap-minutes", type=float, default=60,
                        help="flag gaps longer than this many minutes (default 60)")
    parser.add_argument("--json", action="store_true", help="print timeline as JSON")
    parser.add_argument("--out", help="write output to this file instead of stdout")
    args = parser.parse_args(argv)
    if args.gap_minutes <= 0:
        print("INVALID: --gap-minutes must be positive", file=sys.stderr)
        return 3
    try:
        events = load_trace(args.trace)
    except (OSError, ValueError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 3
    timeline = build_timeline(events, gap_threshold=args.gap_minutes * 60)
    output = json.dumps(timeline, indent=2) if args.json else render_text(timeline)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(output + "\n")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
