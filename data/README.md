# Data

## Full Corpus

`krasnik_1918_1921_metric_books/` contains the main text corpus used by the
archival-token experiments:

- 100 plain-text page transcriptions;
- 100 PAGE-XML files with line-level layout/transcription data;
- a complete local identifier sequence from 1 to 100.

The files are derived from Polish civil-registry material from Kraśnik,
Lublin Voivodeship. The archival unit is dated 1917-1921; the working corpus
primarily contains 1918 birth-register material, with front or index material
and later cross-references.

The experiments use the `.txt` files by default. PAGE-XML files are included
to document layout/transcription provenance and to support workflows that need
line-level geometry.

Public PAGE-XML files are sanitised to remove the non-schema
`TranskribusMetadata` extension and its temporary access/account fields. Stable
identifiers/status and original timestamps are retained in
`transkribus_export_metadata.csv` and the manifest. Floating-point coordinate
exports are rounded to integers and timestamps converted to equivalent UTC `Z`
values, as required by the PAGE specification; transcription content is unchanged.
All 100 files pass the bundled official XSD. Run
`python tools/sanitize_pagexml_metadata.py` before regenerating the manifest if
PAGE-XML files are replaced from original exports.

The author manually transcribed and checked every released TXT against its scan.
TXT and PAGE-XML are alternative exports from the same transcription workflow
rather than independent ground-truth versions. A deterministic comparison that
ignores empty lines and whitespace-only differences matches 99 of 100 pairs.
For page 99, PAGE-XML contains two additional standalone `aktu` lines that are
absent from TXT; both source exports are retained and the XML is not silently
rewritten. Original scans are not included in this repository release and
remain available from Szukaj w Archiwach.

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
- Project corpus: selected pages, primarily 1918 birth-register material, with front/index material and later cross-references
- Direct URL: <https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/39314927>
- Date accessed: 2026-07-05

The cited archival unit spans 1917-1921. The deposit contains the 100-page set
supplied by the author for a small, transparent, collection-specific feasibility
pilot. Because the release documentation records no probability-sampling
protocol, the set is treated as purposive, not random or statistically
representative.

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
