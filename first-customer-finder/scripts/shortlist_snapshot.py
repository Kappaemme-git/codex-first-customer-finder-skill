"""Small, product-scoped snapshots of the final shortlist. No drafts or feedback."""

import argparse
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from prospect_data import STAGES, canonical_url, iso_date, text_field


def fingerprint(url):
    # A fragment can identify a particular reply in a thread.
    target = canonical_url(url) + "#" + urlsplit(url).fragment
    return hashlib.sha256(target.encode()).hexdigest()[:20]


def snapshot(data):
    if data.get("schema_version") != 2:
        raise ValueError("Snapshots require schema_version 2")
    records = {}
    for p in data["prospects"]:
        route = p["contact_route"]
        records[p["id"]] = {
            "score": p["score"], "stage": p["stage"], "signal_date": p.get("signal_date"),
            "source": fingerprint(p["source_url"]),
            "route": fingerprint(route["url"]) if route["status"] == "verified" else None,
        }
    return {"snapshot_version": 1, "project_key": data["project_key"],
            "demo": data.get("demo", False), "generated_at": data["generated_at"], "records": records}


def validate_snapshot(previous):
    if (not isinstance(previous, dict) or type(previous.get("snapshot_version")) is not int
            or previous["snapshot_version"] != 1):
        raise ValueError("Expected a comparison file generated with --snapshot")
    text_field(previous, "project_key")
    if not isinstance(previous.get("demo"), bool):
        raise ValueError("Invalid snapshot demo flag")
    baseline = iso_date(previous.get("generated_at"), "snapshot date", date.today())
    if not isinstance(previous.get("records"), dict):
        raise ValueError("Missing snapshot records")
    for key, row in previous["records"].items():
        if (not re.fullmatch(r"p_[0-9a-f]{14}", key) or not isinstance(row, dict)
                or set(row) != {"score", "stage", "signal_date", "source", "route"}
                or type(row["score"]) is not int or not 50 <= row["score"] <= 100
                or row["stage"] not in STAGES):
            raise ValueError("Invalid snapshot record")
        for value in [row["source"]] + ([row["route"]] if row["route"] is not None else []):
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{20}", value):
                raise ValueError("Invalid snapshot fingerprint")
        if row["signal_date"] is not None:
            iso_date(row["signal_date"], "snapshot signal date", baseline)


def differences(previous, current):
    validate_snapshot(previous)
    validate_snapshot(current)
    if previous["project_key"] != current["project_key"] or previous["demo"] != current["demo"]:
        raise ValueError("Snapshot belongs to another product or demo context")
    if previous["generated_at"] > current["generated_at"]:
        raise ValueError("Baseline snapshot is newer than the current report")
    old, new = previous["records"], current["records"]
    details = {}
    added = changed = 0
    for key, after in new.items():
        before = old.get(key)
        if before is None:
            details[key] = "Added to this shortlist"
            added += 1
            continue
        changes = []
        if before["score"] != after["score"]:
            changes.append(f"score {before['score']} → {after['score']}")
        if before["stage"] != after["stage"]:
            changes.append(f"{before['stage']} → {after['stage']}")
        if before["source"] != after["source"]:
            changes.append("source changed")
        if before["signal_date"] != after["signal_date"]:
            changes.append("signal date changed")
        if before["route"] != after["route"]:
            changes.append("route added" if not before["route"] else
                           "route no longer verified" if not after["route"] else "route changed")
        if changes:
            changed += 1
        details[key] = " · ".join(changes) or "No tracked changes"
    absent = sorted(old.keys() - new.keys())
    summary = (f"Compared with {previous['generated_at']} — {added} added, {changed} changed, "
               f"{len(new) - added - changed} unchanged, {len(absent)} absent. "
               "Filters and coverage can affect membership.")
    return {"project_key": current["project_key"], "demo": current["demo"],
            "generated_at": current["generated_at"], "summary": summary, "changes": details, "absent": absent}


def compare(data, previous, current):
    result = differences(previous, current)
    data["comparison"] = result["summary"]
    for p in data["prospects"]:
        p["change"] = result["changes"][p["id"]]


def main():
    parser = argparse.ArgumentParser(description="Compare two saved shortlist snapshots offline")
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    try:
        previous = json.loads(args.previous.read_text(encoding="utf-8"))
        current = json.loads(args.current.read_text(encoding="utf-8"))
        print(json.dumps(differences(previous, current), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
