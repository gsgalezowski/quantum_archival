"""
Pilot 3 helper: crop real word images from the Krasnik scans, using the
line-level polygon coordinates already present in the Transkribus PAGE-XML
files. No new OCR/AI model is used here -- line boundaries come from the
existing XML, and word boundaries within a line are found with a classical
image-processing technique (vertical ink-projection gap detection).

This script does NOT redistribute scans. It reads scans from a local,
non-repository directory and writes cropped word images to a local,
non-repository output directory. See data/README.md for why raw scans are
not committed to this repository.

Usage:
    python crop_words_from_scans.py --scans-dir "path/to/scans" \
        --gold-csv "path/to/gold_labels_template.csv" \
        --out-dir "path/to/output" --per-class 50

Output:
    <out-dir>/candidates/<CLASS>/<NNNN>_<token>.png   (candidate word crops)
    <out-dir>/worklist.csv                            (archivist QC worklist)
    <out-dir>/line_crops/<page>_<line_idx>.png         (for reference/debug)
"""
import argparse
import csv
import difflib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

NS = {"p": "http://schema.primaresearch.org/PAGE/gts/pagecontent/2013-07-15"}


def parse_page_lines(xml_path):
    """Return list of (line_idx, bbox, text) for one page's PAGE-XML file."""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    lines = []
    for i, tl in enumerate(root.findall(".//p:TextLine", NS)):
        coords_el = tl.find("p:Coords", NS)
        unicode_el = tl.find(".//p:Unicode", NS)
        if coords_el is None or unicode_el is None or unicode_el.text is None:
            continue
        points = coords_el.get("points", "")
        xs, ys = [], []
        for pair in points.split():
            x, y = pair.split(",")
            xs.append(int(round(float(x))))
            ys.append(int(round(float(y))))
        if not xs:
            continue
        bbox = (min(xs), min(ys), max(xs), max(ys))
        text = unicode_el.text.strip()
        if text:
            lines.append((i, bbox, text))
    return lines


def segment_words_in_line(line_img, min_gap_px=10, ink_threshold=150):
    """
    Split a cropped line image into word-candidate column ranges using a
    vertical ink-projection profile. Returns a list of (x_start, x_end)
    in the line image's local coordinates, left to right.

    This is a classical, non-AI heuristic. It works reasonably well when
    words have a visible whitespace gap, and can fail on tightly written
    or damaged text -- callers should treat mismatches (wrong segment
    count vs. word count) as "skip," not as an error to fix.
    """
    gray = np.array(line_img.convert("L"))
    ink_mask = gray < ink_threshold
    col_ink = ink_mask.sum(axis=0)
    is_ink_col = col_ink > 0

    segments = []
    start = None
    gap_run = 0
    for x, has_ink in enumerate(is_ink_col):
        if has_ink:
            if start is None:
                start = x
            gap_run = 0
        else:
            if start is not None:
                gap_run += 1
                if gap_run >= min_gap_px:
                    segments.append((start, x - gap_run + 1))
                    start = None
                    gap_run = 0
    if start is not None:
        segments.append((start, len(is_ink_col)))
    return segments


def load_candidate_tokens(gold_csv_path, per_class):
    """Pick up to `per_class` distinct (page, token, context) rows per
    weak_label class."""
    by_class = {}
    with open(gold_csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cls = row["weak_label"].strip()
            token = row["token"].strip()
            page = row["page"].strip()
            context = row.get("context", "").strip()
            if not cls or not token or not page:
                continue
            by_class.setdefault(cls, [])
            if len(by_class[cls]) < per_class:
                by_class[cls].append((page, token, context))
    return by_class


def find_token_line(lines, token, context, min_margin=0.08):
    """Find the line on this page whose text contains `token` as a whole
    word. If several lines contain the token (common words like place
    names repeat), disambiguate using the `context` snippet already
    recorded in the gold-label CSV: pick the line whose text is most
    similar to `context`. Returns None if there is no match, or if the
    top two candidates are too close to call (ambiguous -> skip, don't
    guess)."""
    pattern = re.compile(r"(?<!\w)" + re.escape(token) + r"(?!\w)")
    matches = [ln for ln in lines if pattern.search(ln[2])]
    if not matches:
        return None
    if len(matches) == 1:
        return matches[0]
    scored = [
        (difflib.SequenceMatcher(None, context, ln[2]).ratio(), ln)
        for ln in matches
    ]
    scored.sort(key=lambda t: t[0], reverse=True)
    if len(scored) > 1 and (scored[0][0] - scored[1][0]) < min_margin:
        return None
    return scored[0][1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans-dir", required=True, help="Folder with N.jpg + N.xml pairs")
    ap.add_argument("--gold-csv", required=True, help="gold_labels_template.csv path")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--per-class", type=int, default=50)
    args = ap.parse_args()

    scans_dir = Path(args.scans_dir)
    out_dir = Path(args.out_dir)
    (out_dir / "line_crops").mkdir(parents=True, exist_ok=True)
    (out_dir / "candidates").mkdir(parents=True, exist_ok=True)

    candidates = load_candidate_tokens(args.gold_csv, args.per_class)

    worklist_rows = []
    page_lines_cache = {}
    counters = {}

    for cls, items in candidates.items():
        cls_dir = out_dir / "candidates" / cls
        cls_dir.mkdir(parents=True, exist_ok=True)
        counters[cls] = 0
        for page, token, context in items:
            page_stem = page.replace(".txt", "")
            xml_path = scans_dir / f"{page_stem}.xml"
            jpg_path = scans_dir / f"{page_stem}.jpg"
            if not xml_path.exists() or not jpg_path.exists():
                worklist_rows.append([cls, token, page, "MISSING_FILES", "missing scan or xml"])
                continue

            if page_stem not in page_lines_cache:
                page_lines_cache[page_stem] = parse_page_lines(xml_path)
            lines = page_lines_cache[page_stem]

            match = find_token_line(lines, token, context)
            if match is None:
                worklist_rows.append(
                    [cls, token, page, "PAGE_SEARCH_NEEDED",
                     "token not found in exactly one line even with context match -- look at the full page"]
                )
                continue
            line_idx, bbox, line_text = match

            img = Image.open(jpg_path)
            x0, y0, x1, y1 = bbox
            # Transkribus TextLine polygons are drawn tightly around the
            # core stroke area and often do not include the full height of
            # ascenders, diacritics, or descenders. A small fixed pad is not
            # enough (verified: a 4px pad clipped the tops of tall letters).
            # Pad vertically by a fraction of the line's own height instead
            # of a fixed pixel count, and keep horizontal padding modest.
            box_h = y1 - y0
            pad_x = 6
            pad_y = max(15, int(0.6 * box_h))
            line_img = img.crop((
                max(0, x0 - pad_x), max(0, y0 - pad_y),
                x1 + pad_x, y1 + pad_y,
            ))

            line_crop_name = f"{page_stem}_{line_idx:03d}.png"
            line_crop_path = out_dir / "line_crops" / line_crop_name
            if not line_crop_path.exists():
                line_img.save(line_crop_path)

            segments = segment_words_in_line(line_img)
            words_in_line = line_text.split()

            if len(segments) != len(words_in_line):
                worklist_rows.append(
                    [cls, token, page, "LINE_FOUND_MANUAL_NEEDED",
                     f"line_crop={line_crop_name}; line_text={line_text}"]
                )
                continue

            try:
                word_pos = words_in_line.index(token)
            except ValueError:
                worklist_rows.append(
                    [cls, token, page, "LINE_FOUND_MANUAL_NEEDED",
                     f"line_crop={line_crop_name}; line_text={line_text}"]
                )
                continue

            sx0, sx1 = segments[word_pos]
            word_img = line_img.crop((sx0, 0, sx1, line_img.height))

            counters[cls] += 1
            fname = f"{counters[cls]:04d}_{token}.png"
            fpath = cls_dir / fname
            word_img.save(fpath)

            worklist_rows.append([
                cls, token, page, "READY",
                f"line_crop={line_crop_name}; word_crop=candidates/{cls}/{fname}; line_text={line_text}",
            ])

    with open(out_dir / "worklist.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["class", "token", "page", "status", "details"])
        writer.writerows(worklist_rows)

    from collections import Counter
    tally = Counter(r[3] for r in worklist_rows)
    print(f"Total candidates considered: {len(worklist_rows)}")
    for status, n in tally.most_common():
        print(f"  {status}: {n}")
    print(f"Worklist: {out_dir / 'worklist.csv'}")


if __name__ == "__main__":
    main()
