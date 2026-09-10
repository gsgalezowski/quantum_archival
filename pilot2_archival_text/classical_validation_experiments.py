"""Run extra classical validation experiments for Pilot 2.

This script is meant to answer reviewer-style questions:

1. What happens with stronger/simple classical baselines?
2. What happens when the train/test split is by page, not by random token?
3. What happens on a small manually labeled gold set, if available?

Run from the repository root:

    python pilot2_archival_text/build_entity_dataset.py
    python pilot2_archival_text/classical_validation_experiments.py

Optional manual gold set:

    pilot2_archival_text/manual_gold/gold_labels.csv
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.svm import LinearSVC, SVC
from sklearn.linear_model import LogisticRegression

RNG = 42
PER_CLASS_GOLD_TRANSFER_TRAIN = 98
LABELS = ["MONTH", "NUMBER", "OTHER", "PERSON", "PLACE", "ROLE"]

PILOT = Path(__file__).resolve().parent
RESULTS = PILOT / "results"
GOLD = PILOT / "manual_gold" / "gold_labels.csv"


def load_weak_records():
    data = json.loads((RESULTS / "entity_tokens.json").read_text(encoding="utf-8"))
    return [
        {"text": rec["text"], "label": rec["label"], "page": rec["page"]}
        for rec in data["tokens"]
        if rec["label"] in LABELS
    ]


def load_gold_records():
    if not GOLD.exists():
        return []
    rows = []
    with GOLD.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            label = (row.get("gold_label") or "").strip().upper()
            if label in LABELS:
                rows.append({
                    "text": row["token"],
                    "label": label,
                    "page": row.get("page", ""),
                    "weak_label": row.get("weak_label", ""),
                })
    return rows


def weak_gold_agreement(gold_records):
    total = len(gold_records)
    correct = sum(
        1 for r in gold_records
        if (r.get("weak_label") or "").strip().upper() == r["label"]
    )
    disagreements = Counter(
        ((r.get("weak_label") or "").strip().upper(), r["label"])
        for r in gold_records
        if (r.get("weak_label") or "").strip().upper() != r["label"]
    )
    return {
        "n": total,
        "weak_matches_gold": correct,
        "accuracy": float(correct / total) if total else None,
        "gold_label_counts": dict(Counter(r["label"] for r in gold_records)),
        "disagreements": {f"{weak}->{gold}": n for (weak, gold), n in disagreements.items()},
    }


def vectorize(train_texts, test_texts):
    vec = HashingVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 3),
        n_features=64,
        alternate_sign=False,
        lowercase=True,
    )
    X_train = vec.transform(train_texts).toarray()
    X_test = vec.transform(test_texts).toarray()
    return X_train, X_test


def models():
    return {
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RNG),
        ),
        "linear_svc": make_pipeline(
            StandardScaler(),
            LinearSVC(class_weight="balanced", random_state=RNG),
        ),
        "rbf_svc_full64": make_pipeline(
            MinMaxScaler((0, 1)),
            SVC(kernel="rbf", C=10, gamma="scale"),
        ),
        "knn_5": make_pipeline(
            MinMaxScaler((0, 1)),
            KNeighborsClassifier(n_neighbors=5),
        ),
    }


def evaluate_split(name, train_records, test_records):
    y_train = np.array([r["label"] for r in train_records])
    y_test = np.array([r["label"] for r in test_records])
    X_train, X_test = vectorize(
        [r["text"] for r in train_records],
        [r["text"] for r in test_records],
    )

    result = {
        "split": name,
        "n_train": len(train_records),
        "n_test": len(test_records),
        "train_label_counts": dict(Counter(y_train)),
        "test_label_counts": dict(Counter(y_test)),
        "models": {},
    }

    print(f"\n=== {name} ===")
    print(f"train={len(train_records)} test={len(test_records)}")
    print("test labels:", dict(Counter(y_test)))

    for model_name, clf in models().items():
        clf.fit(X_train, y_train)
        pred = clf.predict(X_test)
        acc = accuracy_score(y_test, pred)
        macro = f1_score(y_test, pred, average="macro")
        result["models"][model_name] = {
            "accuracy": float(acc),
            "macro_f1": float(macro),
            "classification_report": classification_report(y_test, pred, zero_division=0),
        }
        print(f"{model_name:20s} accuracy={acc:.3f} macro_f1={macro:.3f}")

    return result


def balanced_token_split(records, per_class=140):
    rng = np.random.default_rng(RNG)
    selected = []
    for label in LABELS:
        items = [r for r in records if r["label"] == label]
        if len(items) < per_class:
            raise ValueError(f"Not enough records for {label}: {len(items)} < {per_class}")
        idx = rng.choice(len(items), size=per_class, replace=False)
        selected.extend(items[i] for i in idx)

    y = [r["label"] for r in selected]
    train_idx, test_idx = train_test_split(
        np.arange(len(selected)),
        test_size=0.3,
        random_state=RNG,
        stratify=y,
    )
    return [selected[i] for i in train_idx], [selected[i] for i in test_idx]


def page_group_split(records):
    groups = np.array([r["page"] for r in records])
    y = np.array([r["label"] for r in records])
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=RNG)
    train_idx, test_idx = next(splitter.split(np.zeros(len(records)), y, groups))
    return [records[i] for i in train_idx], [records[i] for i in test_idx]


def weak_train_gold_test(weak_records, gold_records):
    gold_pairs = {(r["page"], r["text"]) for r in gold_records}
    non_gold_weak = [
        r for r in weak_records
        if (r["page"], r["text"]) not in gold_pairs
    ]
    # Use exactly the same deterministic training sample as
    # gold_qsvm_validation.py.  The earlier implementation sampled 140 rows
    # with NumPy and then retained a 70% split, which also yielded 98 rows per
    # class but was a different sample and therefore produced a confusing
    # second RBF result for an apparently identical experiment.
    rng = random.Random(RNG)
    train_records = []
    for label in LABELS:
        items = [r for r in non_gold_weak if r["label"] == label]
        if len(items) < PER_CLASS_GOLD_TRANSFER_TRAIN:
            raise ValueError(
                f"Not enough non-gold weak records for {label}: "
                f"{len(items)} < {PER_CLASS_GOLD_TRANSFER_TRAIN}"
            )
        rng.shuffle(items)
        train_records.extend(items[:PER_CLASS_GOLD_TRANSFER_TRAIN])
    rng.shuffle(train_records)
    return train_records, gold_records


def main():
    weak_records = load_weak_records()
    if not weak_records:
        raise SystemExit("No weak records found. Run build_entity_dataset.py first.")

    outputs = []

    train, test = balanced_token_split(weak_records)
    outputs.append(evaluate_split("weak_labels_random_token_split_140_per_class", train, test))

    train, test = page_group_split(weak_records)
    outputs.append(evaluate_split("weak_labels_page_level_split", train, test))

    gold_records = load_gold_records()
    gold_agreement = None
    if gold_records:
        gold_agreement = weak_gold_agreement(gold_records)
        print("\n=== manual_gold_label_quality ===")
        print(f"rows={gold_agreement['n']}")
        print(f"weak label agreement={gold_agreement['accuracy']:.3f} "
              f"({gold_agreement['weak_matches_gold']}/{gold_agreement['n']})")
        if gold_agreement["disagreements"]:
            print("weak/gold disagreements:")
            for pair, n in sorted(gold_agreement["disagreements"].items()):
                print(f"  {pair}: {n}")

        train, test = weak_train_gold_test(weak_records, gold_records)
        outputs.append(evaluate_split("weak_train_excluding_gold_pairs_manual_gold_test", train, test))
    else:
        print("\nNo manual gold set found. Skipping weak_train_manual_gold_test.")
        print(f"Expected file: {GOLD}")

    out = {
        "note": "Extra classical validation experiments for reviewer-facing sanity checks.",
        "manual_gold_label_quality": gold_agreement,
        "results": outputs,
    }
    out_path = RESULTS / "classical_validation_results.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
