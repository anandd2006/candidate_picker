"""Load candidate profiles from the challenge dataset.

Supports both `.jsonl` (one JSON object per line — the real dataset) and `.json`
(a top-level array — the provided sample). Returns plain dicts; the schema is
rich and we keep it intact rather than flattening, so scoring can read
`redrob_signals`, per-skill endorsements/duration, and full career history.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List


def load_candidates(path: str | Path) -> List[Dict]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Candidate dataset not found: {p}")

    text = p.read_text(encoding="utf-8")
    suffix = p.suffix.lower()

    records: List[Dict] = []
    if suffix in {".jsonl", ".ndjson"}:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    else:
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("candidates", data.get("data", []))
        records = list(data)

    # Keep only well-formed records that carry an id; be forgiving otherwise.
    out = [r for r in records if isinstance(r, dict) and r.get("candidate_id")]
    if not out:
        raise ValueError(f"No candidates with a candidate_id parsed from {p}")
    return out


def find_default_dataset(start: str | Path) -> Path | None:
    """Best-effort search for candidates.jsonl near the repo when the path is
    not given explicitly (the challenge data lives in a nested folder)."""
    root = Path(start).resolve()
    names = ["candidates.jsonl", "candidates.json"]
    for base in [root, *root.parents[:2]]:
        for name in names:
            direct = base / name
            if direct.exists():
                return direct
        for name in names:
            hits = sorted(base.rglob(name))
            if hits:
                return hits[0]
    return None
