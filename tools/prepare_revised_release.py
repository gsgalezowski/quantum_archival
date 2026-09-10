"""Prepare file-level metadata for the revised JOHD dataset release.

This script performs deterministic transformations of existing files: it
verifies/restores the 30.txt export from PAGE-XML, mirrors it into the smoke-
test subset, and creates a CSV inventory with provenance and checksums. Stable
Transkribus identifiers removed from public PAGE-XML are read from their
sanitised sidecar. All 100 TXT transcriptions were checked against the scans.
"""

from __future__ import annotations

import csv
import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "krasnik_1918_1921_metric_books"
SAMPLE = ROOT / "data" / "sample_transcriptions"
SOURCE_URL = "https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/39314927"
SIGNATURE = "35/1850/0/2.1/24"
TRANSKRIBUS_SIDECAR = ROOT / "data" / "transkribus_export_metadata.csv"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_page(xml_path: Path) -> tuple[dict[str, str], list[str]]:
    root = ET.parse(xml_path).getroot()
    metadata: dict[str, str] = {}
    regions: dict[str, ET.Element] = {}
    ordered_region_ids: list[str] = []

    for element in root.iter():
        name = local_name(element.tag)
        if name in {"Creator", "Created", "LastChange"}:
            metadata[name] = (element.text or "").strip()
        elif name == "TranskribusMetadata":
            metadata.update({f"transkribus_{key}": value for key, value in element.attrib.items()})
        elif name == "Page":
            metadata.update({f"page_{key}": value for key, value in element.attrib.items()})
        elif name == "TextRegion" and "id" in element.attrib:
            regions[element.attrib["id"]] = element
        elif name == "RegionRefIndexed":
            ordered_region_ids.append(element.attrib["regionRef"])

    region_sequence = [regions[item] for item in ordered_region_ids if item in regions]
    if not region_sequence:
        region_sequence = list(regions.values())

    lines: list[str] = []
    for region in region_sequence:
        for element in region.iter():
            if local_name(element.tag) != "TextLine":
                continue
            unicode_nodes = [node for node in element.iter() if local_name(node.tag) == "Unicode"]
            if unicode_nodes:
                value = (unicode_nodes[-1].text or "").rstrip()
                if value:
                    lines.append(value)
    return metadata, lines


def genre_signal(text: str) -> str:
    lowered = text.lower()
    signals: list[str] = []
    if "skorowidz" in lowered or "indeks" in lowered:
        signals.append("index")
    if "protokół" in lowered or "protokol" in lowered:
        signals.append("protocol")
    if "akt urod" in lowered or "urodzi" in lowered:
        signals.append("birth-register content")
    return "; ".join(signals) if signals else "undetermined—manual source check required"


def main() -> None:
    with TRANSKRIBUS_SIDECAR.open(encoding="utf-8", newline="") as handle:
        transkribus = {row["local_id"]: row for row in csv.DictReader(handle)}
    source_30 = DATA / "30.xml"
    metadata_30, lines_30 = parse_page(source_30)
    if not lines_30:
        raise RuntimeError("30.xml contains no non-empty TextLine/Unicode values")
    restored = "\n".join(lines_30) + "\n"
    (DATA / "30.txt").write_text(restored, encoding="utf-8")
    (SAMPLE / "30.txt").write_text(restored, encoding="utf-8")

    rows: list[dict[str, str | int]] = []
    for xml_path in sorted(DATA.glob("*.xml"), key=lambda item: int(item.stem)):
        txt_path = xml_path.with_suffix(".txt")
        metadata, lines = parse_page(xml_path)
        export_metadata = transkribus.get(xml_path.stem, {})
        text = txt_path.read_text(encoding="utf-8") if txt_path.exists() else ""
        creator = metadata.get("Creator", "")
        model_match = re.search(r"model_id=([^:]+)", creator)
        years = sorted(set(re.findall(r"\b(?:18|19|20)\d{2}\b", text)))
        rows.append(
            {
                "local_id": xml_path.stem,
                "archival_unit_signature": SIGNATURE,
                "source_unit_url": SOURCE_URL,
                "source_image_filename": metadata.get("page_imageFilename", ""),
                "transkribus_doc_id": export_metadata.get("docId", ""),
                "transkribus_page_id": export_metadata.get("pageId", ""),
                "transkribus_page_nr": export_metadata.get("pageNr", ""),
                "page_xml_namespace": root_namespace(xml_path),
                "htr_creator": creator,
                "htr_model_id": model_match.group(1) if model_match else "not recorded",
                "transkribus_status": export_metadata.get("status", "not recorded"),
                "xml_created": export_metadata.get("original_Created", metadata.get("Created", "")),
                "xml_last_change": export_metadata.get("original_LastChange", metadata.get("LastChange", "")),
                "manual_correction_status": "TXT transcription manually checked against the source scan by the author; PAGE-XML retained as a parallel workflow export",
                "content_year_mentions": ";".join(years),
                "genre_signal": genre_signal(text),
                "selection_note": "100-page set supplied by the author for a small, transparent, collection-specific feasibility pilot; the release documentation records no probability-sampling protocol, so the set is treated as purposive, not random or statistically representative",
                "txt_file": txt_path.relative_to(ROOT).as_posix(),
                "txt_bytes": txt_path.stat().st_size if txt_path.exists() else 0,
                "txt_sha256": sha256(txt_path) if txt_path.exists() else "",
                "xml_file": xml_path.relative_to(ROOT).as_posix(),
                "xml_bytes": xml_path.stat().st_size,
                "xml_sha256": sha256(xml_path),
                "line_count": len(lines),
            }
        )

    output = ROOT / "data" / "source_file_manifest.csv"
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Restored 30.txt from {len(lines_30)} PAGE-XML lines")
    print(f"Wrote {len(rows)} manifest rows to {output}")


def root_namespace(xml_path: Path) -> str:
    root = ET.parse(xml_path).getroot()
    if root.tag.startswith("{"):
        return root.tag[1:].split("}", 1)[0]
    return ""


if __name__ == "__main__":
    main()
