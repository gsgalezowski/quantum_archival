# -*- coding: utf-8 -*-
"""Generate real matplotlib figures from the actual pilot result JSON files."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parent.parent.parent
FIG_OUT = REPO / "figures"
FIG_OUT.mkdir(exist_ok=True)

BLUE = "#2a78d6"   # classical
AQUA = "#1baf7a"   # quantum
GRAY = "#898781"   # secondary / full-dim control
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 10,
    "axes.edgecolor": "#c3c2b7",
    "axes.labelcolor": "#0b0b0b",
    "text.color": "#0b0b0b",
    "xtick.color": "#52514e",
    "ytick.color": "#52514e",
    "axes.grid": True,
    "grid.color": "#e1e0d9",
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
})

FMAP_LABEL = {"zz": "ZZFeatureMap", "z": "ZFeatureMap", "pauli_zzy": "Pauli(Z,ZZ,Y)"}

# ---------------------------------------------------------------------------
# Pilot 1: image proxy
# ---------------------------------------------------------------------------
p1 = json.loads((REPO / "pilot1_image_proxy" / "results" / "qsvm_results.json").read_text(encoding="utf-8"))
r1 = p1["results"]

labels = [f"{r['n_qubits']}q\n{FMAP_LABEL[r['feature_map']]}\nreps={r['reps']}" for r in r1]
classical_clean = [r["classical_rbf"]["accuracy_clean"] * 100 for r in r1]
quantum_clean = [r["quantum"]["accuracy_clean"] * 100 for r in r1]
classical_noisy = [r["classical_rbf"]["accuracy_noisy"] * 100 for r in r1]
quantum_noisy = [r["quantum"]["accuracy_noisy"] * 100 for r in r1]

x = np.arange(len(labels))
w = 0.38

fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
for ax, c_vals, q_vals, title in [
    (axes[0], classical_clean, quantum_clean, "Pilot 1 — clean handwritten-digit images (8x8 px)"),
    (axes[1], classical_noisy, quantum_noisy, "Pilot 1 — simulated archival degradation (noise + stains + blur)"),
]:
    ax.bar(x - w / 2, c_vals, width=w, color=BLUE, label="Classical SVM (RBF)")
    ax.bar(x + w / 2, q_vals, width=w, color=AQUA, label="Quantum kernel (exact fidelity)")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_ylim(0, 105)
    for xi, v in zip(x - w / 2, c_vals):
        ax.text(xi, v + 1.5, f"{v:.0f}", ha="center", fontsize=7.5, color=BLUE)
    for xi, v in zip(x + w / 2, q_vals):
        ax.text(xi, v + 1.5, f"{v:.0f}", ha="center", fontsize=7.5, color=AQUA)

axes[1].set_xticks(x)
axes[1].set_xticklabels(labels, fontsize=7.5)
axes[0].legend(loc="lower right", frameon=False)
fig.suptitle("Pilot 1: classical vs. quantum-kernel SVM on real handwritten digits (12 configurations)",
             fontsize=12, y=0.995)
fig.tight_layout(rect=[0, 0, 1, 0.98])
fig.savefig(FIG_OUT / "pilot1_accuracy_all_configs.png", dpi=160)
fig.savefig(FIG_OUT / "pilot1_accuracy_all_configs.pdf")
plt.close(fig)
print("Saved pilot1_accuracy_all_configs.png")

# Depth-collapse chart (exponential concentration), 8 qubits
fig, ax = plt.subplots(figsize=(7, 5))
fmaps = ["zz", "z", "pauli_zzy"]
colors = {"zz": AQUA, "z": "#eda100", "pauli_zzy": "#4a3aa7"}
for fm in fmaps:
    pts = [(r["reps"], r["quantum"]["accuracy_clean"] * 100) for r in r1
           if r["n_qubits"] == 8 and r["feature_map"] == fm]
    pts.sort()
    reps_v = [p[0] for p in pts]
    acc_v = [p[1] for p in pts]
    ax.plot(reps_v, acc_v, marker="o", color=colors[fm], linewidth=2, markersize=7,
            label=FMAP_LABEL[fm])
classical_8q = r1[[i for i, r in enumerate(r1) if r["n_qubits"] == 8][0]]["classical_rbf"]["accuracy_clean"] * 100
ax.axhline(classical_8q, color=BLUE, linestyle="--", linewidth=1.5, label="Classical SVM (RBF), 8 qubits' worth of features")
ax.set_xticks([1, 2])
ax.set_xlabel("Circuit repetitions (reps)")
ax.set_ylabel("Accuracy on clean data (%)")
ax.set_title("Pilot 1, 8 qubits — deeper circuits collapse quantum-kernel accuracy\n(exponential concentration)", fontsize=11)
ax.set_ylim(40, 100)
ax.legend(frameon=False, fontsize=8.5)
fig.tight_layout()
fig.savefig(FIG_OUT / "pilot1_depth_collapse.png", dpi=160)
fig.savefig(FIG_OUT / "pilot1_depth_collapse.pdf")
plt.close(fig)
print("Saved pilot1_depth_collapse.png")

# ---------------------------------------------------------------------------
# Pilot 2: archival text tokens
# ---------------------------------------------------------------------------
p2 = json.loads((REPO / "pilot2_archival_text" / "results" / "entity_qsvm_results.json").read_text(encoding="utf-8"))
r2 = p2["results"]
ctrl = p2["classical_full_dim_control"]

best_q = max(r2, key=lambda r: r["quantum"]["accuracy"])
best_c_matched = max(r2, key=lambda r: r["classical_rbf"]["accuracy"])

fig, ax = plt.subplots(figsize=(6.5, 5))
best_q_label = f"{FMAP_LABEL[best_q['feature_map']]}, {best_q['n_qubits']} qubits"
matched_tuned = p2["classical_matched_tuned_control"][str(best_q["n_qubits"])]
bars_labels = [f"Classical RBF\n(tuned, same {best_q['n_qubits']}-dim budget)", f"Quantum kernel\n({best_q_label})", "Classical RBF\n(full 64-dim, tuned)"]
bars_vals = [matched_tuned["accuracy"] * 100,
             best_q["quantum"]["accuracy"] * 100,
             ctrl["grid_searched"]["accuracy"] * 100]
bars_colors = [BLUE, AQUA, GRAY]
bars = ax.bar(bars_labels, bars_vals, color=bars_colors, width=0.55)
for b, v in zip(bars, bars_vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}%", ha="center", fontsize=10, fontweight="bold")
ax.set_ylabel("Accuracy (%)")
ax.set_ylim(0, 105)
ax.set_title("Pilot 2 - real archival token classification\n(6 weak categories, Kraśnik; primarily 1918 birth-register material)", fontsize=11)
fig.tight_layout()
fig.savefig(FIG_OUT / "pilot2_accuracy_comparison.png", dpi=160)
fig.savefig(FIG_OUT / "pilot2_accuracy_comparison.pdf")
plt.close(fig)
print("Saved pilot2_accuracy_comparison.png")

# Per-class report (parse the saved classification_report strings)
def parse_report(txt):
    rows = {}
    for line in txt.strip().split("\n")[1:]:
        parts = line.split()
        if len(parts) >= 5 and parts[0] not in ("accuracy", "macro", "weighted"):
            cls = parts[0]
            try:
                prec, rec, f1 = float(parts[1]), float(parts[2]), float(parts[3])
            except ValueError:
                continue
            rows[cls] = (prec, rec, f1)
    return rows

rep_q = parse_report(p2["best_quantum_classification_report"])
rep_c = parse_report(p2["best_classical_classification_report"])
classes = list(rep_q.keys())

fig, ax = plt.subplots(figsize=(9, 5))
x = np.arange(len(classes))
w = 0.38
f1_q = [rep_q[c][2] * 100 for c in classes]
f1_c = [rep_c[c][2] * 100 for c in classes]
ax.bar(x - w / 2, f1_c, width=w, color=BLUE, label=f"Classical RBF (tuned, matched {best_q['n_qubits']}-dim budget)")
ax.bar(x + w / 2, f1_q, width=w, color=AQUA, label=f"Quantum kernel ({best_q_label})")
ax.set_xticks(x)
ax.set_xticklabels(classes)
ax.set_ylabel("F1-score (%)")
ax.set_ylim(0, 105)
ax.set_title("Pilot 2 — per-class F1, best quantum vs. best matched-budget classical config", fontsize=11)
ax.legend(frameon=False, fontsize=8.5)
fig.tight_layout()
fig.savefig(FIG_OUT / "pilot2_per_class_f1.png", dpi=160)
fig.savefig(FIG_OUT / "pilot2_per_class_f1.pdf")
plt.close(fig)
print("Saved pilot2_per_class_f1.png")

print("\nAll charts saved to:", FIG_OUT)
