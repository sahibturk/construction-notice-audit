"""Build a construction change notice review queue from a dated register."""
import argparse
import csv
import re
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

FIELDS = ("change_id trigger notice_days required_recipient delivered_to "
          "delivered_on proof_ref incurred approved").split()
OUTPUT = "change_id due_date days_left status evidence_gap uncovered next_step".split()
ORDER = ["overdue_unverified", "open_unverified", "late", "timely"]


def money(value):
    if not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,2})?", value):
        raise ValueError("Use a nonnegative amount with up to two decimals")
    return Decimal(value).quantize(Decimal("0.01"))


def review(row, cutoff):
    start = date.fromisoformat(row["trigger"])
    if start > cutoff:
        raise ValueError("Trigger after snapshot date")
    if not re.fullmatch("[0-9]+", row["notice_days"]):
        raise ValueError("Expected whole calendar days")
    due = start + timedelta(days=int(row["notice_days"]))
    recipient = row["required_recipient"]
    if not recipient:
        raise ValueError("Missing contractual recipient")
    delivered = date.fromisoformat(row["delivered_on"]) if row["delivered_on"] else None
    gaps = []
    if not delivered:
        gaps.append("missing delivery date")
    elif not start <= delivered <= cutoff:
        gaps.append("delivery outside review period")
    if row["delivered_to"].casefold() != recipient.casefold():
        gaps.append("recipient missing or different")
    if not row["proof_ref"]:
        gaps.append("missing delivery reference")

    if gaps:
        status = "overdue_unverified" if due < cutoff else "open_unverified"
        action = "Escalate to contract manager" if due < cutoff else "Confirm delivery before cutoff"
    elif delivered > due:
        status, action = "late", "Review delay with contract manager"
    else:
        status, action = "timely", "Retain delivery evidence"

    gap = max(Decimal("0.00"), money(row["incurred"]) - money(row["approved"]))
    if gap:
        action += " / reconcile approval balance"
    return dict(change_id=row["change_id"], due_date=due, days_left=(due - cutoff).days,
                status=status, evidence_gap=" / ".join(gaps), uncovered=gap, next_step=action)


def audit(stream, cutoff):
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames != FIELDS:
        raise ValueError("Expected header " + ",".join(FIELDS))
    seen = set()
    results = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"Wrong column count on line {reader.line_num}")
        row = {k: v.strip() for k, v in row.items()}
        key = row["change_id"].casefold()
        if not re.fullmatch("[a-z0-9][a-z0-9_.-]*", key) or key in seen:
            raise ValueError(f"Invalid or repeated change ID on line {reader.line_num}")
        seen.add(key)
        try:
            results.append(review(row, cutoff))
        except (ValueError, OverflowError) as error:
            raise ValueError(f"Line {reader.line_num}: {error}") from error
    if not results:
        raise ValueError("No changes supplied")
    return sorted(results, key=lambda r: (ORDER.index(r["status"]), r["due_date"],
                                          -r["uncovered"], r["change_id"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("-o", "--output", type=Path, default=Path("queue.csv"))
    args = parser.parse_args()
    try:
        if args.output.exists() and args.source.samefile(args.output):
            parser.error("Choose a different output file")
        with args.source.open(encoding="utf-8-sig", newline="") as stream:
            rows = audit(stream, args.as_of)
        with args.output.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, OUTPUT, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except (ValueError, csv.Error, OSError) as error:
        parser.error(str(error))
    print(len(rows), "changes", dict(Counter(r["status"] for r in rows)))
    print("Uncovered incurred cost:", sum(r["uncovered"] for r in rows))


if __name__ == "__main__":
    main()
