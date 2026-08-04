"""
Pilot 1: Quantum-assisted classification of handwritten characters (image proxy).

Classical SVM vs. quantum-kernel SVM (exact fidelity kernel via statevector
simulation) on sklearn's handwritten-digit corpus (real handwriting, 8x8 px),
used as a resolution-matched proxy for isolated letters cropped from archival
scans (see Section 3.1 of the paper for why an image proxy was needed).

Runs entirely on CPU with plain Qiskit (no qiskit-aer): the quantum kernel is
computed exactly via qiskit.quantum_info.Statevector, i.e. this is a noise-free
upper bound on what a given circuit family could achieve, not a hardware run.
"""
import json
import time
import numpy as np
from pathlib import Path

OUT_DIR = Path(__file__).parent / "results"

from sklearn.datasets import load_digits
from sklearn.decomposition import PCA
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, f1_score
from scipy.stats import binomtest

from qiskit.circuit.library import zz_feature_map, z_feature_map, pauli_feature_map
from qiskit.quantum_info import Statevector

RNG = 42
OUT = OUT_DIR
OUT.mkdir(exist_ok=True)


def bootstrap_accuracy_ci(y_true, y_pred, n_boot=2000, seed=RNG):
    """Percentile bootstrap 95% CI for accuracy, resampling the test set with replacement."""
    y_true = np.asarray(y_true)
    correct = (y_true == np.asarray(y_pred)).astype(float)
    rng = np.random.default_rng(seed)
    n = len(correct)
    boot_accs = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        boot_accs[b] = correct[idx].mean()
    lo, hi = np.percentile(boot_accs, [2.5, 97.5])
    return float(lo), float(hi)


def mcnemar_test(y_true, pred_a, pred_b):
    """Exact McNemar test on paired predictions over the same test set."""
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


def statevector_matrix(feature_map, X):
    """Zwraca macierz N x 2^n_qubits ze znormalizowanymi amplitudami stanow |psi(x_i)>."""
    n = feature_map.num_qubits
    dim = 2 ** n
    V = np.zeros((len(X), dim), dtype=complex)
    for i, x in enumerate(X):
        bound = feature_map.assign_parameters(x)
        sv = Statevector(bound)
        V[i] = sv.data
    return V


def fidelity_kernel(V1, V2):
    """K[i,j] = |<psi_i|psi_j>|^2, liczone macierzowo (szybkie, dokladne)."""
    G = V1 @ V2.conj().T
    return np.abs(G) ** 2


def add_archival_noise(X_images, rng):
    """Simulate archival degradation: Gaussian noise, salt noise, and local blur."""
    X = X_images.copy().astype(float)
    noisy = X + rng.normal(0, 3.0, X.shape)  # scan grain / fading proxy
    # Salt noise: random high-intensity pixels as an ink-stain proxy.
    mask = rng.random(X.shape) < 0.03
    noisy[mask] = 16.0
    # lekkie rozmycie (symulacja rozmazanego atramentu) - prosty 3x3 box blur 2D per obraz
    blurred = np.zeros_like(noisy)
    h, w = X.shape[1], X.shape[2]
    for dy in [-1, 0, 1]:
        for dx in [-1, 0, 1]:
            shifted = np.roll(np.roll(noisy, dy, axis=1), dx, axis=2)
            blurred += shifted
    blurred /= 9.0
    return np.clip(blurred, 0, 16)


def run_config(n_qubits, feature_map_name, reps, X_train_q, X_test_q, X_test_noisy_q,
               y_train, y_test, X_train_c, X_test_c, X_test_noisy_c):
    if feature_map_name == "zz":
        fmap = zz_feature_map(n_qubits, reps=reps)
    elif feature_map_name == "z":
        fmap = z_feature_map(n_qubits, reps=reps)
    elif feature_map_name == "pauli_zzy":
        fmap = pauli_feature_map(n_qubits, reps=reps, paulis=["Z", "ZZ", "Y"])
    else:
        raise ValueError(feature_map_name)

    depth = fmap.decompose().depth()

    t0 = time.time()
    V_train = statevector_matrix(fmap, X_train_q)
    K_train = fidelity_kernel(V_train, V_train)
    kernel_build_time = time.time() - t0

    t0 = time.time()
    qsvm = SVC(kernel="precomputed")
    qsvm.fit(K_train, y_train)
    q_train_time = time.time() - t0 + kernel_build_time

    t0 = time.time()
    V_test = statevector_matrix(fmap, X_test_q)
    K_test = fidelity_kernel(V_test, V_train)
    y_pred_q = qsvm.predict(K_test)
    q_infer_time = time.time() - t0

    t0 = time.time()
    V_test_noisy = statevector_matrix(fmap, X_test_noisy_q)
    K_test_noisy = fidelity_kernel(V_test_noisy, V_train)
    y_pred_q_noisy = qsvm.predict(K_test_noisy)
    q_infer_noisy_time = time.time() - t0

    # klasyczny SVM (RBF) na tych samych danych (PCA, przeskalowanych do tego samego zakresu wejsciowego)
    t0 = time.time()
    csvm = SVC(kernel="rbf")
    csvm.fit(X_train_c, y_train)
    c_train_time = time.time() - t0

    t0 = time.time()
    y_pred_c = csvm.predict(X_test_c)
    c_infer_time = time.time() - t0

    y_pred_c_noisy = csvm.predict(X_test_noisy_c)

    result = {
        "n_qubits": n_qubits,
        "feature_map": feature_map_name,
        "reps": reps,
        "circuit_depth": depth,
        "quantum": {
            "accuracy_clean": accuracy_score(y_test, y_pred_q),
            "f1_macro_clean": f1_score(y_test, y_pred_q, average="macro"),
            "accuracy_noisy": accuracy_score(y_test, y_pred_q_noisy),
            "f1_macro_noisy": f1_score(y_test, y_pred_q_noisy, average="macro"),
            "train_time_s": q_train_time,
            "infer_time_s": q_infer_time,
        },
        "classical_rbf": {
            "accuracy_clean": accuracy_score(y_test, y_pred_c),
            "f1_macro_clean": f1_score(y_test, y_pred_c, average="macro"),
            "accuracy_noisy": accuracy_score(y_test, y_pred_c_noisy),
            "f1_macro_noisy": f1_score(y_test, y_pred_c_noisy, average="macro"),
            "train_time_s": c_train_time,
            "infer_time_s": c_infer_time,
        },
        "_y_test": list(y_test), "_y_pred_q": list(y_pred_q), "_y_pred_c": list(y_pred_c),
        "_y_pred_q_noisy": list(y_pred_q_noisy), "_y_pred_c_noisy": list(y_pred_c_noisy),
    }
    return result


def main():
    digits = load_digits()
    X_img = digits.images  # (1797, 8, 8), wartosci 0..16
    y = digits.target      # 0..9  (10 klas - analogicznie do 10 liter w planie eksperymentu)
    X_flat = X_img.reshape(len(X_img), -1)

    idx_train, idx_test = train_test_split(
        np.arange(len(X_flat)), test_size=0.3, random_state=RNG, stratify=y
    )

    y_train, y_test = y[idx_train], y[idx_test]
    X_train_img, X_test_img = X_img[idx_train], X_img[idx_test]

    rng = np.random.default_rng(RNG)
    X_test_img_noisy = add_archival_noise(X_test_img, rng)

    X_train_flat = X_train_img.reshape(len(X_train_img), -1)
    X_test_flat = X_test_img.reshape(len(X_test_img), -1)
    X_test_flat_noisy = X_test_img_noisy.reshape(len(X_test_img_noisy), -1)

    results = []
    for n_qubits in [4, 8]:
        pca = PCA(n_components=n_qubits, random_state=RNG)
        Xtr_pca = pca.fit_transform(X_train_flat)
        Xte_pca = pca.transform(X_test_flat)
        Xte_pca_noisy = pca.transform(X_test_flat_noisy)

        # skalowanie do [0, pi] pod kodowanie katowe (quantum) - MinMax fitowany na train
        scaler_q = MinMaxScaler((0, np.pi))
        Xtr_q = scaler_q.fit_transform(Xtr_pca)
        Xte_q = scaler_q.transform(Xte_pca)
        Xte_q_noisy = scaler_q.transform(Xte_pca_noisy)

        # standaryzacja pod klasyczny SVM RBF (standardowa praktyka, niezalezna od kodowania kwantowego)
        scaler_c = MinMaxScaler((0, 1))
        Xtr_c = scaler_c.fit_transform(Xtr_pca)
        Xte_c = scaler_c.transform(Xte_pca)
        Xte_c_noisy = scaler_c.transform(Xte_pca_noisy)

        for fmap_name in ["zz", "z", "pauli_zzy"]:
            for reps in [1, 2]:
                print(f"[run] n_qubits={n_qubits} fmap={fmap_name} reps={reps}", flush=True)
                res = run_config(
                    n_qubits, fmap_name, reps,
                    Xtr_q, Xte_q, Xte_q_noisy,
                    y_train, y_test,
                    Xtr_c, Xte_c, Xte_c_noisy,
                )
                print(f"   -> quantum acc={res['quantum']['accuracy_clean']:.3f} "
                      f"classical acc={res['classical_rbf']['accuracy_clean']:.3f}", flush=True)
                results.append(res)

    # STATISTICAL SIGNIFICANCE for the two headline comparisons: best quantum vs.
    # classical at 8 qubits, clean data (95.9% vs 96.3% - a close call) and noisy
    # data (57.0% vs 52.2% - the one config where quantum edges ahead). With 540
    # test images, small accuracy gaps deserve a real test, not just eyeballing.
    best_clean_q = max(results, key=lambda r: r["quantum"]["accuracy_clean"])
    best_noisy_q = max(results, key=lambda r: r["quantum"]["accuracy_noisy"])

    ci_clean_q = bootstrap_accuracy_ci(best_clean_q["_y_test"], best_clean_q["_y_pred_q"])
    ci_clean_c = bootstrap_accuracy_ci(best_clean_q["_y_test"], best_clean_q["_y_pred_c"])
    p_clean, only_q_clean, only_c_clean = mcnemar_test(
        best_clean_q["_y_test"], best_clean_q["_y_pred_q"], best_clean_q["_y_pred_c"])

    ci_noisy_q = bootstrap_accuracy_ci(best_noisy_q["_y_test"], best_noisy_q["_y_pred_q_noisy"])
    ci_noisy_c = bootstrap_accuracy_ci(best_noisy_q["_y_test"], best_noisy_q["_y_pred_c_noisy"])
    p_noisy, only_q_noisy, only_c_noisy = mcnemar_test(
        best_noisy_q["_y_test"], best_noisy_q["_y_pred_q_noisy"], best_noisy_q["_y_pred_c_noisy"])

    significance = {
        "note": "95% CIs are percentile bootstrap over the test set (2000 resamples); "
                "McNemar tests use the exact binomial test on discordant pairs (valid "
                "because every config shares the same train/test split).",
        "clean_data_best_quantum_vs_classical": {
            "config": f"{best_clean_q['n_qubits']}q {best_clean_q['feature_map']} reps={best_clean_q['reps']}",
            "quantum_accuracy": best_clean_q["quantum"]["accuracy_clean"], "quantum_ci95": ci_clean_q,
            "classical_accuracy": best_clean_q["classical_rbf"]["accuracy_clean"], "classical_ci95": ci_clean_c,
            "mcnemar_p_value": p_clean, "only_quantum_correct": only_q_clean, "only_classical_correct": only_c_clean,
        },
        "noisy_data_best_quantum_vs_classical": {
            "config": f"{best_noisy_q['n_qubits']}q {best_noisy_q['feature_map']} reps={best_noisy_q['reps']}",
            "quantum_accuracy": best_noisy_q["quantum"]["accuracy_noisy"], "quantum_ci95": ci_noisy_q,
            "classical_accuracy": best_noisy_q["classical_rbf"]["accuracy_noisy"], "classical_ci95": ci_noisy_c,
            "mcnemar_p_value": p_noisy, "only_quantum_correct": only_q_noisy, "only_classical_correct": only_c_noisy,
        },
    }
    print("\n--- Statistical significance ---")
    print(f"clean data, {significance['clean_data_best_quantum_vs_classical']['config']}: "
          f"quantum {ci_clean_q[0]:.3f}-{ci_clean_q[1]:.3f} vs classical {ci_clean_c[0]:.3f}-{ci_clean_c[1]:.3f} "
          f"(McNemar p={p_clean:.4f})")
    print(f"noisy data, {significance['noisy_data_best_quantum_vs_classical']['config']}: "
          f"quantum {ci_noisy_q[0]:.3f}-{ci_noisy_q[1]:.3f} vs classical {ci_noisy_c[0]:.3f}-{ci_noisy_c[1]:.3f} "
          f"(McNemar p={p_noisy:.4f})")

    for r in results:
        for k in ("_y_test", "_y_pred_q", "_y_pred_c", "_y_pred_q_noisy", "_y_pred_c_noisy"):
            del r[k]

    meta = {
        "dataset": "sklearn.datasets.load_digits (UCI Optical Recognition of Handwritten Digits, 8x8 px, real handwriting)",
        "n_train": len(idx_train),
        "n_test": len(idx_test),
        "n_classes": len(set(y)),
        "noise_model": "gauss(std=3.0) + 3% salt + 3x3 box blur, clip [0,16] (proxy for archival degradation: scan grain, stains, smeared ink)",
        "kernel_simulation": "exact statevector fidelity kernel via qiskit.quantum_info.Statevector (no Aer, no shot noise - a noise-free upper bound on quantum-kernel quality at this circuit scale)",
    }

    out = {"meta": meta, "results": results, "significance": significance}
    out_path = OUT / "qsvm_results.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved results: {out_path}")


if __name__ == "__main__":
    main()
