# -*- coding: utf-8 -*-
"""
Builds a weakly-labeled (distant-supervision) token dataset from real
transcriptions of metric-book / parish civil-registry material from Kraśnik.
The archive-listed unit spans 1917-1921; the working corpus primarily contains
1918 birth-register material plus front/index material and later cross-references.
The deposited inputs are line-level transcription (.txt) and PAGE-XML exports
from a Transkribus/PyLaia-assisted workflow; source scans are not deposited.

Method: distant supervision via gazetteers (place names, social roles, months,
number-words) plus a capitalization heuristic for person names (capitalized,
not in any other gazetteer, not in a template-boilerplate stopword list).
This is standard practice for low-resource / historical NLP - we do not claim
this is manually annotated ground truth.

By default this reads the full 100-page corpus bundled in
../data/krasnik_1918_1921_metric_books. A smaller 30-page smoke-test sample is also available in
../data/sample_transcriptions if you just want a fast sanity check. Override
with the ARCHIVE_DATA_DIR env var to point at your own corpus.
"""
import glob
import os
import re
import json
import random
from pathlib import Path
from collections import Counter

REPO_ROOT = Path(__file__).parent.parent
DATA_DIR = os.environ.get("ARCHIVE_DATA_DIR", str(REPO_ROOT / "data" / "krasnik_1918_1921_metric_books"))
OUT_DIR = str(Path(__file__).parent / "results")
Path(OUT_DIR).mkdir(exist_ok=True)

MONTHS = {"stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca",
          "sierpnia", "wrzesnia", "września", "pazdziernika", "października",
          "listopada", "grudnia"}

NUMBER_WORDS = {
    "jeden", "jedna", "jedno", "dwa", "dwie", "trzy", "cztery", "piec", "pięć",
    "szesc", "sześć", "siedem", "osiem", "dziewiec", "dziewięć", "dziesiec", "dziesięć",
    "jedenascie", "jedenaście", "dwanascie", "dwanaście", "trzynascie", "trzynaście",
    "czternascie", "czternaście", "pietnascie", "piętnaście", "pietnastego", "piętnastego",
    "szesnascie", "szesnaście", "siedemnascie", "siedemnaście", "osiemnascie", "osiemnaście",
    "dziewietnascie", "dziewiętnaście", "dwadziescia", "dwadzieścia", "trzydziesci", "trzydzieści",
    "czterdziesci", "czterdzieści", "piecdziesiat", "pięćdziesiąt", "szescćdziesiat",
    "tysiac", "tysiąc", "dziewiecset", "dziewięćset", "osiemset", "siedemset",
    "pierwszego", "drugiego", "trzeciego", "czwartego", "piatego", "piątego",
    "szostego", "szóstego", "siodmego", "siódmego", "osmego", "ósmego",
    "dziewiatego", "dziewiątego", "dziesiatego", "dziesiątego",
    "jedenastego", "dwunastego", "trzynastego", "czternastego", "szesnastego",
    "siedemnastego", "osiemnastego", "dziewietnastego", "dziewiętnastego",
    "dwudziestego", "dwudziesty", "trzydziestego", "pierwszy", "drugi", "trzeci",
    "dwadziescia", "trzydziesci", "szesc", "dziewiec", "cztery", "piec", "osiem",
}

PLACE_STEMS = ["kraśni", "krasni", "slodk", "słodk", "rzeczyc", "zarzecz",
               "wyzni", "wyżni", "budzy", "stróż", "stroz", "brzozowk", "brzozówk",
               "pasiek", "lubli", "lubelsk", "warsza"]

ROLE_WORDS = {"rolnik", "rolnika", "rolnicy", "rolnikow", "rolników", "gajowy", "gajowego",
              "proboszcz", "proboszcza", "dziekan", "dziekana", "swiadkow", "świadków",
              "swiadkom", "świadkom", "swiadek", "świadek", "chrzestnymi", "chrzestny",
              "chrzestna", "chrzestną", "komornik", "szewc", "kowal", "wyrobnik",
              "organista", "koscielny", "kościelny", "wojt", "wójt", "pisarz"}

TEMPLATE_STOPWORDS = {"dzialo", "działo", "akt", "dzieciciu", "dziecięciu", "chrzcie",
                       "swietym", "świętym", "stawil", "stawił", "stawila", "stawiła",
                       "przeczytany", "podpisany", "okazal", "okazał", "oswiadczajac",
                       "oświadczając", "urodzilo", "urodziło", "malzonki", "małżonki",
                       "dziecie", "dziecko", "dziecię", "plci", "płci", "meskiej",
                       "męskiej", "zenskiej", "żeńskiej", "przytomnosci", "przytomności",
                       "nadane", "zostalo", "zostało", "liczacy", "liczący", "liczacej",
                       "liczącej", "niniejszym", "obydwuch", "obydwoch", "rodzicami"}


def strip_diacritics_lower(s):
    s = s.lower()
    table = str.maketrans("ąćęłńóśźż", "acelnoszz")
    return s.translate(table)


def load_pages():
    files = [f for f in glob.glob(os.path.join(DATA_DIR, "*.txt"))
             if os.path.basename(f).split(".")[0].isdigit()]
    files = sorted(files, key=lambda p: int(os.path.basename(p).split(".")[0]))
    pages = []
    for f in files:
        text = open(f, encoding="utf-8").read()
        pages.append((os.path.basename(f), text))
    return pages


def reflow(text):
    """Joins words hyphenated at line breaks (trailing '-') with the next line."""
    lines = text.split("\n")
    out = []
    buf = ""
    for line in lines:
        line = line.rstrip()
        if buf:
            line = buf + line.lstrip()
            buf = ""
        if line.endswith("-") and not line.endswith("--"):
            buf = line[:-1]
        else:
            out.append(line)
    if buf:
        out.append(buf)
    return "\n".join(out)


def tokenize(text):
    return re.findall(r"[A-Za-zĄĆĘŁŃÓŚŹŻ"
                       r"ąćęłńóśźż]+", text)


def label_token(tok):
    low = strip_diacritics_lower(tok)
    if low in {strip_diacritics_lower(m) for m in MONTHS}:
        return "MONTH"
    if low in {strip_diacritics_lower(n) for n in NUMBER_WORDS}:
        return "NUMBER"
    if any(low.startswith(stem) for stem in [strip_diacritics_lower(s) for s in PLACE_STEMS]):
        return "PLACE"
    if low in {strip_diacritics_lower(r) for r in ROLE_WORDS}:
        return "ROLE"
    if low in {strip_diacritics_lower(s) for s in TEMPLATE_STOPWORDS}:
        return "OTHER"
    if tok[0].isupper() and len(tok) >= 3:
        return "PERSON"
    if len(tok) <= 2:
        return "OTHER"
    return "OTHER"


def main():
    pages = load_pages()
    print(f"Loaded {len(pages)} pages")

    all_tokens = []  # (token, label, page)
    for fname, text in pages:
        text = reflow(text)
        toks = tokenize(text)
        for t in toks:
            lbl = label_token(t)
            all_tokens.append((t, lbl, fname))

    counts = Counter(l for _, l, _ in all_tokens)
    print("Label distribution (raw):", dict(counts))

    # balance: OTHER dominates - subsample it down to a reasonable count
    random.seed(42)
    by_label = {}
    for t, l, f in all_tokens:
        by_label.setdefault(l, []).append((t, l, f))

    target_other = min(counts.get("PERSON", 0), counts.get("PLACE", 0)) * 2
    balanced = []
    for l, items in by_label.items():
        if l == "OTHER":
            random.shuffle(items)
            balanced.extend(items[:target_other])
        else:
            balanced.extend(items)

    random.shuffle(balanced)
    final_counts = Counter(l for _, l, _ in balanced)
    print("Label distribution (after balancing):", dict(final_counts))
    print("Total tokens in dataset:", len(balanced))

    out_path = os.path.join(OUT_DIR, "entity_tokens.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(
            {"tokens": [{"text": t, "label": l, "page": f} for t, l, f in balanced],
             "raw_counts": dict(counts), "balanced_counts": dict(final_counts)},
            fh, indent=2, ensure_ascii=False,
        )
    print("Saved:", out_path)

    # a few examples per class (for inspection / for the paper)
    examples = {}
    for l in final_counts:
        ex = [t for t, ll, f in balanced if ll == l][:15]
        examples[l] = ex
    ex_path = os.path.join(OUT_DIR, "entity_examples.json")
    with open(ex_path, "w", encoding="utf-8") as fh:
        json.dump(examples, fh, indent=2, ensure_ascii=False)
    print("Examples saved:", ex_path)


if __name__ == "__main__":
    main()
