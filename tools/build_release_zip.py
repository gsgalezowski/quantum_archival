"""Build the v1.0.0 dataset archive while excluding historical v0.1 material."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import zipfile
from pathlib import Path

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "krasnik_1918_1921_metric_books"
OUTPUT = ROOT.parent / "quantum_archival_dataset_v1.0.0.zip"
EXCLUDED_PARTS = {".git", ".idea", ".pytest_cache", "__pycache__", "article"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_RELATIVE = {
    "figures/page_with_line_annotations.png",
    "figures/word_segmentation_examples.png",
}
XSD = ROOT / "schema" / "pagecontent_2013-07-15.xsd"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate(final: bool = False) -> None:
    txt_ids = {path.stem for path in DATA.glob("*.txt")}
    xml_ids = {path.stem for path in DATA.glob("*.xml")}
    expected = {str(number) for number in range(1, 101)}
    if txt_ids != expected or xml_ids != expected:
        raise RuntimeError("Expected complete TXT and XML identifier sets 1-100")
    if any(not path.stat().st_size for path in DATA.glob("*.txt")):
        raise RuntimeError("At least one TXT file is empty")
    transient_markers = (b"imgUrl=", b"xmlUrl=", b"userId=", b"files.transkribus.eu")
    contaminated = [
        path.name
        for path in DATA.glob("*.xml")
        if any(marker in path.read_bytes() for marker in transient_markers)
    ]
    if contaminated:
        raise RuntimeError(
            "Unnecessary Transkribus access/account metadata remain in PAGE-XML: "
            + ", ".join(sorted(contaminated))
        )
    schema = etree.XMLSchema(etree.parse(str(XSD)))
    invalid_xml: list[str] = []
    for path in sorted(DATA.glob("*.xml"), key=lambda item: int(item.stem)):
        try:
            document = etree.parse(str(path))
            schema.assertValid(document)
        except (etree.XMLSyntaxError, etree.DocumentInvalid) as exc:
            invalid_xml.append(f"{path.name}: {exc}")
    if invalid_xml:
        raise RuntimeError("PAGE-XSD validation failed:\n" + "\n".join(invalid_xml))

    with (ROOT / "data" / "source_file_manifest.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        rows = list(csv.DictReader(handle))
        if len(rows) != 100:
            raise RuntimeError("The source manifest must contain 100 data rows")
    for row in rows:
        for prefix in ("txt", "xml"):
            path = ROOT / row[f"{prefix}_file"]
            if not path.is_file():
                raise RuntimeError(f"Manifest path does not exist: {path}")
            if path.stat().st_size != int(row[f"{prefix}_bytes"]):
                raise RuntimeError(f"Manifest byte count mismatch: {path}")
            if sha256(path).lower() != row[f"{prefix}_sha256"].lower():
                raise RuntimeError(f"Manifest SHA-256 mismatch: {path}")

    for path in ROOT.rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    if final:
        cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        found = []
        if "[INSERT " in cff or "[INSERT " in readme:
            found.append("[INSERT ")
        if "10.5281/zenodo.21795493" in cff or "10.5281/zenodo.21795494" in cff:
            found.append("concept/previous DOI in CITATION.cff")
        if "date-released:" not in cff:
            found.append("missing date-released in CITATION.cff")
        if found:
            raise RuntimeError(
                "Final-release metadata still contain placeholders or the previous "
                "version DOI: " + ", ".join(found)
            )


def included_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if not path.is_file():
            continue
        if any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        if path.suffix.lower() in EXCLUDED_SUFFIXES:
            continue
        if relative.as_posix() in EXCLUDED_RELATIVE:
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(ROOT).as_posix())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check-only", action="store_true", help="validate and list file count"
    )
    parser.add_argument(
        "--final", action="store_true", help="also reject draft DOI metadata"
    )
    args = parser.parse_args()
    validate(final=args.final)
    files = included_files()
    if args.check_only:
        print(f"Release validation passed; {len(files)} files would be included")
        return
    with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            arcname = (Path(ROOT.name) / path.relative_to(ROOT)).as_posix()
            info = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
    print(f"Wrote {OUTPUT} with {len(files)} files; article/ was excluded")


if __name__ == "__main__":
    main()
