# Archival Text and Word-Image Dataset for Kernel-Based Historical Document Analysis

This repository provides a reusable dataset and reproducible workflow for
historical-document analysis on Polish civil-registry records from Kraśnik,
1918-1921. It is prepared as the companion repository for a data paper intended
for the *Journal of Open Humanities Data*.

The repository is framed as archival-science and digital-humanities
infrastructure. The quantum-kernel experiments included here are a documented
reuse case and benchmarking workflow. They do not claim quantum advantage and
they do not claim that current quantum hardware improves archival practice.
All quantum-kernel results are exact statevector simulations of small circuits
run on classical hardware.

## Contents

The release contains:

- 99 manually prepared page-level text transcriptions from a public archival
  source, with PAGE-XML files where available;
- a 30-page text subset for quick smoke tests;
- weak token-level entity labels generated from archival regularities;
- a 480-token manually checked gold-label set;
- scripts for building token datasets and running classical and quantum-kernel
  baselines;
- result JSON files for the reported pilot studies;
- figures and article files documenting the exploratory analysis;
- provenance notes that identify the source unit in Szukaj w Archiwach.

Original scan images are not redistributed in this repository. The source
scans are public archival materials available through Szukaj w Archiwach:

<https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/39314927>

## Repository Layout

```text
article/
  article.tex
  article.pdf
  references.bib

data/
  README.md
  provenance_template.md
  krasnik_1918_1921_metric_books/
  sample_transcriptions/

figures/
  generate_figures/
  *.png
  *.pdf

pilot1_image_proxy/
  qsvm_experiment.py
  results/qsvm_results.json

pilot2_archival_text/
  build_entity_dataset.py
  entity_qsvm_experiment.py
  classical_validation_experiments.py
  gold_qsvm_validation.py
  manual_gold/gold_labels.csv
  results/*.json

pilot3_archival_images/
  crop_words_from_scans.py
  word_image_qsvm_experiment.py
  results/word_image_qsvm_results.json

CITATION.cff
DATA_LICENSE.md
LICENSE
requirements.txt
```

## Data Source

- Archive: Archiwum Państwowe w Lublinie
- Fonds: Akta stanu cywilnego Parafii Rzymskokatolickiej w Kraśniku
- Unit signature: 35/1850/0/2.1/24
- Unit title: Księga urodzeń
- Unit date range: 1917-1921
- Project corpus: selected transcribed pages from 1918-1921
- Source portal: Szukaj w Archiwach
- Source URL: <https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/39314927>

## Quick Start

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

Run the token-dataset build and main text experiments:

```bash
python pilot2_archival_text/build_entity_dataset.py
python pilot2_archival_text/entity_qsvm_experiment.py
python pilot2_archival_text/classical_validation_experiments.py
python pilot2_archival_text/gold_qsvm_validation.py
```

Run the image-proxy experiment:

```bash
python pilot1_image_proxy/qsvm_experiment.py
```

Pilot 3 requires a local folder containing the original scans downloaded from
Szukaj w Archiwach. The repository does not include those scan images.

```bash
python pilot3_archival_images/crop_words_from_scans.py ^
  --scans-dir C:\path\to\local\scans ^
  --gold-csv pilot2_archival_text\manual_gold\gold_labels.csv ^
  --out-dir C:\path\to\local\crops ^
  --per-class 200
```

After manual verification of cropped word images:

```bash
python pilot3_archival_images/word_image_qsvm_experiment.py ^
  --images-dir C:\path\to\verified\word_images
```

## Reported Pilot Results

The strongest empirical result is conditional and should be read cautiously:
on archival token classification, a quantum kernel is competitive with a tuned
classical RBF SVM under the same 8-dimensional PCA feature budget. A classical
RBF SVM using the full 64-dimensional representation remains numerically
stronger. The real word-image pilot is explicitly exploratory and negative:
both classical and quantum-kernel methods perform only modestly above chance
on the small verified image set.

These results are included to demonstrate one possible reuse of the archival
dataset and workflow. The primary value of the release is the reusable
historical-document dataset, provenance record, labels, scripts, and baseline
results.

## Citation

Please cite the archived Zenodo release DOI once it is available. The
repository metadata are provided in `CITATION.cff` and `.zenodo.json` so that
GitHub and Zenodo can generate a stable citation automatically.

## License

Code is released under the MIT License. Derived transcriptions, labels,
figures, documentation, and result files are released under CC BY 4.0 unless
otherwise stated. Original archival scans are not redistributed here and are
not relicensed by this repository. See `DATA_LICENSE.md` for details.
