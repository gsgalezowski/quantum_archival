# Pilot 3: historical exploratory archival-image workflow (partially reproducible)

Status: historical exploratory run (2026-07-05). The local workflow selected
144 word images (24/class) and classified them. The crops and selection worklist
are not deposited, so neither sample membership nor image-level checking can be
independently verified from this release. The numerical result is retained as a
clearly bounded historical artifact, not as evidence supporting the data paper.

## What this is for

Pilot 1 (`pilot1_image_proxy/`) uses `sklearn`'s handwritten-digit dataset
as a stand-in for archival character images, because the PAGE-XML
transcriptions only have line-level coordinates, not word- or
glyph-level ones. This folder builds toward
replacing that proxy with genuine cropped word images from the Kraśnik
scans, using coordinates that already exist in the PAGE-XML files plus a
classical (non-AI) image-processing heuristic for word boundaries within
a line.

## `crop_words_from_scans.py`

Reads `N.xml` (PAGE-XML `TextLine` `Coords` + transcribed text) and
`N.jpg` pairs from a local scans folder, matches candidate tokens from
`pilot2_archival_text/manual_gold/gold_labels_template.csv` to their
containing line (disambiguating repeated words via the `context` column),
crops that line, and attempts to further segment it into single words via
a vertical ink-projection gap heuristic.

```bash
python crop_words_from_scans.py \
    --scans-dir /path/to/local/scans \
    --gold-csv ../pilot2_archival_text/manual_gold/gold_labels_template.csv \
    --out-dir /path/to/local/output \
    --per-class 200
```

Output (written to `--out-dir`, not into this repository):

- `candidates/<CLASS>/NNNN_token.png` -- fully auto-cropped word images;
- `line_crops/<page>_<line>.png` -- cropped lines, for reference/manual use;
- `worklist.csv` -- per-token status: `READY`, `LINE_FOUND_MANUAL_NEEDED`,
  `PAGE_SEARCH_NEEDED`, or `MISSING_FILES`.

## Why scans and crops are not in this repository

Same reason as `data/`: reuse terms for redistributing scan-derived images
have not been confirmed with the source archive. See
`data/README.md` and `data/provenance_template.md`. The 2026-07-05 run's
archivist-facing worklist and crops live in a local, non-repository
sibling folder instead (`pilot3_archiwalne_wycinki/DO_ARCHIWISTY/`).

## `word_image_qsvm_experiment.py`

Loads every PNG under `do_sprawdzenia/<CLASS>/` and `do_wyciecia/<CLASS>/`
in a local `DO_ARCHIWISTY` folder, resizes to 8x8 grayscale (matching
Pilot 1's resolution), and runs the same PCA -> quantum-feature-map ->
exact-fidelity-kernel pipeline as Pilot 1.

```bash
python word_image_qsvm_experiment.py --images-dir /path/to/local/DO_ARCHIWISTY
```

Results are written to `results/word_image_qsvm_results.json`.

## Known limitation (data preparation)

Automatic word segmentation only succeeds on a minority of lines (cursive
handwriting does not reliably separate into per-word column gaps). Most
of the final 144 images were manually cropped from an already-narrowed line
image rather than fully automatically. The underlying selection and
verification materials are not deposited, and rejected/mismatched crops are
kept in a local `odrzucone/` folder for transparency rather than being
discarded silently. This is expected, not a bug to fix -- the archivist
QC step exists because of it.

## Known limitation (classification result)

Both quantum and classical methods land close to chance level (16.7% for
six balanced classes) on this task. This should not be read as a failure
of either method specifically: it indicates that six-way entity-category
information, which is easy to recover from character-level text features
(Pilot 2), is not obviously recoverable from 8x8-resolution pixel
appearance of the same words. This historical result is not part of the
independently rerunnable text evidence supporting the data paper.
