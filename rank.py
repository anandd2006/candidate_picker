#!/usr/bin/env python3
"""Redrob candidate ranking — offline, deterministic, CPU-only entrypoint.

Reproduce command (challenge spec):
    python rank.py --candidates ./candidates.jsonl --out ./submission.csv

Runs with only the Python standard library — no network, no GPU, no pip
installs required — and writes a validator-conformant top-100 submission plus a
full JSON audit alongside it.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Make `engine` importable when run from anywhere.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine.loader import find_default_dataset, load_candidates  # noqa: E402
from engine.role import load_role  # noqa: E402
from engine.scoring import score_candidate  # noqa: E402
from engine.signals import profile_text  # noqa: E402
from engine.submission import TOP_N, rank_and_write  # noqa: E402
from engine.textsim import Tfidf  # noqa: E402

HERE = Path(__file__).resolve().parent


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Rank candidates for the embedded role.")
    ap.add_argument("--candidates", default="candidates.jsonl",
                    help="Path to candidates .jsonl (or .json). Default: candidates.jsonl")
    ap.add_argument("--out", default="submission.csv",
                    help="Output CSV path. Default: submission.csv")
    ap.add_argument("--jd", default=str(HERE / "job_description.txt"),
                    help="Job-description text file that defines the role.")
    ap.add_argument("--top", type=int, default=TOP_N,
                    help=f"Rows to write. Default: {TOP_N} (required for submission).")
    ap.add_argument("--quiet", action="store_true")
    return ap.parse_args(argv)


def _resolve_candidates(path_arg: str) -> Path:
    p = Path(path_arg)
    if p.exists():
        return p
    found = find_default_dataset(HERE)
    if found:
        return found
    raise FileNotFoundError(
        f"Could not find candidates at '{path_arg}' or anywhere near {HERE}. "
        f"Pass --candidates /path/to/candidates.jsonl"
    )


def run(candidates_path, out_path, jd_path, top, quiet=False):
    def log(msg):
        if not quiet:
            print(f"[redrob] {msg}", flush=True)

    t0 = time.time()
    role = load_role(jd_path)
    log(f"Role: {role.title} | core skills: {len(role.core_skills)}")

    cpath = _resolve_candidates(candidates_path)
    candidates = load_candidates(cpath)
    log(f"Loaded {len(candidates)} candidates from {cpath}")

    corpus = [profile_text(c) for c in candidates]
    tfidf = Tfidf(corpus)
    semantic = tfidf.query_scores(role.query_text())
    log("Built TF-IDF index and scored semantic channel")

    scored = [score_candidate(c, role, semantic[i]) for i, c in enumerate(candidates)]
    log(f"Scored {len(scored)} candidates")

    meta = rank_and_write(scored, out_path, top_n=top)
    log(f"Wrote {meta['written_rows']} rows -> {meta['output_csv']}")
    if meta.get("output_xlsx"):
        log(f"XLSX  -> {meta['output_xlsx']}")
    if meta.get("audit_json"):
        log(f"Audit -> {meta['audit_json']}")
    if meta["written_rows"] < top:
        log(f"WARNING: only {meta['written_rows']} candidates available "
            f"(submission requires exactly {top}).")
    log(f"Done in {time.time() - t0:.1f}s")
    return meta


def main(argv=None):
    args = parse_args(argv)
    run(args.candidates, args.out, args.jd, args.top, args.quiet)


if __name__ == "__main__":
    main()
