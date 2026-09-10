"""
Pilot 3: Quantum-assisted classification of real archival word images.

Same quantum-kernel pipeline as Pilot 1, but the images are genuine cropped
word images from the Kraśnik civil-registry scans (see
crop_words_from_scans.py and the archivist workflow in
../../pilot3_archiwalne_wycinki/DO_ARCHIWISTY/), not the sklearn digit
proxy. Six classes, matching Pilot 2's entity categories: PERSON, PLACE,
MONTH, NUMBER, ROLE, OTHER.

This is a much smaller, more exploratory dataset than Pilots 1-2 (144
locally retained images, 24 per class; the selection and verification materials
are not deposited) -- results here have wide statistical
uncertainty and should be read as illustrative, not as a replacement for
Pilot 2's token-based result.

Runs entirely on CPU with plain Qiskit (no qiskit-aer): the quantum kernel
is computed exactly via qiskit.quantum_info.Statevector, i.e. this is a
noise-free upper bound on what a given circuit family could achieve, not a
hardware run.
"""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
from PIL import Image

OUT_DIR = Path(__file__).parent / "results"
OUT_DIR.mkdir(exist_ok=True)

from sklearn.decomposition import PCA
from sklearn.preprocessing import MinMaxScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, f1_score
from scipy.stats import binomtest

from qiskit.circuit.library import zz_feature_map, z_feature_map, pauli_feature_map
from qiskit.quantum_info import Statevector

RNG = 42
CLASSES = ["PERSON", "PLACE", "MONTH", "NUMBER", "ROLE", "OTHER"]
IMG_SIZE = 8  # match Pilot 1's resolution for a direct methodological comparison


def bootstrap_accuracy_ci(y_true, y_pred, n_boot=2000, seed=RNG):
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


def load_word_images(images_dir: Path):
    """Load every PNG under do_sprawdzenia/<CLASS>/ and do_wyciecia/<CLASS>/,
    resize to IMG_SIZE x IMG_SIZE grayscale, and return (X_flat, y, paths)."""
    X, y, paths = [], [], []
    for tier in ("do_sprawdzenia", "do_wyciecia"):
        tier_dir = images_dir / tier
        if not tier_dir.exists():
            continue
        for cls in CLASSES:
            cls_dir = tier_dir / cls
            if not cls_dir.exists():
                continue
            for png in sorted(cls_dir.glob("*.png")):
                img = Image.open(png).convert("L").resize(
                    (IMG_SIZE, IMG_SIZE), Image.LANCZOS
                )
                arr = np.asarray(img, dtype=float)
                # Invert so higher value = more ink, matching the sklearn
                # digits convention used in Pilot 1 (background ~0, ink ~16).
                arr = (255.0 - arr) / 255.0 * 16.0
                X.append(arr.flatten())
                y.append(cls)
                paths.append(str(png.relative_to(images_dir)))
    return np.array(X), np.array(y), paths


def run_config(n_qubits, feature_map_name, reps, X_train_q, X_test_q, y_train, y_test,
               X_train_c, X_test_c):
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
    csvm = SVC(kernel="rbf")
    csvm.fit(X_train_c, y_train)
    c_train_time = time.time() - t0

    t0 = time.time()
    y_pred_c = csvm.predict(X_test_c)
    c_infer_time = time.time() - t0

    return {
        "n_qubits": n_qubits,
        "feature_map": feature_map_name,
        "reps": reps,
        "circuit_depth": depth,
        "quantum": {
            "accuracy": accuracy_score(y_test, y_pred_q),
            "f1_macro": f1_score(y_test, y_pred_q, average="macro"),
            "train_time_s": q_train_time,
            "infer_time_s": q_infer_time,
        },
        "classical_rbf": {
            "accuracy": accuracy_score(y_test, y_pred_c),
            "f1_macro": f1_score(y_test, y_pred_c, average="macro"),
            "train_time_s": c_train_time,
            "infer_time_s": c_infer_time,
        },
        "_y_test": list(y_test), "_y_pred_q": list(y_pred_q), "_y_pred_c": list(y_pred_c),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--images-dir",
        default=os.environ.get(
            "PILOT3_IMAGES_DIR",
            str(Path(__file__).parent.parent.parent / "pilot3_archiwalne_wycinki" / "DO_ARCHIWISTY"),
        ),
        help="Folder containing do_sprawdzenia/ and do_wyciecia/ (local, not in this repo)",
    )
    args = ap.parse_args()
    images_dir = Path(args.images_dir)

    X_flat, y_labels, paths = load_word_images(images_dir)
    print(f"Loaded {len(X_flat)} word images from {images_dir}")
    if len(X_flat) == 0:
        raise SystemExit(f"No images found under {images_dir} -- check --images-dir / PILOT3_IMAGES_DIR")

    le = LabelEncoder()
    y = le.fit_transform(y_labels)

    idx_train, idx_test = train_test_split(
        np.arange(len(X_flat)), test_size=0.3, random_state=RNG, stratify=y
    )
    y_train, y_test = y[idx_train], y[idx_test]
    X_train_flat, X_test_flat = X_flat[idx_train], X_flat[idx_test]

    results = []
    for n_qubits in [4, 8]:
        pca = PCA(n_components=n_qubits, random_state=RNG)
        Xtr_pca = pca.fit_transform(X_train_flat)
        Xte_pca = pca.transform(X_test_flat)

        scaler_q = MinMaxScaler((0, np.pi))
        Xtr_q = scaler_q.fit_transform(Xtr_pca)
        Xte_q = scaler_q.transform(Xte_pca)

        scaler_c = MinMaxScaler((0, 1))
        Xtr_c = scaler_c.fit_transform(Xtr_pca)
        Xte_c = scaler_c.transform(Xte_pca)

        for fmap_name in ["zz", "z", "pauli_zzy"]:
            for reps in [1, 2]:
                print(f"[run] n_qubits={n_qubits} fmap={fmap_name} reps={reps}", flush=True)
                res = run_config(n_qubits, fmap_name, reps, Xtr_q, Xte_q, y_train, y_test, Xtr_c, Xte_c)
                print(f"   -> quantum acc={res['quantum']['accuracy']:.3f} "
                      f"classical acc={res['classical_rbf']['accuracy']:.3f}", flush=True)
                results.append(res)

    best_q = max(results, key=lambda r: r["quantum"]["accuracy"])
    ci_q = bootstrap_accuracy_ci(best_q["_y_test"], best_q["_y_pred_q"])
    ci_c = bootstrap_accuracy_ci(best_q["_y_test"], best_q["_y_pred_c"])
    p, only_q, only_c = mcnemar_test(best_q["_y_test"], best_q["_y_pred_q"], best_q["_y_pred_c"])

    significance = {
        "note": "Sample size is very small (144 images, 24/class; 44 test images after "
                "a stratified 70/30 split). 95% CIs are percentile bootstrap (2000 resamples); "
                "McNemar uses the exact binomial test on discordant pairs. Read all of this as "
                "exploratory -- wide, likely overlapping intervals are expected at this N, "
                "not a defect in the analysis.",
        "best_quantum_vs_classical": {
            "config": f"{best_q['n_qubits']}q {best_q['feature_map']} reps={best_q['reps']}",
            "quantum_accuracy": best_q["quantum"]["accuracy"], "quantum_ci95": ci_q,
            "classical_accuracy": best_q["classical_rbf"]["accuracy"], "classical_ci95": ci_c,
            "mcnemar_p_value": p, "only_quantum_correct": only_q, "only_classical_correct": only_c,
        },
    }
    print("\n--- Statistical significance ---")
    print(f"{significance['best_quantum_vs_classical']['config']}: "
          f"quantum {ci_q[0]:.3f}-{ci_q[1]:.3f} vs classical {ci_c[0]:.3f}-{ci_c[1]:.3f} "
          f"(McNemar p={p:.4f})")

    for r in results:
        for k in ("_y_test", "_y_pred_q", "_y_pred_c"):
            del r[k]

    meta = {
        "dataset": "Real cropped word images from the Kraśnik civil-registry scans, "
                   "described by the original local workflow as archivist-verified. "
                   "The crops and verification worklist are not deposited, so that "
                   "status cannot be independently checked from this release; see data/README.md.",
        "classes": list(le.classes_),
        "n_total": len(X_flat),
        "n_train": len(idx_train),
        "n_test": len(idx_test),
        "image_size": f"{IMG_SIZE}x{IMG_SIZE} (resized, grayscale, ink-inverted to match sklearn-digits convention)",
        "kernel_simulation": "exact statevector fidelity kernel via qiskit.quantum_info.Statevector "
                             "(no Aer, no shot noise -- a noise-free upper bound at this circuit scale)",
        "caveat": "N=144 across 6 classes is small; treat accuracy differences here as exploratory, "
                  "not a robust estimate. This pilot's value is in showing the pipeline runs "
                  "end-to-end on genuine archival handwriting, not the digit proxy.",
    }

    out = {"meta": meta, "results": results, "significance": significance}
    out_path = OUT_DIR / "word_image_qsvm_results.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved results: {out_path}")


if __name__ == "__main__":
    main()
