# -*- coding: utf-8 -*-
"""
Pilot 2: classification of tokens from real civil-register transcriptions from
Kraśnik (primarily 1918 birth-register material) into 6 token categories (PERSON, PLACE, MONTH, NUMBER,
ROLE, OTHER) obtained via distant supervision (see build_entity_dataset.py) -
classical SVM (RBF) vs. exact quantum fidelity kernel (statevector simulation,
Qiskit 2.5, no qiskit-aer).

Features: character n-gram hashing (HashingVectorizer) -> PCA -> (a) MinMax
[0,1] for the classical RBF baseline, (b) MinMax [0, pi] for angle encoding in
the quantum circuit. Deliberately the same methodology as Pilot 1 (digit
images), to demonstrate the pipeline transfers across modalities (image vs.
text).

IMPORTANT: also includes a fairness control - a classical RBF SVM trained on
the FULL (un-reduced) feature space, since the PCA-to-qubit-count bottleneck
is an artifact of the quantum simulation budget, not a real constraint on
classical methods. Skipping this control would make the comparison misleading.
"""
import json
import time
import random
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.decomposition import PCA
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import accuracy_score, f1_score, classification_report
from scipy.stats import binomtest

from qiskit.circuit.library import zz_feature_map, z_feature_map, pauli_feature_map
from qiskit.quantum_info import Statevector

RNG = 42
OUT = Path(__file__).parent / "results"
OUT.mkdir(exist_ok=True)
# With the full 100-page corpus these request 140 tokens/class; the stratified
# 70/30 split below yields 98 training and 42 test rows per class. The bundled 30-page demo sample
# has fewer tokens for the rarer classes (e.g. MONTH) - load_balanced_subset()
# automatically scales down to whatever is available, so the script always runs,
# but exact historical random-token outputs require the full corpus (see README).
PER_CLASS_TRAIN = 100
PER_CLASS_TEST = 40


def statevector_matrix(feature_map, X):
    n = feature_map.num_qubits
    dim = 2 ** n
    V = np.zeros((len(X), dim), dtype=complex)
    for i, x in enumerate(X):
        bound = feature_map.assign_parameters(x)
        V[i] = Statevector(bound).data
    return V


def fidelity_kernel(V1, V2):
    G = V1 @ V2.conj().T
    return np.abs(G) ** 2


def bootstrap_accuracy_ci(y_true, y_pred, n_boot=2000, seed=RNG):
    """Percentile bootstrap 95% CI for accuracy, resampling the test set with replacement."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    correct = (y_true == y_pred).astype(float)
    rng = np.random.default_rng(seed)
    n = len(correct)
    boot_accs = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        boot_accs[b] = correct[idx].mean()
    lo, hi = np.percentile(boot_accs, [2.5, 97.5])
    return float(lo), float(hi)


def mcnemar_test(y_true, pred_a, pred_b):
    """Exact McNemar test on paired predictions over the SAME test set.
    Returns (p_value, n_only_a_correct, n_only_b_correct). A small p-value means
    the two classifiers' error patterns differ by more than chance - i.e. the
    accuracy gap is unlikely to be a sampling artifact of this one test set."""
    y_true = np.asarray(y_true)
    a_correct = np.asarray(pred_a) == y_true
    b_correct = np.asarray(pred_b) == y_true
    only_a = int(np.sum(a_correct & ~b_correct))
    only_b = int(np.sum(~a_correct & b_correct))
    n_discordant = only_a + only_b
    if n_discordant == 0:
        return 1.0, only_a, only_b
    p = binomtest(min(only_a, only_b), n_discordant, 0.5).pvalue
    return float(p), only_a, only_b


def load_balanced_subset():
    data = json.loads((OUT / "entity_tokens.json").read_text(encoding="utf-8"))
    by_label = {}
    for rec in data["tokens"]:
        by_label.setdefault(rec["label"], []).append(rec["text"])

    min_available = min(len(v) for v in by_label.values())
    need = min(PER_CLASS_TRAIN + PER_CLASS_TEST, min_available)
    if need < PER_CLASS_TRAIN + PER_CLASS_TEST:
        print(f"[warn] only {min_available} tokens available for the rarest class - "
              f"using {need}/class instead of {PER_CLASS_TRAIN + PER_CLASS_TEST}/class "
              f"(run build_entity_dataset.py on the full 100-page corpus to reproduce the archived output)")

    rng = random.Random(RNG)
    texts, labels = [], []
    for lbl, items in by_label.items():
        items = items[:]
        rng.shuffle(items)
        chosen = items[:need]
        texts.extend(chosen)
        labels.extend([lbl] * len(chosen))
    return texts, labels


def run_config(n_qubits, fmap_name, reps, Xtr_q, Xte_q, y_train, y_test, Xtr_c, Xte_c):
    if fmap_name == "zz":
        fmap = zz_feature_map(n_qubits, reps=reps)
    elif fmap_name == "z":
        fmap = z_feature_map(n_qubits, reps=reps)
    elif fmap_name == "pauli_zzy":
        fmap = pauli_feature_map(n_qubits, reps=reps, paulis=["Z", "ZZ", "Y"])
    else:
        raise ValueError(fmap_name)

    depth = fmap.decompose().depth()

    t0 = time.time()
    V_train = statevector_matrix(fmap, Xtr_q)
    K_train = fidelity_kernel(V_train, V_train)
    build_time = time.time() - t0

    t0 = time.time()
    qsvm = SVC(kernel="precomputed")
    qsvm.fit(K_train, y_train)
    q_train_time = time.time() - t0 + build_time

    t0 = time.time()
    V_test = statevector_matrix(fmap, Xte_q)
    K_test = fidelity_kernel(V_test, V_train)
    y_pred_q = qsvm.predict(K_test)
    q_infer_time = time.time() - t0

    t0 = time.time()
    csvm = SVC(kernel="rbf")
    csvm.fit(Xtr_c, y_train)
    c_train_time = time.time() - t0

    t0 = time.time()
    y_pred_c = csvm.predict(Xte_c)
    c_infer_time = time.time() - t0

    return {
        "n_qubits": n_qubits, "feature_map": fmap_name, "reps": reps, "circuit_depth": depth,
        "quantum": {
            "accuracy": accuracy_score(y_test, y_pred_q),
            "f1_macro": f1_score(y_test, y_pred_q, average="macro"),
            "train_time_s": q_train_time, "infer_time_s": q_infer_time,
        },
        "classical_rbf": {
            "accuracy": accuracy_score(y_test, y_pred_c),
            "f1_macro": f1_score(y_test, y_pred_c, average="macro"),
            "train_time_s": c_train_time, "infer_time_s": c_infer_time,
        },
        "_y_test": list(y_test), "_y_pred_q": list(y_pred_q), "_y_pred_c": list(y_pred_c),
    }


def main():
    texts, labels = load_balanced_subset()
    print(f"Loaded {len(texts)} tokens, classes: {sorted(set(labels))}")

    vec = HashingVectorizer(analyzer="char_wb", ngram_range=(2, 3), n_features=64,
                             alternate_sign=False, lowercase=True)
    X = vec.transform(texts).toarray()

    idx_train, idx_test = train_test_split(
        np.arange(len(texts)), test_size=0.3, random_state=RNG, stratify=labels
    )
    y = np.array(labels)
    y_train, y_test = y[idx_train], y[idx_test]
    X_train_raw, X_test_raw = X[idx_train], X[idx_test]

    results = []
    classical_matched_tuned_control = {}
    matched_tuned_predictions = {}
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

        t0 = time.time()
        matched_grid = GridSearchCV(SVC(kernel="rbf"),
                                    {"C": [0.1, 1, 10, 100],
                                     "gamma": ["scale", "auto", 0.01, 0.1, 1]},
                                    cv=3)
        matched_grid.fit(Xtr_c, y_train)
        matched_tuned_train_time = time.time() - t0
        pred_matched_tuned = matched_grid.best_estimator_.predict(Xte_c)
        matched_tuned_predictions[n_qubits] = pred_matched_tuned
        classical_matched_tuned_control[str(n_qubits)] = {
            "note": "classical RBF SVM grid search on the same PCA-reduced feature budget "
                    "used by the quantum kernel for this qubit count",
            "best_params": matched_grid.best_params_,
            "accuracy": accuracy_score(y_test, pred_matched_tuned),
            "f1_macro": f1_score(y_test, pred_matched_tuned, average="macro"),
            "train_time_s": matched_tuned_train_time,
        }

        for fmap_name in ["zz", "z", "pauli_zzy"]:
            print(f"[run] n_qubits={n_qubits} fmap={fmap_name} reps=1", flush=True)
            res = run_config(n_qubits, fmap_name, 1, Xtr_q, Xte_q, y_train, y_test, Xtr_c, Xte_c)
            print(f"   -> quantum acc={res['quantum']['accuracy']:.3f} "
                  f"classical acc={res['classical_rbf']['accuracy']:.3f}", flush=True)
            results.append(res)

    # FAIRNESS CONTROL: classical RBF on the FULL 64 features (no artificial
    # restriction to the qubit count) - PCA down to 4/8 dims is a constraint
    # imposed by the quantum simulator, not by the classical method, so
    # omitting this baseline would make the comparison misleading.
    scaler_full = MinMaxScaler((0, 1))
    Xtr_full = scaler_full.fit_transform(X_train_raw)
    Xte_full = scaler_full.transform(X_test_raw)

    t0 = time.time()
    svm_full_default = SVC(kernel="rbf")
    svm_full_default.fit(Xtr_full, y_train)
    full_default_train_time = time.time() - t0
    pred_full_default = svm_full_default.predict(Xte_full)

    t0 = time.time()
    grid = GridSearchCV(SVC(kernel="rbf"),
                         {"C": [0.1, 1, 10, 100], "gamma": ["scale", "auto", 0.01, 0.1, 1]},
                         cv=3)
    grid.fit(Xtr_full, y_train)
    full_tuned_train_time = time.time() - t0
    pred_full_tuned = grid.best_estimator_.predict(Xte_full)

    classical_full_dim_control = {
        "note": "classical RBF SVM on the full 64 features (no PCA to qubit count) - "
                "an honest classical 'ceiling', not artificially limited to the qubit budget",
        "default_params": {
            "accuracy": accuracy_score(y_test, pred_full_default),
            "f1_macro": f1_score(y_test, pred_full_default, average="macro"),
            "train_time_s": full_default_train_time,
        },
        "grid_searched": {
            "best_params": grid.best_params_,
            "accuracy": accuracy_score(y_test, pred_full_tuned),
            "f1_macro": f1_score(y_test, pred_full_tuned, average="macro"),
            "train_time_s": full_tuned_train_time,
        },
    }
    print("\n--- Fairness control: classical RBF on the full 64 features ---")
    print("default hyperparameters: acc=", classical_full_dim_control["default_params"]["accuracy"])
    print("grid search:", grid.best_params_, "acc=", classical_full_dim_control["grid_searched"]["accuracy"])

    # full classification report for the best quantum and classical configs
    best_q = max(results, key=lambda r: r["quantum"]["accuracy"])
    report_q = classification_report(best_q["_y_test"], best_q["_y_pred_q"], zero_division=0)
    report_c = classification_report(
        y_test, matched_tuned_predictions[best_q["n_qubits"]], zero_division=0
    )

    # STATISTICAL SIGNIFICANCE. A single 70/30 split with 252 test tokens (42/class)
    # is a small sample: a handful of flipped predictions can move accuracy by
    # several points. Point estimates alone invite the obvious reviewer question
    # "is that gap real or sampling noise?". We answer
    # it two ways on the SAME test set (all configs share one train/test split,
    # so predictions are paired): a percentile bootstrap 95% CI per method, and
    # an exact McNemar test between the paired quantum/classical predictions.
    ci_quantum = bootstrap_accuracy_ci(best_q["_y_test"], best_q["_y_pred_q"])
    ci_classical_matched = bootstrap_accuracy_ci(best_q["_y_test"], best_q["_y_pred_c"])
    best_q_matched_tuned_pred = matched_tuned_predictions[best_q["n_qubits"]]
    ci_classical_matched_tuned = bootstrap_accuracy_ci(y_test, best_q_matched_tuned_pred)
    ci_classical_fulldim = bootstrap_accuracy_ci(y_test, pred_full_tuned)

    p_matched, only_q_matched, only_c_matched = mcnemar_test(
        best_q["_y_test"], best_q["_y_pred_q"], best_q["_y_pred_c"])
    p_matched_tuned, only_q_matched_tuned, only_c_matched_tuned = mcnemar_test(
        y_test, best_q["_y_pred_q"], best_q_matched_tuned_pred)
    p_fulldim, only_q_fulldim, only_full = mcnemar_test(
        y_test, best_q["_y_pred_q"], pred_full_tuned)

    significance = {
        "note": "95% CIs are percentile bootstrap over the test set (2000 resamples); "
                "McNemar tests use the exact binomial test on discordant pairs from the "
                "SAME test set (valid because every config shares one train/test split).",
        "quantum_best": {"accuracy": best_q["quantum"]["accuracy"], "ci95": ci_quantum},
        "classical_matched_budget": {"accuracy": best_q["classical_rbf"]["accuracy"], "ci95": ci_classical_matched},
        "classical_matched_budget_tuned": {
            "accuracy": classical_matched_tuned_control[str(best_q["n_qubits"])]["accuracy"],
            "ci95": ci_classical_matched_tuned,
            "best_params": classical_matched_tuned_control[str(best_q["n_qubits"])]["best_params"],
        },
        "classical_full_dim_tuned": {"accuracy": classical_full_dim_control["grid_searched"]["accuracy"], "ci95": ci_classical_fulldim},
        "mcnemar_quantum_vs_matched_classical": {
            "p_value": p_matched, "only_quantum_correct": only_q_matched, "only_classical_correct": only_c_matched,
        },
        "mcnemar_quantum_vs_tuned_matched_classical": {
            "p_value": p_matched_tuned, "only_quantum_correct": only_q_matched_tuned,
            "only_classical_correct": only_c_matched_tuned,
        },
        "mcnemar_quantum_vs_fulldim_classical": {
            "p_value": p_fulldim, "only_quantum_correct": only_q_fulldim, "only_classical_correct": only_full,
        },
    }
    print("\n--- Statistical significance ---")
    print(f"quantum (matched budget):   {ci_quantum[0]:.3f}-{ci_quantum[1]:.3f} (95% CI)")
    print(f"classical (matched budget): {ci_classical_matched[0]:.3f}-{ci_classical_matched[1]:.3f} (95% CI)")
    print(f"classical (matched tuned):  {ci_classical_matched_tuned[0]:.3f}-{ci_classical_matched_tuned[1]:.3f} (95% CI)")
    print(f"classical (full-dim tuned): {ci_classical_fulldim[0]:.3f}-{ci_classical_fulldim[1]:.3f} (95% CI)")
    print(f"McNemar quantum vs matched classical: p={p_matched:.2e} "
          f"(only-quantum-correct={only_q_matched}, only-classical-correct={only_c_matched})")
    print(f"McNemar quantum vs tuned matched classical: p={p_matched_tuned:.4f} "
          f"(only-quantum-correct={only_q_matched_tuned}, "
          f"only-classical-correct={only_c_matched_tuned})")
    print(f"McNemar quantum vs full-dim classical: p={p_fulldim:.4f} "
          f"(only-quantum-correct={only_q_fulldim}, only-classical-correct={only_full})")

    for r in results:
        del r["_y_test"], r["_y_pred_q"], r["_y_pred_c"]

    out = {
        "meta": {
            "dataset": "tokens from metric-book / parish civil-registry transcriptions from Kraśnik (primarily 1918 birth-register material), "
                       "labeled via distant supervision (gazetteers + heuristics)",
            "n_train": len(idx_train), "n_test": len(idx_test),
            "classes": sorted(set(labels)),
            "features": "HashingVectorizer char_wb (2,3)-gram, 64 features -> PCA to 4/8",
        },
        "results": results,
        "classical_matched_tuned_control": classical_matched_tuned_control,
        "classical_full_dim_control": classical_full_dim_control,
        "significance": significance,
        "best_quantum_classification_report": report_q,
        "best_classical_classification_report": report_c,
        "classification_report_note": "The quantum report is for the accuracy-selected quantum configuration; the classical report is for the tuned matched-dimensional RBF using the same dimensional budget.",
    }
    (OUT / "entity_qsvm_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nSaved results: entity_qsvm_results.json")
    print("\n--- Best quantum config classification report ---")
    print(report_q)
    print("\n--- Best classical config classification report ---")
    print(report_c)


if __name__ == "__main__":
    main()
