#!/usr/bin/env python3
"""Inspect local prospect history or record explicit user feedback/outcomes."""

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

from prospect_data import FEEDBACK, STATUSES, atomic_json, iso_date, read_state, state_lock, timestamp


def summary(state):
    records = state["prospects"].values()
    sources = {}
    for r in records:
        source = r["latest"].get("source_type") or "Unknown"
        sources.setdefault(source, Counter())[r["status"]] += 1
    return {
        "total": len(records),
        "by_status": Counter(r["status"] for r in records),
        "by_feedback": Counter(r.get("feedback") or "unrated" for r in records),
        "by_tag": Counter(t for r in records for t in r.get("tags", [])),
        "current_status_by_source_type": sources,
        "scheduled_reviews": sum("review_on" in r for r in records),
    }


def queue(state, args):
    cutoff = iso_date(args.due_by, "--due-by") if args.due_by else None
    rows = []
    for r in state["prospects"].values():
        if args.status and r["status"] != args.status:
            continue
        if args.feedback and r.get("feedback") != args.feedback:
            continue
        if args.tag and args.tag not in r.get("tags", []):
            continue
        if cutoff and ("review_on" not in r or date.fromisoformat(r["review_on"]) > cutoff):
            continue
        latest = r["latest"]
        rows.append({"id": r["id"], "name": latest["name"], "score": latest["score"],
                     "status": r["status"], "feedback": r.get("feedback"),
                     "tags": r.get("tags", []), "review_on": r.get("review_on"),
                     "source_url": latest["source_url"]})
    return sorted(rows, key=lambda row: (row["review_on"] is None, row["review_on"], -row["score"], row["id"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show")
    commands.add_parser("stats", help="Summarize current statuses, feedback, tags and source types")
    listing = commands.add_parser("queue", help="List local records in review date and score order")
    listing.add_argument("--due-by", metavar="YYYY-MM-DD", nargs="?", const=date.today().isoformat(),
                         help="Only scheduled reviews due by the given date (today if omitted)")
    listing.add_argument("--tag")
    listing.add_argument("--status", choices=STATUSES)
    listing.add_argument("--feedback", choices=FEEDBACK)
    review = commands.add_parser("review", help="Set a local review date or clear it")
    review.add_argument("id")
    review.add_argument("when", metavar="YYYY-MM-DD|clear")
    tag = commands.add_parser("tag", help="Add or remove local labels")
    tag.add_argument("id")
    tag.add_argument("labels", nargs="+")
    tag.add_argument("--remove", action="store_true")
    feedback = commands.add_parser("feedback")
    feedback.add_argument("id")
    feedback.add_argument("verdict", choices=FEEDBACK)
    feedback.add_argument("--reason", required=True)
    status = commands.add_parser("status")
    status.add_argument("id")
    status.add_argument("value", choices=STATUSES)
    profile = commands.add_parser("profile")
    for field in ("prefer", "avoid"):
        group = profile.add_mutually_exclusive_group()
        group.add_argument(f"--{field}", action="append")
        group.add_argument(f"--clear-{field}", action="store_true")
    args = parser.parse_args()
    try:
        if args.command in ("show", "stats", "queue"):
            state = read_state(args.state)
            output = state
            if args.command != "show":
                output = {"project_key": state["project_key"], "demo": state.get("demo", False)}
                output[args.command] = summary(state) if args.command == "stats" else queue(state, args)
            print(json.dumps(output, indent=2, ensure_ascii=False))
            return
        with state_lock(args.state):
            state = read_state(args.state)
            if args.command == "profile":
                for field in ("prefer", "avoid"):
                    values = getattr(args, field)
                    if values is not None:
                        if any(not x.strip() for x in values):
                            raise ValueError("Search preferences cannot be empty")
                        state["profile"][field] = list(dict.fromkeys(x.strip() for x in values))
                    elif getattr(args, f"clear_{field}"):
                        state["profile"][field] = []
            else:
                if args.id not in state["prospects"]:
                    raise ValueError("Unknown prospect ID; resolve it from the relevant report")
                record = state["prospects"][args.id]
                if args.command == "tag":
                    labels = [label.strip() for label in args.labels]
                    if not all(labels):
                        raise ValueError("Tags cannot be empty")
                    tags = record.get("tags", [])
                    record["tags"] = ([t for t in tags if t not in labels] if args.remove
                                      else list(dict.fromkeys(tags + labels)))
                elif args.command == "review":
                    if args.when == "clear":
                        record.pop("review_on", None)
                    else:
                        record["review_on"] = iso_date(args.when, "review date").isoformat()
                elif args.command == "feedback":
                    if not args.reason.strip():
                        raise ValueError("Feedback reason cannot be empty")
                    record.update(feedback=args.verdict, feedback_reason=args.reason.strip(), feedback_at=timestamp())
                else:
                    record.update(status=args.value, status_updated_at=timestamp())
            state["updated_at"] = timestamp()
            atomic_json(args.state, state)
        print(f"Updated local {args.command}: {args.state.resolve()}. No message was sent.")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
