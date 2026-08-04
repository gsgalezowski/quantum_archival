# Figure generation scripts

These regenerate every figure in `../` from the actual result JSONs, the
actual bundled archival corpus, and the actual pilot scripts (run as
subprocesses for the terminal screenshots) — nothing here is mocked up.

```bash
pip install -r ../../requirements.txt
pip install pylatexenc   # only needed for make_circuit_diagrams.py

python make_charts.py               # pilot1/pilot2 accuracy + depth-collapse charts
python make_circuit_diagrams.py     # ZFeatureMap / ZZFeatureMap / Pauli circuit diagrams
python make_terminal_screenshot.py  # runs both pilots for real, captures real stdout
python make_segmentation_examples.py  # word-segmentation + line-annotation figures
```

Run `make_charts.py` and the pilot scripts themselves first if you want the
charts to reflect a fresh run rather than the results already committed in
`results/*.json`.
