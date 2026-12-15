"""Offline receiving reconciliation for a single synthetic PO."""
import argparse
from collections import Counter
import json
import sys


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def name(value):
    if not isinstance(value, str) or not value or value.strip() != value:
        raise ValueError("IDs must be non-empty trimmed strings")
    return value


def units(value):
    if type(value) is not int or value <= 0:
        raise ValueError("quantities must be positive integers")
    return value


def reconcile(data):
    po = name(data["po"])
    ordered = {name(k): units(v) for k, v in data["ordered"].items()}
    if not ordered:
        raise ValueError("PO must contain at least one line")
    if not isinstance(data["receipts"], list):
        raise ValueError("receipts must be a list")
    receipts = {}
    duplicates = 0
    for item in data["receipts"]:
        receipt_id = name(item["id"])
        payload = (name(item["sku"]), units(item["quantity"]))
        versions = receipts.setdefault(receipt_id, set())
        duplicates += payload in versions
        versions.add(payload)
    totals = Counter()
    conflicts = []
    review_lines = set()
    for receipt_id, versions in sorted(receipts.items()):
        if len(versions) > 1:
            conflicts.append(receipt_id)
            review_lines.update(sku for sku, _ in versions)
            continue
        sku, quantity = next(iter(versions))
        totals[sku] += quantity
    rows = {}
    for sku in sorted(ordered.keys() | totals.keys() | review_lines):
        expected, received = ordered.get(sku, 0), totals[sku]
        status = (
            "REVIEW" if sku in review_lines else
            "UNEXPECTED" if sku not in ordered else
            "OVER" if received > expected else
            "OPEN" if received < expected else "MATCH"
        )
        rows[sku] = dict(ordered=expected, counted=received,
                         remaining=max(0, expected - received), status=status)
    return dict(po=po, status="READY" if all(
        r["status"] == "MATCH" for r in rows.values()) else "HOLD",
        exact_retries_ignored=duplicates, conflicting_receipt_ids=conflicts,
        lines=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture")
    args = parser.parse_args()
    try:
        with open(args.fixture, encoding="utf-8") as file:
            report = reconcile(json.load(file, object_pairs_hook=unique_fields))
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as error:
        print(f"invalid input: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, indent=2))
    return int(report["status"] != "READY")


if __name__ == "__main__":
    sys.exit(main())
