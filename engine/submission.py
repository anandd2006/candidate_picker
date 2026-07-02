"""Write the submission exactly as `validate_submission.py` requires.

Contract (challenge sections 2-3):
  - header row exactly: candidate_id,rank,score,reasoning
  - exactly `TOP_N` data rows
  - rank is 1..TOP_N, each once
  - score is non-increasing by rank
  - ties (equal written score) broken by candidate_id ascending
We sort on the *rounded* score so the written values satisfy the validator.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from .scoring import Scored
from .xlsx import write_xlsx

HEADER = ["candidate_id", "rank", "score", "reasoning"]
TOP_N = 100
SCORE_DP = 4

# Recruiter-facing XLSX columns (richer than the strict CSV contract) and their
# approximate column widths.
XLSX_HEADER = ["Rank", "Candidate ID", "Score", "Title", "Years", "Trust",
               "Core Skills Matched", "Flags", "Reasoning"]
XLSX_WIDTHS = [6, 16, 9, 30, 7, 8, 34, 24, 70]


def rank_and_write(scored: List[Scored], out_csv: str | Path,
                   top_n: int = TOP_N, write_json: bool = True,
                   write_xlsx_out: bool = True) -> dict:
    # Rank on the exact value we will print, so validation is guaranteed.
    ordered = sorted(scored, key=lambda s: (-round(s.score, SCORE_DP), s.candidate_id))
    top = ordered[:top_n]

    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        for i, s in enumerate(top, start=1):
            w.writerow([s.candidate_id, i, f"{round(s.score, SCORE_DP):.{SCORE_DP}f}",
                        s.reasoning])

    meta = {
        "total_scored": len(scored),
        "written_rows": len(top),
        "top_n": top_n,
        "output_csv": str(out_csv),
    }

    if write_xlsx_out:
        xlsx_path = out_csv.with_suffix(".xlsx")
        rows = []
        for i, s in enumerate(top, start=1):
            snap = s.profile_snapshot or {}
            rows.append([
                i,
                s.candidate_id,
                round(s.score, SCORE_DP),
                snap.get("current_title", ""),
                snap.get("years_of_experience", ""),
                s.trust,
                ", ".join(s.matched_core),
                ", ".join(s.flags),
                s.reasoning,
            ])
        write_xlsx(xlsx_path, XLSX_HEADER, rows,
                   sheet_name="Ranked Candidates", col_widths=XLSX_WIDTHS)
        meta["output_xlsx"] = str(xlsx_path)

    if write_json:
        audit_path = out_csv.with_suffix(".audit.json")
        audit = {
            "meta": meta,
            "ranking": [
                {
                    "rank": i,
                    "candidate_id": s.candidate_id,
                    "score": round(s.score, SCORE_DP),
                    "trust": s.trust,
                    "subscores": s.subscores,
                    "matched_core_skills": s.matched_core,
                    "matched_support_skills": s.matched_support,
                    "flags": s.flags,
                    "profile": s.profile_snapshot,
                    "reasoning": s.reasoning,
                }
                for i, s in enumerate(top, start=1)
            ],
        }
        audit_path.write_text(json.dumps(audit, indent=2), encoding="utf-8")
        meta["audit_json"] = str(audit_path)

    return meta
