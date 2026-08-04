# -*- coding: utf-8 -*-
"""Run the real pilot scripts as subprocesses, capture their real stdout, and
render it as a terminal-style PNG. Self-contained: does not depend on any
pre-captured transcript, so it reproduces genuine, current output each time.
"""
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent.parent
FIG_OUT = REPO / "figures"

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\consola.ttf",
    r"C:\Windows\Fonts\cascadiamono.ttf",
    r"C:\Windows\Fonts\lucon.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def get_font(size):
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def run_and_capture(cmd, cwd):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    return (result.stdout or "") + (result.stderr or "")


def render(lines_text, out_path, title):
    lines = lines_text.splitlines()
    font = get_font(15)
    pad_x, pad_y = 22, 18
    line_h = 21
    titlebar_h = 34

    tmp_img = Image.new("RGB", (10, 10))
    tmp_draw = ImageDraw.Draw(tmp_img)
    max_w = max((tmp_draw.textlength(l, font=font) for l in lines), default=400)
    width = int(max_w) + pad_x * 2
    height = titlebar_h + pad_y * 2 + line_h * len(lines)

    img = Image.new("RGB", (width, height), "#1e1e1e")
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width, titlebar_h], fill="#323233")
    for i, color in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        draw.ellipse([14 + i * 22, titlebar_h / 2 - 6, 14 + i * 22 + 12, titlebar_h / 2 + 6], fill=color)
    draw.text((width / 2 - tmp_draw.textlength(title, font=font) / 2, 8), title, font=font, fill="#cccccc")

    y = titlebar_h + pad_y
    for line in lines:
        color = "#d4d4d4"
        if line.startswith("$"):
            color = "#4ec9b0"
        elif "acc=" in line or "accuracy" in line.lower():
            color = "#9cdcfe"
        elif line.strip().startswith("---"):
            color = "#c586c0"
        elif "saved" in line.lower():
            color = "#6a9955"
        elif "warn" in line.lower():
            color = "#dcdcaa"
        draw.text((pad_x, y), line, font=font, fill=color)
        y += line_h

    img.save(out_path)
    print(f"Saved {out_path} ({width}x{height}, {len(lines)} lines)")


if __name__ == "__main__":
    py = sys.executable

    out1 = run_and_capture([py, "qsvm_experiment.py"], cwd=REPO / "pilot1_image_proxy")
    render(out1, FIG_OUT / "terminal_pilot1.png", "python qsvm_experiment.py")

    p2dir = REPO / "pilot2_archival_text"
    out2a = run_and_capture([py, "build_entity_dataset.py"], cwd=p2dir)
    out2b = run_and_capture([py, "entity_qsvm_experiment.py"], cwd=p2dir)
    combined = "$ python build_entity_dataset.py\n" + out2a + "\n$ python entity_qsvm_experiment.py\n" + out2b
    render(combined, FIG_OUT / "terminal_pilot2.png",
           "pilot2_archival_text - build_entity_dataset.py + entity_qsvm_experiment.py")
