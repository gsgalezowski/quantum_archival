"""Validate a completed manual gold-label CSV.

Expected file:

    pilot2_archival_text/manual_gold/gold_labels.csv

The file should have the same columns as gold_labels_template.csv, with
`gold_label` filled in for each row.
"""
import csv
from collections import Counter
from pathlib import Path

from build_entity_dataset import label_token, reflow, tokenize

VALID = {"PERSON", "PLACE", "MONTH", "NUMBER", "ROLE", "OTHER"}
PILOT = Path(__file__).resolve().parent
GOLD = PILOT / "manual_gold" / "gold_labels.csv"


def main():
    if not GOLD.exists():
        raise SystemExit(
            f"Missing {GOLD}. Fill gold_labels_template.csv and save it as gold_labels.csv first."
        )

    rows = list(csv.DictReader(GOLD.open("r", encoding="utf-8-sig", newline="")))
    if not rows:
        raise SystemExit("gold_labels.csv is empty.")

    missing = []
    invalid = []
    counts = Counter()
    weak_vs_gold = Counter()
    requested_occurrences = Counter((row["page"], row["token"]) for row in rows)
    source_occurrences = Counter()

    for row in rows:
        label = (row.get("gold_label") or "").strip().upper()
        weak = (row.get("weak_label") or "").strip().upper()
        row_id = row.get("id", "?")
        if not label:
            missing.append(row_id)
            continue
        if label not in VALID:
            invalid.append((row_id, label))
            continue
        counts[label] += 1
        if weak and weak != label:
            weak_vs_gold[(weak, label)] += 1
        page_path = PILOT.parent / "data" / "krasnik_1918_1921_metric_books" / row["page"]
        if not page_path.is_file():
            invalid.append((row_id, "missing source page"))
            continue
        matches = [token for token in tokenize(reflow(page_path.read_text(encoding="utf-8"))) if token == row["token"]]
        source_occurrences[(row["page"], row["token"])] = len(matches)
        if label_token(row["token"]) != weak:
            invalid.append((row_id, f"stored weak label {weak} != current rule {label_token(row['token'])}"))

    for key, needed in requested_occurrences.items():
        if source_occurrences[key] < needed:
            invalid.append((f"{key[0]}:{key[1]}", f"needs {needed} source occurrences; found {source_occurrences[key]}"))

    print(f"Rows: {len(rows)}")
    print("Gold-label counts:")
    for label in sorted(VALID):
        print(f"  {label:6s} {counts[label]}")

    if missing:
        print(f"\nMissing gold_label in {len(missing)} rows. First ids: {missing[:20]}")
    if invalid:
        print(f"\nInvalid labels in {len(invalid)} rows. First examples: {invalid[:20]}")

    if weak_vs_gold:
        print("\nWeak label differs from gold label:")
        for (weak, gold), n in weak_vs_gold.most_common():
            print(f"  {weak:6s} -> {gold:6s}: {n}")
    else:
        print("\nNo weak/gold disagreements among completed rows.")

    if missing or invalid:
        raise SystemExit("\nFix missing/invalid labels before using this as a gold set.")

    print("\nOK: frozen audit is complete; every row is traceable to source TXT and its stored weak label matches the current rule.")


if __name__ == "__main__":
    main()
