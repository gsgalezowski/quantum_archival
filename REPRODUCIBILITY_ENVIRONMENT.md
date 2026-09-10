# Reproducibility environment for v1.0.0

The complete text workflow was rerun successfully on 2026-09-09 in a newly
created virtual environment outside the repository. The commands below were
executed from the repository root after installing the exact direct dependency
versions in `requirements.txt`. The complete resolved environment is frozen in
`requirements-lock.txt`.

## Platform

- Python: 3.13.2 (64-bit)
- Operating system: Microsoft Windows 10 Pro 10.0.19045 (64-bit)
- CPU: 12th Gen Intel Core i7-12700F, 12 physical cores, 20 logical processors
- Installed RAM: 33,388,320 KiB reported by the operating system (about 31.8 GiB)
- Deterministic seed used by dataset sampling, splitters, PCA and bootstrap: 42

## Installed packages

```text
cloudpickle==3.1.2
dill==0.4.1
joblib==1.6.0
lxml==6.0.2
numpy==2.1.3
pillow==12.3.0
qiskit==2.5.0
rustworkx==0.18.1
scikit-learn==1.7.1
scipy==1.17.1
stevedore==5.9.1
threadpoolctl==3.6.0
typing_extensions==4.16.0
```

## Commands

```powershell
python -m venv .venv_johd_release
.\.venv_johd_release\Scripts\python.exe -m pip install -r quantum_archival_audit\requirements.txt
cd quantum_archival_audit
..\.venv_johd_release\Scripts\python.exe tools\sanitize_pagexml_metadata.py
..\.venv_johd_release\Scripts\python.exe tools\prepare_revised_release.py
..\.venv_johd_release\Scripts\python.exe tools\build_release_zip.py --check-only
..\.venv_johd_release\Scripts\python.exe pilot2_archival_text\build_entity_dataset.py
..\.venv_johd_release\Scripts\python.exe pilot2_archival_text\entity_qsvm_experiment.py
..\.venv_johd_release\Scripts\python.exe pilot2_archival_text\classical_validation_experiments.py
..\.venv_johd_release\Scripts\python.exe pilot2_archival_text\gold_qsvm_validation.py
```

## Output checksums after the clean run

| File | SHA-256 |
|---|---|
| `pilot2_archival_text/results/entity_tokens.json` | `65D20280C7AEF2A0B0E427998BA6051E123DBBCCEC3A507BDB941881A3B3AD07` |
| `pilot2_archival_text/results/entity_qsvm_results.json` | `097BF1E13178C2160593AD6713A9840A0B637CBC9AA40BDD6927C7376CC1B57F` |
| `pilot2_archival_text/results/classical_validation_results.json` | `3C680B9E0BC062C8F3D378956CA22AB84867DEFC316C04E467D2C2B7A3F33F7E` |
| `pilot2_archival_text/results/gold_qsvm_validation_results.json` | `28EC28CA38EF5E53C5A7AE041DA51634D6C3D0DDB813D54B156EC3E3AA2D188F` |

Wall-clock timings stored inside result JSON files are hardware- and load-dependent;
predictions and accuracy values, rather than timings, are the reproducibility target.
