# Manually Verified Polish Civil-Register Transcriptions and Weak Token Labels

This repository contains a deliberately small, collection-specific research package derived from Polish civil-register material associated with Kraśnik. It is intended for inspectable workflow evaluation, teaching, weak-supervision audits, and exploratory method comparison. It is not a statistically representative corpus, a production HTR benchmark, a gold-standard named-entity recognition dataset, or evidence of quantum advantage.

## Archived release

- This release (v1.0.0) version DOI: <https://doi.org/10.5281/zenodo.22695369>
- Release-family concept DOI: <https://doi.org/10.5281/zenodo.21795493>
- Previous published v0.1 record DOI: <https://doi.org/10.5281/zenodo.21795494>
- GitHub: <https://github.com/gsgalezowski/quantum_archival>

Cite the exact version DOI (v1.0.0) when reproducing reported results; use the concept DOI to refer to the evolving release family.

## Scope and contents

The prepared revised release contains:

- 100 paired UTF-8 TXT and PAGE-XML files from archival unit 35/1850/0/2.1/24;
- a 30-file subset for smoke tests;
- weak token-category labels generated from lexical rules and gazetteers;
- a 480-row candidate-stratified manually reviewed audit sample;
- scripts for dataset preparation and illustrative classical and simulated quantum fidelity-kernel experiments;
- result JSON files, figures, provenance documentation, a data dictionary, checksums, and a file manifest.

The author manually transcribed, corrected, and checked all 100 TXT files against the scans in a Transkribus/PyLaia-assisted workflow. TXT and PAGE-XML are parallel exports from the same workflow, not independent references. After empty-line and whitespace normalization, 99 of 100 pairs match; page 99 PAGE-XML has two additional standalone `aktu` header lines, documented in `data/README.md`. Model identifiers and platform status fields vary across pages and are preserved in `data/source_file_manifest.csv`; those fields describe workflow state and do not override the documented TXT check. The separate 480-row audit concerns token-category assignments and does not establish a character or word error rate.

Before public release, the non-standard Transkribus metadata extension and its temporary access/account fields were removed from PAGE-XML, while stable identifiers/status and original timestamps were copied to `data/transkribus_export_metadata.csv` and the manifest. Floating-point export coordinates were rounded to integers and timestamps normalised to equivalent UTC `Z` values, as required by the PAGE specification; transcription text was unchanged. All 100 public XML files pass the bundled official PAGE 2013-07-15 XSD. The repeatable step is `python tools/sanitize_pagexml_metadata.py`, and release validation is performed by `python tools/build_release_zip.py --check-only`.

The archival unit is listed for 1917–1921. Released files primarily contain 1918 birth-register material, as well as front/index or administrative material and later cross-references. Because the release documentation records no probability-sampling protocol, this working sample is treated as purposive rather than homogeneous or representative. `data/source_file_manifest.csv` records machine-extracted year and genre signals as inspection aids, not author-verified descriptive labels.

## What the labels mean

The six labels form a weakly supervised multiclass token-category scheme, not contextual or span-level NER:

- `PERSON`: a token proposed as a personal name;
- `PLACE`: a token proposed as a toponym; no semantic relation such as birth, residence, or registration place is encoded;
- `MONTH`: a month expression;
- `NUMBER`: a numerical or number-word expression;
- `ROLE`: a selected occupational, social, religious, or administrative role term;
- `OTHER`: the residual class outside the five target categories.

See `pilot2_archival_text/DATA_DICTIONARY.md` for inclusions, exclusions, limitations, and file schemas.

## Source and provenance

- Archive: Archiwum Państwowe w Lublinie
- Fonds: Akta stanu cywilnego Parafii Rzymskokatolickiej w Kraśniku
- Unit signature: 35/1850/0/2.1/24
- Unit title: Księga urodzeń
- Archive-listed range: 1917–1921
- Portal: Szukaj w Archiwach
- Unit URL: <https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/39314927>

Original scan images, raster excerpts, and word-image crops are not included in this repository release. The word-image code and numerical results are retained only as an exploratory, partially reproducible workflow component. Two previously generated raster figures reproducing archival imagery were removed from v1.0.0. Two terminal screenshots from the historical 99-page run were also removed because their printed counts and results do not describe the revised 100-page release; current numerical results are supplied in JSON. This release therefore does not claim to contain a reusable word-image dataset.

## Reproduction

Create a fresh Python environment and install dependencies from `requirements.txt`:

```bash
python -m pip install -r requirements.txt
python pilot2_archival_text/build_entity_dataset.py
python pilot2_archival_text/entity_qsvm_experiment.py
python pilot2_archival_text/classical_validation_experiments.py
python pilot2_archival_text/gold_qsvm_validation.py
```

The reported quantum kernels are exact statevector simulations on classical hardware. They are simulated quantum fidelity kernels, not quantum-inspired classical algorithms and not QPU experiments. The manual-audit transfer test is lexically non-independent: 382/480 rows reuse a case-folded token form present in weak-label training. On the 98 unseen-form rows, accuracy is 74.5% for the tuned 64-feature RBF and 58.2% for the selected simulated quantum kernel. Row-weighted accuracy is 94.2% and 90.8%; after retaining one row per exact case-sensitive `(page, token)` pair it is 93.8% and 90.2%. Results are therefore exploratory reuse demonstrations, not estimates of transfer to unseen vocabulary.

Pilot 1 uses `sklearn` digits only as a code sanity check. Pilot 3 is retained as a clearly marked historical exploratory artifact requiring locally retained, non-deposited crops; it is not primary evidence for the data paper and is not fully reproducible from this release.

The long QML manuscript that accompanied v0.1 reported the historical 99-page run. It is preserved in the previous Git tag and Zenodo version but removed from the v1.0.0 working tree and archive because it is not the revised JOHD data paper. The revised release results are the machine-readable files under the pilot directories and the description in this README.

## Versioning

Corrections are issued as new immutable Zenodo versions with a matching Git tag and a changelog entry. Older versions remain available. The concept DOI identifies the release family. Versioning documents changes and does not imply eventual perfect precision or recall.

## Licence and rights

Code is MIT-licensed; author-created transcriptions, labels, and documentation are CC BY 4.0. Source scans are not redistributed in this release. The Szukaj w Archiwach terms distinguish public-domain material, material whose rights belong to the State Treasury, and restricted third-party material; the item description controls. See `DATA_LICENSE.md` and `RELEASE_CHECKLIST.md`.
