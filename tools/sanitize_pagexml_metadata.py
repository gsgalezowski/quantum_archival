"""Make public Transkribus exports valid PAGE-XML 2013-07-15.

The Transkribus-only ``TranskribusMetadata`` extension is not permitted by the
official PAGE 2013-07-15 XSD. Its stable identifiers/status are first copied to
``data/transkribus_export_metadata.csv``; access URLs and ``userId`` are not
retained. Floating-point coordinate exports are rounded to the nearest integer,
as required by PAGE ``PointsType``. Transcription text is never changed.

The byte-level replacement avoids reformatting the remaining XML and is
idempotent. Every changed document is parsed after sanitisation.
"""

from __future__ import annotations

import csv
import re
import xml.etree.ElementTree as ET
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "krasnik_1918_1921_metric_books"
TRANSKRIBUS_ELEMENT = re.compile(rb"<TranskribusMetadata\s+([^>]*)/>")
ATTRIBUTE = re.compile(rb'(\w+)="([^"]*)"')
POINTS = re.compile(rb'points="([^"]+)"')
TIMESTAMP = re.compile(rb"<(Created|LastChange)>([^<]+)</\1>")
SIDECAR = ROOT / "data" / "transkribus_export_metadata.csv"


def round_points(match: re.Match[bytes]) -> bytes:
    values: list[str] = []
    for pair in match.group(1).decode("ascii").split():
        x, y = pair.split(",")
        values.append(
            f"{Decimal(x).quantize(Decimal('1'), rounding=ROUND_HALF_UP)},"
            f"{Decimal(y).quantize(Decimal('1'), rounding=ROUND_HALF_UP)}"
        )
    return f'points="{" ".join(values)}"'.encode("ascii")


def utc_timestamp(match: re.Match[bytes]) -> bytes:
    name = match.group(1).decode("ascii")
    value = datetime.fromisoformat(match.group(2).decode("ascii"))
    utc = value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return f"<{name}>{utc}</{name}>".encode("ascii")


def main() -> None:
    changed_files = 0
    removed_elements = 0
    rounded_attributes = 0
    existing: dict[str, dict[str, str]] = {}
    if SIDECAR.exists():
        with SIDECAR.open(encoding="utf-8", newline="") as handle:
            existing = {row["local_id"]: row for row in csv.DictReader(handle)}
    records: dict[str, dict[str, str]] = dict(existing)

    for path in sorted(DATA.glob("*.xml"), key=lambda item: int(item.stem)):
        original = path.read_bytes()
        found = TRANSKRIBUS_ELEMENT.search(original)
        record = dict(records.get(path.stem, {"local_id": path.stem}))
        if found:
            attrs = {
                key.decode("ascii"): value.decode("utf-8")
                for key, value in ATTRIBUTE.findall(found.group(1))
                if key not in {b"imgUrl", b"xmlUrl", b"userId"}
            }
            record.update(attrs)
        for name, value in TIMESTAMP.findall(original):
            record.setdefault(f"original_{name.decode('ascii')}", value.decode("ascii"))
        records[path.stem] = record
        sanitised, removed = TRANSKRIBUS_ELEMENT.subn(b"", original)
        sanitised = TIMESTAMP.sub(utc_timestamp, sanitised)
        sanitised, rounded = POINTS.subn(round_points, sanitised)
        removed_elements += removed
        rounded_attributes += rounded
        if sanitised == original:
            continue
        ET.fromstring(sanitised)
        path.write_bytes(sanitised)
        changed_files += 1

    fieldnames = [
        "local_id", "docId", "pageId", "pageNr", "tsid", "status", "imageId",
        "original_Created", "original_LastChange"
    ]
    with SIDECAR.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records[key] for key in sorted(records, key=int))

    remaining = []
    for path in DATA.glob("*.xml"):
        content = path.read_bytes()
        if (
            b"TranskribusMetadata" in content
            or b"imgUrl=" in content
            or b"xmlUrl=" in content
            or b"userId=" in content
            or b"files.transkribus.eu" in content
        ):
            remaining.append(path.name)
    if remaining:
        raise RuntimeError(f"Transient Transkribus URLs remain in: {remaining}")

    print(
        f"Sanitised {changed_files} PAGE-XML files; removed {removed_elements} "
        f"non-schema TranskribusMetadata elements and normalised "
        f"{rounded_attributes} points attributes."
    )


if __name__ == "__main__":
    main()
