"""Minimal, dependency-free XLSX writer (pure standard library).

An .xlsx file is just a ZIP of XML parts (OOXML SpreadsheetML). We emit the
smallest valid workbook that Excel / LibreOffice / Google Sheets open cleanly:
a single worksheet with a bold header row, inline strings (no shared-strings
table to keep it simple), numeric cells for numbers, and optional column widths.

No openpyxl, no pandas — keeps the ranker's "standard-library only" guarantee.
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import List, Optional, Sequence

_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>"""

_ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

_WORKBOOK_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

# fontId 0 = normal, 1 = bold; cellXfs 0 = normal, 1 = bold header.
_STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="2">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><name val="Calibri"/></font>
  </fonts>
  <fills count="1"><fill><patternFill patternType="none"/></fill></fills>
  <borders count="1"><border/></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="2">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>
  </cellXfs>
</styleSheet>"""


def _workbook(sheet_name: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{_esc(sheet_name)}" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    )


def _esc(s: str) -> str:
    out = (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
           .replace('"', "&quot;"))
    # Strip XML-illegal control chars (keep tab/newline/carriage-return).
    return "".join(ch for ch in out if ch in "\t\n\r" or ord(ch) >= 0x20)


def _col_letter(idx: int) -> str:
    """0-based column index -> A, B, ... Z, AA, AB ..."""
    s = ""
    idx += 1
    while idx:
        idx, rem = divmod(idx - 1, 26)
        s = chr(65 + rem) + s
    return s


def _cell(col: int, row: int, value, style: int = 0) -> str:
    ref = f"{_col_letter(col)}{row}"
    s_attr = f' s="{style}"' if style else ""
    if isinstance(value, bool):  # bool is a subclass of int — treat as text
        value = "TRUE" if value else "FALSE"
    elif isinstance(value, (int, float)):
        return f'<c r="{ref}"{s_attr}><v>{value}</v></c>'
    return f'<c r="{ref}"{s_attr} t="inlineStr"><is><t xml:space="preserve">{_esc(value)}</t></is></c>'


def _sheet(headers: Sequence[str], rows: Sequence[Sequence],
           col_widths: Optional[Sequence[float]]) -> str:
    parts = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
    ]
    if col_widths:
        cols = "".join(
            f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>'
            for i, w in enumerate(col_widths)
        )
        parts.append(f"<cols>{cols}</cols>")
    parts.append("<sheetData>")

    header_cells = "".join(_cell(c, 1, h, style=1) for c, h in enumerate(headers))
    parts.append(f'<row r="1">{header_cells}</row>')
    for r, row in enumerate(rows, start=2):
        cells = "".join(_cell(c, r, v) for c, v in enumerate(row))
        parts.append(f'<row r="{r}">{cells}</row>')

    parts.append("</sheetData></worksheet>")
    return "".join(parts)


def write_xlsx(path: str | Path, headers: Sequence[str], rows: Sequence[Sequence],
               sheet_name: str = "Sheet1",
               col_widths: Optional[Sequence[float]] = None) -> Path:
    """Write a single-sheet .xlsx. Numbers stay numeric; everything else is text."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CONTENT_TYPES)
        z.writestr("_rels/.rels", _ROOT_RELS)
        z.writestr("xl/workbook.xml", _workbook(sheet_name))
        z.writestr("xl/_rels/workbook.xml.rels", _WORKBOOK_RELS)
        z.writestr("xl/styles.xml", _STYLES)
        z.writestr("xl/worksheets/sheet1.xml", _sheet(headers, rows, col_widths))
    return path
