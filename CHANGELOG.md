# Changelog

The previous public release is `v0.1-johd-data`, published on 2026-08-04 at https://doi.org/10.5281/zenodo.21795494. The release-family concept DOI is https://doi.org/10.5281/zenodo.21795493.

## 1.0.0 — released 2026-09-10 (version DOI https://doi.org/10.5281/zenodo.22695369)

- Narrowed the release claim from a text-and-word-image dataset to a manually verified transcription corpus and reproducible workflow; word-image crops are not deposited.
- Restored page 96 from the author's original complete source set, yielding 100 paired TXT/PAGE-XML files with local identifiers 1-100.
- Restored the empty `30.txt` and smoke-test copy deterministically from 54 PAGE-XML text lines.
- Added `data/source_file_manifest.csv` with a 100-row inventory, source-unit reference, Transkribus metadata, author-verification status, content signals, and SHA-256 checksums.
- Added an English token-category and manual-audit data dictionary.
- Clarified that labels are isolated weak token categories rather than full NER annotations.
- Clarified that the 480-row manual file is a candidate-stratified audit sample and contains repeated candidates and lexical forms.
- Corrected eight semantically inconsistent audit decisions against the published category definitions; the checked outcome is now 469 weak-label agreements and 11 corrections (97.71%). Regenerated all dependent numerical results and figures.
- Declared the completed audit a frozen artifact, protected it against accidental regeneration, and added validation of every audit row against the source TXT and current weak-label rule.
- Corrected the audit cardinality to 450 exact case-sensitive `(page, token)` pairs (449 after case folding) and documented the two additional `aktu` lines in page 99 PAGE-XML relative to TXT.
- Replaced “quantum-inspired” with “simulated quantum fidelity kernel” in release-level documentation and stated that all reported quantum calculations are exact statevector simulations on classical hardware.
- Added versioning, rights, reuse, and limitation documentation.
- Restored and updated `.zenodo.json` and `.gitignore` from the earlier upload package; Zenodo metadata now use the revised title, dataset type, 100-page scope, and narrowed claims.
- Removed the historical v0.1 QML article from the v1.0.0 working tree and archive because it reports the earlier 99-page run; it remains recoverable from the previous release and Git history.
- Removed two generated figures containing a full archival scan or raster excerpts so that v1.0.0 consistently excludes source imagery; generation code remains available for authorised local reuse.
- Removed two terminal screenshots produced by the historical 99-page run because their displayed counts and metrics were stale; the revised machine-readable JSON results were regenerated on all 100 pages.
- Regenerated every retained pilot chart in both PNG and PDF from the revised result JSON files.
- Removed the non-schema Transkribus metadata extension and temporary access/account fields from public PAGE-XML, preserved stable export provenance and original timestamps in a sidecar/manifest, normalised decimal coordinates and UTC timestamps to the PAGE specification, and validated all 100 files with the bundled official PAGE 2013-07-15 XSD.
- Added an explicit case-folded lexical-overlap diagnostic: 382 of 480 audit rows reuse a token form present in weak-label training; on the 98 unseen-form rows, accuracy is 74.5% for the tuned 64-feature RBF and 58.2% for the selected simulated quantum kernel.
- Added an exact-pair deduplication sensitivity result (450 rows: 93.8% tuned full-64 RBF, 90.2% selected simulated quantum kernel).
- Harmonised the manual-gold training subset used by the standalone classical sanity-check script with the subset used by `gold_qsvm_validation.py`, removing a confusing 91.9% versus 93.1% discrepancy caused solely by two different seeded sampling procedures.
- Recorded the author's responsibility for transcription and annotation and the
  completed 480-row audit. Reclassified the image pilot as a historical,
  partially reproducible artifact because its crops and selection worklist are
  not part of this public release.

Version 1.0.0 was released on 2026-09-10 with Zenodo version DOI <https://doi.org/10.5281/zenodo.22695369> and the matching Git tag `v1.0.0`.
