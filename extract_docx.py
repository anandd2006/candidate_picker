"""Zero-dependency .docx -> .txt extractor (stdlib only).

Run:  python extract_docx.py
Dumps a .txt next to every .docx under the challenge data folder so the
contents can be read without Word / python-docx.
"""
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEARCH_DIRS = [HERE]  # recurse from repo root; finds the [PUB] data folder too


def docx_to_text(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    # Paragraph and line breaks -> newlines; table cells -> tabs.
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:br[^>]*/>", "\n", xml)
    xml = re.sub(r"</w:tc>", "\t", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    # Unescape the handful of XML entities Word emits.
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
                 ("&quot;", '"'), ("&apos;", "'")):
        text = text.replace(a, b)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def main() -> None:
    docx_files = sorted({p for d in SEARCH_DIRS for p in d.rglob("*.docx")})
    if not docx_files:
        print("No .docx files found.")
        return
    for p in docx_files:
        try:
            out = p.with_suffix(".txt")
            out.write_text(docx_to_text(p), encoding="utf-8")
            print(f"OK  {p.name} -> {out}")
        except Exception as e:  # noqa: BLE001 - report and continue
            print(f"ERR {p.name}: {e}")


if __name__ == "__main__":
    main()
