# -*- coding: utf-8 -*-
"""Real segmentation/annotation examples from several different archival pages."""
import os
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parent.parent.parent
DATA = REPO / "data" / "krasnik_1918_1921_metric_books"
LOCAL_SCAN_DATA = Path(os.environ.get("PILOT_SCAN_DATA", REPO.parent / "Reczna_transkrypcja"))
FIG_OUT = REPO / "figures"


def get_lines(xml_path):
    content = xml_path.read_text(encoding="utf-8")
    lines = re.findall(r"<TextLine.*?</TextLine>", content, re.DOTALL)
    out = []
    for line in lines:
        m_coords = re.search(r'<Coords points="([^"]+)"', line)
        m_text = re.search(r"<Unicode>(.*?)</Unicode>", line, re.DOTALL)
        if not m_coords:
            continue
        pts = [tuple(map(int, point.split(","))) for point in m_coords.group(1).split()]
        text = m_text.group(1) if m_text else ""
        out.append((pts, text))
    return out


def word_gaps(crop_gray, thresh=150, min_gap=8):
    arr = np.array(crop_gray)
    ink = arr < thresh
    col_ink = ink.sum(axis=0)
    is_gap = col_ink < 2
    gaps = []
    in_gap = False
    start = 0
    for i, gap in enumerate(is_gap):
        if gap and not in_gap:
            in_gap = True
            start = i
        elif not gap and in_gap:
            in_gap = False
            if i - start > min_gap:
                gaps.append((start + i) // 2)
    return gaps


def crop_line_with_padding(im, pts, pad_y=42, pad_x=8):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0 = max(0, min(xs) - pad_x)
    x1 = min(im.width, max(xs) + pad_x)
    y0 = max(0, min(ys) - pad_y)
    y1 = min(im.height, max(ys) + pad_y)
    return im.crop((x0, y0, x1, y1))


def select_readable_line(im, lines):
    candidates = []
    for pts, text in lines:
        n_words_text = len(text.split())
        if n_words_text < 6 or len(text.strip()) < 25:
            continue
        crop = crop_line_with_padding(im, pts)
        gaps = word_gaps(crop)
        if len(gaps) < 3:
            continue
        score = -abs(len(gaps) - max(1, n_words_text - 1)) + 0.15 * len(gaps)
        candidates.append((score, pts, text, crop, gaps))

    if candidates:
        _, pts, text, crop, gaps = max(candidates, key=lambda item: item[0])
        return pts, text, crop, gaps

    pts, text = next(((p, t) for p, t in lines if len(t.strip()) > 25), lines[0])
    crop = crop_line_with_padding(im, pts)
    return pts, text, crop, word_gaps(crop)


def image_path_for(page):
    repo_path = DATA / f"{page}.jpg"
    if repo_path.exists():
        return repo_path
    return LOCAL_SCAN_DATA / f"{page}.jpg"


# ---------------------------------------------------------------------------
# Figure A: word-gap detection on real lines from several different pages.
# ---------------------------------------------------------------------------
pages = [1, 20, 45, 70, 95]
fig, axes = plt.subplots(len(pages), 1, figsize=(11, 1.55 * len(pages)))

for ax, page in zip(axes, pages):
    xml_path = DATA / f"{page}.xml"
    img_path = image_path_for(page)
    im = Image.open(img_path).convert("L")
    lines = get_lines(xml_path)
    _, text, crop, gaps = select_readable_line(im, lines)

    ax.imshow(np.array(crop), cmap="gray", vmin=0, vmax=255)
    for gap in gaps:
        ax.axvline(gap, color="#1baf7a", linewidth=1.2, alpha=0.85)
    n_words_text = len(text.split())
    ax.set_title(
        f"page {page}.jpg - projection gaps: {len(gaps)}; transcript tokens: {n_words_text}",
        fontsize=8.5,
        loc="left",
    )
    ax.axis("off")

fig.suptitle(
    "Word-boundary detection by vertical projection on real archival lines",
    fontsize=11,
    y=1.0,
)
fig.tight_layout()
fig.savefig(FIG_OUT / "word_segmentation_examples.png", dpi=160, bbox_inches="tight")
plt.close(fig)
print("Saved word_segmentation_examples.png")

# ---------------------------------------------------------------------------
# Figure B: full page with real PAGE-XML line polygons overlaid.
# ---------------------------------------------------------------------------
page = 1
xml_path = DATA / f"{page}.xml"
img_path = image_path_for(page)
lines = get_lines(xml_path)
im = Image.open(img_path).convert("RGB")

fig, ax = plt.subplots(figsize=(9, 9 * im.height / im.width))
ax.imshow(np.array(im))
for pts, text in lines:
    poly = patches.Polygon(pts, closed=True, fill=False, edgecolor="#1baf7a", linewidth=1.1)
    ax.add_patch(poly)
ax.set_title(
    f"Page {page}.jpg with real Transkribus/PyLaia PAGE-XML line polygons overlaid ({len(lines)} lines)",
    fontsize=10,
)
ax.axis("off")
fig.tight_layout()
fig.savefig(FIG_OUT / "page_with_line_annotations.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("Saved page_with_line_annotations.png")
