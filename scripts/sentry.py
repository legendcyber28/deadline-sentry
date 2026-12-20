#!/usr/bin/env python3
"""Deadline Sentry: read a commitments tracker, work out what actually needs doing today.

No dependencies, no network. It reads one JSON file and, when asked, one project folder.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
ARTIFACTS = ("readme", "license", "env_safe", "demo_link")


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "commitments" not in data:
        raise SystemExit("tracker needs a top-level 'commitments' list")
    return data


def parse(deadline):
    return datetime.fromisoformat(deadline).astimezone(IST)


def urgency(hours_left, status):
    if status == "submitted":
        return "done"
    if hours_left < 0:
        return "missed"
    if hours_left <= 24:
        return "today"
    if hours_left <= 120:
        return "this week"
    return "later"


def next_action(item, hours_left, missing):
    if item.get("status") == "submitted":
        return "nothing, it is in"
    if hours_left < 0:
        return "deadline has passed"
    if missing:
        return "finish " + ", ".join(missing)
    if item.get("blocked_by"):
        return "unblock: " + item["blocked_by"]
    return "submit"


def scan(path, now=None):
    now = now or datetime.now(IST)
    rows = []
    for item in load(path)["commitments"]:
        due = parse(item["deadline"])
        hours = round((due - now).total_seconds() / 3600, 1)
        missing = list(item.get("missing") or [])
        rows.append({
            "name": item["name"],
            "deadline_ist": due.strftime("%a %d %b %Y, %H:%M IST"),
            "hours_left": hours,
            "status": item.get("status", "open"),
            "urgency": urgency(hours, item.get("status", "open")),
            "missing": missing,
            "blocked_by": item.get("blocked_by"),
            "next": next_action(item, hours, missing),
        })
    order = {"today": 0, "this week": 1, "later": 2, "missed": 3, "done": 4}
    rows.sort(key=lambda r: (order[r["urgency"]], r["hours_left"]))
    return rows


def check(folder):
    """Look for the things every submission needs and a folder usually forgets."""
    found = {}
    names = os.listdir(folder) if os.path.isdir(folder) else []
    lower = {n.lower() for n in names}
    found["readme"] = any(n.startswith("readme") for n in lower)
    found["license"] = any(n.startswith(("license", "licence", "copying")) for n in lower)
    found["env_safe"] = ".env" not in lower
    demo = False
    for name in names:
        if name.lower().endswith((".md", ".html", ".json", ".txt")):
            try:
                with open(os.path.join(folder, name), "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read().lower()
            except OSError:
                continue
            if "youtu.be/" in text or "youtube.com/watch" in text:
                demo = True
                break
    found["demo_link"] = demo
    return found


def brief(rows, out):
    lines = ["# Today", ""]
    top = [r for r in rows if r["urgency"] in ("today", "this week")]
    if not top:
        lines.append("Nothing is due in the next three days.")
    for r in top:
        left = r["hours_left"]
        when = f"{left:g}h left" if left >= 0 else f"{-left:g}h late"
        lines.append(f"- **{r['name']}** - {when} - {r['next']}")
        if r["missing"]:
            lines.append(f"  - missing: {', '.join(r['missing'])}")
    done = [r for r in rows if r["urgency"] == "done"]
    if done:
        lines += ["", "Already in: " + ", ".join(r["name"] for r in done)]
    text = "\n".join(lines) + "\n"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    return text


def main():
    ap = argparse.ArgumentParser(description="What needs doing today")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="list commitments by urgency")
    s.add_argument("--tracker", default="data/commitments.json")
    s.add_argument("--json", action="store_true")

    c = sub.add_parser("check", help="check a project folder for submission artifacts")
    c.add_argument("folder")
    c.add_argument("--json", action="store_true")

    b = sub.add_parser("brief", help="write the markdown brief")
    b.add_argument("--tracker", default="data/commitments.json")
    b.add_argument("--out", default="today.md")

    args = ap.parse_args()
    if args.cmd == "scan":
        rows = scan(args.tracker)
        if args.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
        else:
            for r in rows:
                print(f"{r['urgency']:>9}  {r['name']:<22} {r['hours_left']:>7}h  {r['next']}")
    elif args.cmd == "check":
        result = check(args.folder)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            for key in ARTIFACTS:
                print(f"{'yes' if result[key] else 'NO ':>4}  {key}")
    else:
        sys.stdout.write(brief(scan(args.tracker), args.out))


if __name__ == "__main__":
    main()
