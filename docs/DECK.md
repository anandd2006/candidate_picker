# Redrob · India.RUNS — Submission Deck

> Fills the **official India.runs template** slide-for-slide. Either copy each
> block into the provided template, or run `python build_deck.py` to generate
> `docs/redrob_deck.pptx` directly, then export to PDF.

---

## Slide 1 — Title

- **Team Name:** _<your team name>_
- **Team Leader Name:** _<your name>_
- **Problem Statement:** Intelligent Candidate Discovery & Ranking — read a job
  description and rank candidates by genuine fit (not keyword matching),
  returning a shortlist a recruiter can trust.

---

## Slide 2 — Solution Overview

**What is your proposed solution?**
- A fully **offline, deterministic, standard-library-only** ranker: reads the JD
  into a structured role model, scores every candidate on **six signals**, blends
  them, then applies a **honeypot trust multiplier**, and emits a
  validator-conformant **top-100 shortlist with a written reason per candidate**.
- One command, no network, no GPU, no pip install; runs in seconds on a laptop.

**What differentiates your approach from traditional candidate matching?**
- Keyword filters match **strings**; we weight **title & career trajectory as the
  decisive signal**.
- Skills only count when **trust-backed** (endorsements × duration × platform
  assessment) — a listed keyword with no backing is worth ~nothing.
- A multiplicative **honeypot penalty demotes keyword-stuffers** (e.g. an
  "Accountant with 8 AI skills") that naive matchers rank near the top.

---

## Slide 3 — JD Understanding & Candidate Evaluation

**Key requirements extracted from the JD**
- Role title + seniority band; **core (must-have) skills** (Python, ML/DL,
  PyTorch/TensorFlow, NLP, LLM, transformers, MLOps); **support skills** (SQL,
  Spark, cloud, vector DBs); target **experience range**.

**Which candidate signals matter most (beyond keyword match)**
1. **Title / career fit** (recency-weighted) — decisive.
2. **Trust-weighted skill coverage** — endorsements, duration, assessment scores.
3. **Semantic fit** — TF-IDF of the *entire* profile vs the JD narrative.
4. **Experience & seniority fit**; 5. **behavioral Redrob signals**.

**How we evaluate fit beyond keywords**
- Skill **canonicalization + fuzzy matching** (`ReactJS≈React.js`, `LLMs≈LLM`).
- Semantic similarity over summary + role descriptions, not just the skills list.

---

## Slide 4 — Ranking Methodology

**How the system retrieves, scores, and ranks**
- Score **all** candidates on six [0,1] signals → blend → × trust → sort by score
  (desc), tie-break `candidate_id` (asc) → take **top 100**, assign ranks 1–100.

**Models / algorithms / heuristics used**
- TF-IDF (unigram+bigram) + cosine (pure Python) for semantic fit.
- Transparent **weighted linear blend** for the signals.
- **Rule-based honeypot heuristics** + fuzzy string matching (`difflib`).

**How multiple signals combine into a final ranking**
```
final = ( 0.30·title_career + 0.24·skills + 0.18·semantic
        + 0.10·experience + 0.06·seniority + 0.12·behavioral ) × honeypot_trust
```

---

## Slide 5 — Explainability & Data Validation

**How ranking decisions are explained**
- Every candidate ships a one-line, evidence-grounded rationale (title, years,
  top trust-backed skills, career-fit verdict, response rate, flags) **plus** a
  full `submission.audit.json` with all sub-scores, matched skills, and trust.

**How we prevent hallucinations / unsupported justifications**
- Ranking is **100% deterministic** and reads only structured profile fields — no
  LLM in the scoring path, so nothing can be invented. Same input → same output.

**Handling inconsistent / low-quality / suspicious profiles**
- Six honeypot flags → multiplicative trust penalty (capped −60%):
  `title_skill_mismatch`, `unendorsed_skills`, `no_assessment_backing`,
  `experience_inconsistency`, `low_completeness`, `unverified`.

---

## Slide 6 — End-to-End Workflow

```
job_description.txt ─► role model (skills taxonomy + title weights + keywords)
candidates.jsonl ───► load (schema-preserving)
      └► profile_text ─► TF-IDF cosine vs JD ─► semantic signal
      └► career + skills + redrob_signals ─► 5 structured signals
                     │
      weighted blend × honeypot trust ─► score
                     │
      sort (score↓, id↑) ─► top 100 ─► submission.csv + submission.audit.json
```
One command: `python rank.py --candidates ./candidates.jsonl --out ./submission.csv`

---

## Slide 7 — System Architecture

```
                    ┌──────────────────────────┐
 job_description.txt│      RoleModel           │  core/support skill taxonomy,
 ──────────────────►│  (engine/role.py)        │  title-relevance weights
                    └────────────┬─────────────┘
 candidates.jsonl                │
 ──► loader.py ──► [profiles] ──►│
                                 ▼
        ┌──────────────── engine/signals.py ─────────────────┐
        │ semantic(textsim.py) · title/career · skills(trust) │
        │ experience · seniority · behavioral                 │
        └───────────────────────┬─────────────────────────────┘
                                 ▼
                    engine/scoring.py  (blend × honeypot trust)
                                 ▼
                    engine/submission.py
                    → submission.csv (top-100, validator-exact)
                    → submission.audit.json (full explainability)
```
Pure standard library · offline · deterministic.

---

## Slide 8 — Results & Performance

**Results / insights that demonstrate ranking quality**
- Genuine ML engineers rise to the top; keyword-stuffer honeypots (Accountant /
  Civil Engineer / Content Writer listing 8 AI skills) are correctly demoted —
  the exact failure mode the naive baseline (`sample_submission.csv`) exhibits.
- Regression test proves a genuine ML engineer outranks an identical-skills
  honeypot and that the honeypot is flagged.

**Meeting the challenge's runtime & compute constraints**
- **No network, no GPU, no pip install**; standard library only.
- Thousands of candidates ranked in **seconds** on 8-core CPU / 16 GB, well
  inside the 5-minute budget. Output passes `validate_submission.py`.

---

## Slide 9 — Technologies Used

- **Python 3 standard library only** — `json`, `csv`, `math`, `re`, `difflib`,
  `dataclasses`. No pandas / scikit-learn / PyTorch required for ranking.
- **Why:** guarantees offline, deterministic, reproducible execution that meets
  the compute rules and eliminates "works on my machine" risk. Every score is
  transparent and auditable — defensible in a Stage-5 interview.
- (Deck generation optionally uses `python-pptx`; not part of the ranking path.)

---

## Slide 10 — Submission Assets

- **GitHub repo:** _<link>_ — `rank.py` + `engine/` + docs + tests.
- **Ranked output:** `submission.csv` (top-100) + `submission.audit.json`.
- **Reproduce:** `python rank.py --candidates ./candidates.jsonl --out ./submission.csv`
- **Sandbox link:** _<HuggingFace Space / Streamlit / Colab>_
- **Deck (this file) as PDF**, and optional demo video.

---

## Slide 11 — Thank You

**India.RUNS — smarter hiring: understanding, not keyword matching.**
