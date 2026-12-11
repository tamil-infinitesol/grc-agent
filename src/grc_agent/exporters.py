"""Write agent outputs to Markdown and CSV under the output/ folder."""

from __future__ import annotations

import csv
import re
from collections.abc import Iterable, Sequence
from datetime import date
from pathlib import Path


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60] or "output"


def stamped(folder: Path, name: str, ext: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{slugify(name)}_{date.today().isoformat()}.{ext}"


def write_csv(rows: Iterable[dict], path: Path, columns: Sequence[str] | None = None) -> Path:
    rows = list(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = list(columns or (rows[0].keys() if rows else []))
    with path.open("w", encoding="utf-8-sig", newline="") as fh:  # BOM so Excel opens UTF-8 correctly
        writer = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: _cell(row.get(c, "")) for c in cols})
    return path


def _cell(value) -> str:
    if isinstance(value, bool):
        return "Yes" if value else "No"
    text = str(value)
    # Neutralise spreadsheet formula injection from model output (CSV injection).
    if text[:1] in ("=", "+", "-", "@") and not re.match(r"^-?\d", text):
        text = "'" + text
    return text


def write_md(text: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")
    return path


def md_table(rows: Sequence[dict], columns: Sequence[str]) -> str:
    def esc(v) -> str:
        return str(v).replace("|", "\\|").replace("\n", " ")

    head = "| " + " | ".join(columns) + " |\n|" + "---|" * len(columns) + "\n"
    body = "".join("| " + " | ".join(esc(r.get(c, "")) for c in columns) + " |\n" for r in rows)
    return head + body
