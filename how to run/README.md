# How to Run — Candidate Picker (Redrob Ranker)

A fully **offline, CPU-only** candidate ranker. It uses **only the Python
standard library** — no `pip install`, no GPU, no network, no API keys.

---

## 1. Requirements

- **Python 3.9+** (developed on 3.11; standard library only).
- Nothing else to install to run the ranker.
- `pytest` is optional — only needed if you want to run the test suite with it.

Check Python is available:

```bash
python --version
```

(On some systems use `python3` instead of `python`.)

---

## 2. Get the dataset

The candidate dataset and the official `validate_submission.py` ship with the
**challenge materials** and are **not** committed to this repo. Before running,
place the organizer-provided `candidates.jsonl` (or `sample_candidates.json`)
in the project root.

## 3. Run the ranker (the reproduce command)

From the project root (`candidate_picker/`):

```bash
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
```

This writes two files next to each other:

| File | What it is |
|------|------------|
| `submission.csv` | Exactly 100 rows — `candidate_id,rank,score,reasoning`, validator-conformant |
| `submission.xlsx` | Same ranked shortlist as a formatted Excel sheet (Rank, Candidate ID, Score, Title, Years, Trust, Core Skills, Flags, Reasoning) |
| `submission.audit.json` | Per-candidate sub-scores, matched skills, trust, and flags (the "why") |

If `--candidates` is omitted or the path doesn't exist, `rank.py` auto-discovers
a nearby `candidates.jsonl` / `candidates.json`.

### Using the organizer's sample instead:

```bash
python rank.py --candidates ./sample_candidates.json --out ./submission.csv --top 100
```

---

## 4. Validate the submission

Using the official checker shipped with the challenge materials:

```bash
python validate_submission.py submission.csv
# -> Submission is valid.
```

---

## 5. Run the tests (optional)

```bash
# with pytest:
python -m pytest tests/ -q

# or zero third-party deps:
python tests/test_engine.py
```

---

## 6. Command-line options

```
python rank.py [--candidates PATH] [--out PATH] [--jd PATH] [--top N] [--quiet]

  --candidates  Path to candidates .jsonl (or .json). Default: candidates.jsonl
  --out         Output CSV path.                        Default: submission.csv
  --jd          Job-description text file.              Default: job_description.txt
  --top         Number of rows to write.                Default: 100 (required)
  --quiet       Suppress progress logging.
```

---

## 7. Swapping the role

The role lives in `job_description.txt` at the project root. Replace its
contents with a different JD and the pipeline re-derives keywords automatically.
For a substantially different domain, extend the skill/title taxonomy in
`engine/role.py`.

---

## Troubleshooting

- **`python: command not found`** → try `python3 rank.py ...`.
- **`Could not find candidates ...`** → pass an explicit `--candidates /path/to/candidates.jsonl`.
- **Only fewer than 100 rows written** → the dataset had fewer than 100 valid
  candidates; a valid submission requires exactly 100.
