"""Create a CSV template for manual gold-label annotation.

Run from the repository root:

    python pilot2_archival_text/build_entity_dataset.py
    python pilot2_archival_text/make_gold_label_template.py

The output file is:

    pilot2_archival_text/manual_gold/gold_labels_template.csv

Open it in Excel/LibreOffice and fill only the `gold_label` column with one of:

    PERSON, PLACE, MONTH, NUMBER, ROLE, OTHER
"""
import csv
import json
import random
import re
from pathlib import Path

RNG = 42
PER_CLASS = 80
LABELS = ["PERSON", "PLACE", "MONTH", "NUMBER", "ROLE", "OTHER"]

REPO = Path(__file__).resolve().parent.parent
PILOT = REPO / "pilot2_archival_text"
DATA = REPO / "data" / "krasnik_1918_1921_metric_books"
OUT = PILOT / "manual_gold"
OUT.mkdir(exist_ok=True)


def reflow_for_context(text):
    """Join words split with a hyphen at a line break, then normalize spaces."""
    text = re.sub(r"-\s*\n\s*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def context_for_token(page_name, token, width=100):
    """Return a short page-text snippet around the first occurrence of token."""
    page_path = DATA / page_name
    if not page_path.exists():
        return ""
    text = reflow_for_context(page_path.read_text(encoding="utf-8"))
    match = re.search(rf"\b{re.escape(token)}\b", text)
    if not match:
        match = re.search(re.escape(token), text)
    if not match:
        return text[: width * 2]
    start = max(0, match.start() - width)
    end = min(len(text), match.end() + width)
    return text[start:end]


def main():
    completed = OUT / "gold_labels.csv"
    if completed.exists():
        raise SystemExit(
            "Refusing to regenerate the frozen completed audit while "
            "manual_gold/gold_labels.csv exists. Move it deliberately only when "
            "creating a genuinely new independently reviewed audit."
        )
    tokens_path = PILOT / "results" / "entity_tokens.json"
    if not tokens_path.exists():
        raise SystemExit("Missing entity_tokens.json. Run build_entity_dataset.py first.")

    data = json.loads(tokens_path.read_text(encoding="utf-8"))
    by_label = {label: [] for label in LABELS}
    for rec in data["tokens"]:
        if rec["label"] in by_label:
            by_label[rec["label"]].append(rec)

    rng = random.Random(RNG)
    rows = []
    row_id = 1
    for label in LABELS:
        items = by_label[label][:]
        rng.shuffle(items)
        for rec in items[:PER_CLASS]:
            rows.append({
                "id": row_id,
                "page": rec["page"],
                "token": rec["text"],
                "weak_label": rec["label"],
                "gold_label": "",
                "context": context_for_token(rec["page"], rec["text"]),
                "notes": "",
            })
            row_id += 1

    rng.shuffle(rows)
    out_path = OUT / "gold_labels_template.csv"
    with out_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["id", "page", "token", "weak_label", "gold_label", "context", "notes"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows: {out_path}")
    print("Fill the gold_label column with: PERSON, PLACE, MONTH, NUMBER, ROLE, OTHER")
    print("When done, save a copy as: pilot2_archival_text/manual_gold/gold_labels.csv")


if __name__ == "__main__":
    main()
