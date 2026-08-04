# Data

## Full Corpus

`krasnik_1918_1921_metric_books/` contains the main text corpus used by the
archival-token experiments:

- 99 plain-text page transcriptions;
- 99 PAGE-XML files where line-level layout/transcription data are available;
- page numbers 1-100, with page 96 absent from this release.

The files are derived from Polish civil-registry material from Kraśnik,
Lublin Voivodeship, covering the project corpus years 1918-1921.

The experiments use the `.txt` files by default. PAGE-XML files are included
to document layout/transcription provenance and to support workflows that need
line-level geometry.

Original scan images are not included. They can be obtained from the public
source unit in Szukaj w Archiwach.

## Sample Transcriptions

`sample_transcriptions/` contains a 30-page text-only subset. It is intended
for quick smoke tests and examples. Results from the sample subset will not
exactly match the full-corpus results because the sample is smaller.

## Source Provenance

- Archive: Archiwum Państwowe w Lublinie
- Fonds: Akta stanu cywilnego Parafii Rzymskokatolickiej w Kraśniku
- Unit signature: 35/1850/0/2.1/24
- Unit title: Księga urodzeń
- Unit date range: 1917-1921
- Project corpus: selected transcribed pages from 1918-1921
- Direct URL: <https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/39314927>
- Date accessed: 2026-07-05

The cited archival unit spans 1917-1921. The project corpus is a selected
fragment of that unit and uses pages whose contents fall in 1918-1921.

## Rights and Reuse

The source scans are public archival materials available through Szukaj w
Archiwach. This repository does not redistribute the scans and does not
relicense them.

The derived transcriptions, labels, figures, result files, and documentation
prepared for this repository are released under CC BY 4.0 unless otherwise
stated. Code is released under the MIT License.

## Reproducing the Main Text Experiments

From the repository root:

```bash
python pilot2_archival_text/build_entity_dataset.py
python pilot2_archival_text/entity_qsvm_experiment.py
python pilot2_archival_text/classical_validation_experiments.py
python pilot2_archival_text/gold_qsvm_validation.py
```

To use a different corpus, set `ARCHIVE_DATA_DIR` before running the scripts.

PowerShell:

```powershell
$env:ARCHIVE_DATA_DIR = "C:\path\to\your\corpus"
python pilot2_archival_text/build_entity_dataset.py
```
