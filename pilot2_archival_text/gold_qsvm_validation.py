"""Manual-gold validation for Pilot 2 quantum and classical baselines.

This is deliberately separate from entity_qsvm_experiment.py. The headline
experiment evaluates a balanced weak-label split; this script asks a different
reviewer-facing question: if a small manual gold set is available, how well do
models trained on weak labels transfer to those hand-checked labels?

To avoid an obvious overlap artifact, weak training records whose (page, token)
pair appears in the manual gold set are excluded before sampling the training
set.
"""
import csv
import json
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import binomtest
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GridSearchCV
from sklearn.preprocessing import MinMaxScaler
from sklearn.svm import SVC

from qiskit.circuit.library import pauli_feature_map, z_feature_map, zz_feature_map
from qiskit.quantum_info import Statevector

RNG = 42
PER_CLASS_TRAIN = 98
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
        raise SystemExit(f"Missing manual gold set: {GOLD}")
    rows = []
    with GOLD.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            label = (row.get("gold_label") or "").strip().upper()
            if label not in LABELS:
                raise SystemExit(f"Invalid or missing gold label in row id={row.get('id')}: {label!r}")
            rows.append({
                "text": row["token"],
                "label": label,
                "page": row.get("page", ""),
                "weak_label": (row.get("weak_label") or "").strip().upper(),
            })
    return rows


def weak_gold_agreement(gold_records):
    correct = sum(1 for r in gold_records if r["weak_label"] == r["label"])
    disagreements = Counter(
        (r["weak_label"], r["label"]) for r in gold_records if r["weak_label"] != r["label"]
    )
    return {
        "n": len(gold_records),
        "weak_matches_gold": correct,
        "accuracy": correct / len(gold_records),
        "gold_label_counts": dict(Counter(r["label"] for r in gold_records)),
        "disagreements": {f"{weak}->{gold}": n for (weak, gold), n in disagreements.items()},
    }


def lexical_overlap_summary(train_records, gold_records, y_test, predictions):
    """Report performance separately for seen and unseen lower-cased tokens."""
    train_forms = {record["text"].casefold() for record in train_records}
    seen = np.array([record["text"].casefold() in train_forms for record in gold_records])
    summary = {
        "normalisation": "Unicode casefold; consistent with lowercase=True in HashingVectorizer",
        "gold_rows_seen_in_weak_train": int(seen.sum()),
        "gold_rows_unseen_in_weak_train": int((~seen).sum()),
        "seen_fraction": float(seen.mean()),
        "gold_unique_token_forms_casefold": len({r["text"].casefold() for r in gold_records}),
        "train_unique_token_forms_casefold": len(train_forms),
        "shared_unique_token_forms_casefold": len(
            train_forms & {r["text"].casefold() for r in gold_records}
        ),
        "models": {},
    }
    for name, prediction in predictions.items():
        prediction = np.asarray(prediction)
        summary["models"][name] = {
            "seen_accuracy": float(accuracy_score(y_test[seen], prediction[seen])),
            "unseen_accuracy": float(accuracy_score(y_test[~seen], prediction[~seen])),
        }
    return summary


def exact_pair_deduplication_summary(gold_records, y_test, predictions):
    """Report sensitivity to repeated exact (page, token) audit rows."""
    seen = set()
    indices = []
    for index, record in enumerate(gold_records):
        key = (record["page"], record["text"])
        if key not in seen:
            seen.add(key)
            indices.append(index)
    indices = np.asarray(indices, dtype=int)
    summary = {
        "policy": "retain the first row for each exact case-sensitive (page, token) pair",
        "n_rows": int(len(indices)),
        "removed_repeated_rows": int(len(gold_records) - len(indices)),
        "models": {},
    }
    for name, prediction in predictions.items():
        prediction = np.asarray(prediction)
        summary["models"][name] = {
            "accuracy": float(accuracy_score(y_test[indices], prediction[indices])),
            "f1_macro": float(
                f1_score(y_test[indices], prediction[indices], average="macro")
            ),
        }
    summary["mcnemar_best_quantum_vs_tuned_full64_rbf"] = mcnemar_test(
        y_test[indices],
        np.asarray(predictions["best_quantum"])[indices],
        np.asarray(predictions["tuned_full64_rbf"])[indices],
    )
    return summary


def balanced_weak_training_records(weak_records, gold_records):
    gold_pairs = {(r["page"], r["text"]) for r in gold_records}
    non_gold_weak = [r for r in weak_records if (r["page"], r["text"]) not in gold_pairs]

    rng = random.Random(RNG)
    train = []
    for label in LABELS:
        items = [r for r in non_gold_weak if r["label"] == label]
        if len(items) < PER_CLASS_TRAIN:
            raise SystemExit(f"Not enough non-gold weak records for {label}: {len(items)}")
        rng.shuffle(items)
        train.extend(items[:PER_CLASS_TRAIN])
    rng.shuffle(train)
    return train


def statevector_matrix(feature_map, X):
    V = np.zeros((len(X), 2 ** feature_map.num_qubits), dtype=complex)
    for i, x in enumerate(X):
        V[i] = Statevector(feature_map.assign_parameters(x)).data
    return V


def fidelity_kernel(V1, V2):
    return np.abs(V1 @ V2.conj().T) ** 2


def mcnemar_test(y_true, pred_a, pred_b):
    y_true = np.asarray(y_true)
    a_correct = np.asarray(pred_a) == y_true
    b_correct = np.asarray(pred_b) == y_true
    only_a = int(np.sum(a_correct & ~b_correct))
    only_b = int(np.sum(~a_correct & b_correct))
    discordant = only_a + only_b
    p_value = 1.0 if discordant == 0 else binomtest(min(only_a, only_b), discordant, 0.5).pvalue
    return {"p_value": float(p_value), "only_a_correct": only_a, "only_b_correct": only_b}


def make_feature_map(name, n_qubits):
    if name == "zz":
        return zz_feature_map(n_qubits, reps=1)
    if name == "z":
        return z_feature_map(n_qubits, reps=1)
    if name == "pauli_zzy":
        return pauli_feature_map(n_qubits, reps=1, paulis=["Z", "ZZ", "Y"])
    raise ValueError(name)


def evaluate_quantum_config(n_qubits, fmap_name, Xtr_q, Xte_q, y_train, y_test):
    fmap = make_feature_map(fmap_name, n_qubits)
    t0 = time.time()
    V_train = statevector_matrix(fmap, Xtr_q)
    K_train = fidelity_kernel(V_train, V_train)
    qsvm = SVC(kernel="precomputed")
    qsvm.fit(K_train, y_train)
    train_time = time.time() - t0

    t0 = time.time()
    V_test = statevector_matrix(fmap, Xte_q)
    K_test = fidelity_kernel(V_test, V_train)
    pred = qsvm.predict(K_test)
    infer_time = time.time() - t0

    return {
        "n_qubits": n_qubits,
        "feature_map": fmap_name,
        "circuit_depth": fmap.decompose().depth(),
        "accuracy": float(accuracy_score(y_test, pred)),
        "f1_macro": float(f1_score(y_test, pred, average="macro")),
        "train_time_s": train_time,
        "infer_time_s": infer_time,
        "_pred": pred.tolist(),
    }


def main():
    weak_records = load_weak_records()
    gold_records = load_gold_records()
    train_records = balanced_weak_training_records(weak_records, gold_records)

    train_texts = [r["text"] for r in train_records]
    test_texts = [r["text"] for r in gold_records]
    y_train = np.array([r["label"] for r in train_records])
    y_test = np.array([r["label"] for r in gold_records])

    vec = HashingVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 3),
        n_features=64,
        alternate_sign=False,
        lowercase=True,
    )
    X_train_raw = vec.transform(train_texts).toarray()
    X_test_raw = vec.transform(test_texts).toarray()

    results = []
    classical_matched = {}
    matched_predictions = {}
    for n_qubits in [4, 8]:
        pca = PCA(n_components=n_qubits, random_state=RNG)
        Xtr_pca = pca.fit_transform(X_train_raw)
        Xte_pca = pca.transform(X_test_raw)

        scaler_q = MinMaxScaler((0, np.pi))
        Xtr_q = scaler_q.fit_transform(Xtr_pca)
        Xte_q = scaler_q.transform(Xte_pca)

        scaler_c = MinMaxScaler((0, 1))
        Xtr_c = scaler_c.fit_transform(Xtr_pca)
        Xte_c = scaler_c.transform(Xte_pca)

        default = SVC(kernel="rbf")
        default.fit(Xtr_c, y_train)
        pred_default = default.predict(Xte_c)

        grid = GridSearchCV(
            SVC(kernel="rbf"),
            {"C": [0.1, 1, 10, 100], "gamma": ["scale", "auto", 0.01, 0.1, 1]},
            cv=3,
        )
        grid.fit(Xtr_c, y_train)
        pred_tuned = grid.best_estimator_.predict(Xte_c)
        matched_predictions[str(n_qubits)] = pred_tuned
        classical_matched[str(n_qubits)] = {
            "default": {
                "accuracy": float(accuracy_score(y_test, pred_default)),
                "f1_macro": float(f1_score(y_test, pred_default, average="macro")),
            },
            "grid_searched": {
                "best_params": grid.best_params_,
                "accuracy": float(accuracy_score(y_test, pred_tuned)),
                "f1_macro": float(f1_score(y_test, pred_tuned, average="macro")),
            },
        }

        for fmap_name in ["zz", "z", "pauli_zzy"]:
            print(f"[run] gold validation n_qubits={n_qubits} fmap={fmap_name}", flush=True)
            res = evaluate_quantum_config(n_qubits, fmap_name, Xtr_q, Xte_q, y_train, y_test)
            print(f"   -> acc={res['accuracy']:.3f} macro_f1={res['f1_macro']:.3f}", flush=True)
            results.append(res)

    scaler_full = MinMaxScaler((0, 1))
    Xtr_full = scaler_full.fit_transform(X_train_raw)
    Xte_full = scaler_full.transform(X_test_raw)
    full_grid = GridSearchCV(
        SVC(kernel="rbf"),
        {"C": [0.1, 1, 10, 100], "gamma": ["scale", "auto", 0.01, 0.1, 1]},
        cv=3,
    )
    full_grid.fit(Xtr_full, y_train)
    pred_full = full_grid.best_estimator_.predict(Xte_full)

    best_q = max(results, key=lambda r: r["accuracy"])
    best_q_pred = np.array(best_q["_pred"])
    best_matched_pred = np.array(matched_predictions[str(best_q["n_qubits"])])

    significance = {
        "mcnemar_best_quantum_vs_tuned_matched_classical": mcnemar_test(
            y_test, best_q_pred, best_matched_pred
        ),
        "mcnemar_best_quantum_vs_tuned_full64_classical": mcnemar_test(
            y_test, best_q_pred, pred_full
        ),
    }

    lexical_overlap = lexical_overlap_summary(
        train_records,
        gold_records,
        y_test,
        {
            "best_quantum": best_q_pred,
            "tuned_full64_rbf": pred_full,
        },
    )
    exact_pair_deduplication = exact_pair_deduplication_summary(
        gold_records,
        y_test,
        {
            "best_quantum": best_q_pred,
            "tuned_full64_rbf": pred_full,
        },
    )

    for r in results:
        del r["_pred"]

    out = {
        "note": "Manual-gold validation. Training uses balanced weak labels after excluding all weak records whose (page, token) pair appears in the manual gold set.",
        "manual_gold_label_quality": weak_gold_agreement(gold_records),
        "meta": {
            "n_train_weak_excluding_gold_pairs": len(train_records),
            "n_test_gold": len(gold_records),
            "train_label_counts": dict(Counter(y_train)),
            "test_label_counts": dict(Counter(y_test)),
            "features": "HashingVectorizer char_wb (2,3)-gram, 64 features -> PCA to 4/8 for matched quantum/classical; full64 for classical control",
            "gold_unique_page_token_pairs_exact": len(
                {(r["page"], r["text"]) for r in gold_records}
            ),
            "gold_unique_page_token_pairs_casefold": len(
                {(r["page"], r["text"].casefold()) for r in gold_records}
            ),
        },
        "quantum_results": results,
        "classical_matched_controls": classical_matched,
        "classical_full64_grid_searched": {
            "best_params": full_grid.best_params_,
            "accuracy": float(accuracy_score(y_test, pred_full)),
            "f1_macro": float(f1_score(y_test, pred_full, average="macro")),
        },
        "best_quantum": {k: v for k, v in best_q.items() if k != "_pred"},
        "significance": significance,
        "lexical_overlap_diagnostic": lexical_overlap,
        "exact_pair_deduplication_sensitivity": exact_pair_deduplication,
    }
    out_path = RESULTS / "gold_qsvm_validation_results.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved: {out_path}")
    print("Best quantum:", out["best_quantum"])
    print("Full64 classical:", out["classical_full64_grid_searched"])


if __name__ == "__main__":
    main()
