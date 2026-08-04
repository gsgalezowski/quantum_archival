# -*- coding: utf-8 -*-
"""Draw the actual quantum feature-map circuits used in the pilots (4 qubits, for readability).

Requires `pylatexenc` in addition to requirements.txt (only needed for this
matplotlib circuit-drawing helper, not for the experiments themselves):
    pip install pylatexenc
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from qiskit.circuit.library import zz_feature_map, z_feature_map, pauli_feature_map

FIG_OUT = Path(__file__).resolve().parent.parent
FIG_OUT.mkdir(exist_ok=True)

N_QUBITS = 4  # drawn at 4 qubits for legibility; 8-qubit versions used in the experiment are the same pattern, just wider

configs = [
    ("z", z_feature_map(N_QUBITS, reps=1), "ZFeatureMap (product / non-entangling), reps=1"),
    ("zz", zz_feature_map(N_QUBITS, reps=1), "ZZFeatureMap (pairwise entangling), reps=1"),
    ("pauli_zzy", pauli_feature_map(N_QUBITS, reps=1, paulis=["Z", "ZZ", "Y"]), "PauliFeatureMap(Z, ZZ, Y), reps=1"),
]

for key, qc, title in configs:
    decomposed = qc.decompose()
    fig = decomposed.draw(output="mpl", style={"name": "bw"}, fold=-1)
    fig.suptitle(f"{title}\n{N_QUBITS} qubits, circuit depth {decomposed.depth()}", fontsize=11, y=1.02)
    fig.savefig(FIG_OUT / f"circuit_{key}.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved circuit_{key}.png (depth={decomposed.depth()}, {decomposed.num_parameters} raw params before binding -> {qc.num_parameters} input features)")

print("\nAll circuit diagrams saved to:", FIG_OUT)
