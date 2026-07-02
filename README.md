# Redrob — Intelligent Candidate Discovery & Ranking

> Rank candidates the way a great recruiter would — by **understanding the role
> and reading the whole profile**, not by matching keywords.

Given the fixed job description (`job_description.txt`) and the candidate pool
(`candidates.jsonl`), this system produces a **ranked, explained top-100
shortlist** that passes the official validator — plus a full JSON audit trail.
It runs **fully offline on CPU with only the Python standard library**: no
network, no GPU, no API keys, no pip install required.

---

## Quickstart

Place the organizer-provided `candidates.jsonl` in the project root, then:

```bash
# the challenge reproduce command:
python rank.py --candidates ./candidates.jsonl --out ./submission.csv

# validate against the official checker (shipped with the challenge materials):
python validate_submission.py submission.csv
# -> Submission is valid.
```

Outputs:

- `submission.csv` — exactly 100 rows, header `candidate_id,rank,score,reasoning`,
  scores non-increasing, ties broken by `candidate_id` — validator-conformant.
- `submission.xlsx` — the same ranked shortlist as a formatted Excel sheet
  (Rank, Candidate ID, Score, Title, Years, Trust, Core Skills Matched, Flags,
  Reasoning) for easy human review. Written with a pure-standard-library writer —
  no `openpyxl`/`pandas`.
- `submission.audit.json` — sub-scores, matched skills, trust, and flags for
  every ranked candidate, so a recruiter can inspect *why*.

Have the organizer's sample instead? Point `--candidates` at it:

```bash
python rank.py --candidates ./sample_candidates.json --out submission.csv --top 100
```

(`rank.py` auto-discovers a nearby `candidates.jsonl` if `--candidates` is
omitted or the path doesn't exist.)

> **Note:** the dataset and the official `validate_submission.py` ship with the
> challenge materials and are intentionally **not** committed to this repo — drop
> them into the project root before running.

---

## Why this beats keyword filters

| Keyword filter | Redrob ranker |
|---|---|
| Exact string match | Semantic (TF-IDF over the whole profile) + fuzzy skill matching |
| JD = bag of words | JD → structured role model (core vs support skills, title relevance, seniority) |
| Skills = presence of a word | **Trust-weighted** skills (endorsements × duration × platform assessment) |
| Trusts every row | **Honeypot defense** demotes keyword-stuffers whose skills contradict their career |
| Black box | **Evidence-grounded rationale** + JSON audit per candidate |
| Needs GPUs/APIs | **Std-lib only**, offline, deterministic, seconds on a laptop |

---

## How it works

```
job_description.txt ─► role model
candidates.jsonl ────► load (schema-preserving)
                          │  per candidate, six [0,1] signals:
                          │   semantic · title/career · skills(trust)
                          │   experience · seniority · behavioral
                          │
        final = weighted_sum(signals) × honeypot_trust
                          │
        sort (score desc, id asc) → top 100 → submission.csv + audit.json
```

The **decisive** signal is title/career fit, and skills only count when
trust-backed — this defeats the "Accountant with 8 AI skills" honeypot that a
naive keyword baseline ranks near the top.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full scoring model
and [`docs/DECK.md`](docs/DECK.md) for the approach narrative.

---

## Project layout

```
india_runs/
├── rank.py                  # entrypoint → submission.csv + audit.json
├── job_description.txt      # swappable role definition
├── submission_metadata.yaml # portal metadata (fill in team fields before submitting)
├── build_deck.py            # generate docs/redrob_deck.pptx  (pip install python-pptx)
├── extract_docx.py          # dump .docx challenge files to .txt (stdlib only)
├── engine/                  # pure standard-library ranking engine
│   ├── role.py              #   skill taxonomy + title weights + JD loading
│   ├── loader.py            #   schema-preserving jsonl/json loader
│   ├── textsim.py           #   TF-IDF + cosine similarity (semantic channel)
│   ├── signals.py           #   per-profile signal extraction
│   ├── scoring.py           #   blend + honeypot trust + rationale
│   └── submission.py        #   ranking + validator-exact CSV + JSON audit
├── docs/
│   ├── ARCHITECTURE.md
│   └── DECK.md
└── tests/
    └── test_engine.py       # offline tests incl. a honeypot regression case
```

---

## Swapping the role

The reproduce command takes no JD argument — the role lives in
`job_description.txt`. Replace its contents with a different JD and the
pipeline re-derives keywords automatically. Extend the skill/title taxonomy
in `engine/role.py` for a substantially different domain.

---

## Tests

```bash
python -m pytest tests/ -q       # requires pytest
# or, with zero third-party deps:
python tests/test_engine.py
```

---

## Build the deck

```bash
pip install python-pptx
python build_deck.py             # -> docs/redrob_deck.pptx
# then export to PDF via PowerPoint / LibreOffice / Google Slides
```

Edit `TEAM_NAME`, `TEAM_LEADER`, `GITHUB`, and `SANDBOX` at the top of
`build_deck.py` before generating.
