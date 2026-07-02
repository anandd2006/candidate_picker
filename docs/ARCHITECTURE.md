# Architecture

A single offline command turns raw candidate JSONL into a ranked, explained,
validator-conformant shortlist.

```
job_description.txt ─► role model (skills taxonomy + title weights + keywords)
candidates.jsonl ────► load (schema-preserving)
                          │
        ┌─────────────────┴──────────────────────────────────────────┐
        │  per candidate                                              │
        │                                                             │
        │   profile_text ─► TF-IDF cosine vs JD  ──────► semantic     │
        │   career_history + current_title ────────────► title/career│
        │   skills[endorsements,duration,proficiency] ─► skill (trust)│
        │        + redrob_signals.skill_assessment_scores             │
        │   years_of_experience ───────────────────────► experience  │
        │   title + years ─────────────────────────────► seniority   │
        │   redrob_signals (response, github, ...) ────► behavioral  │
        │                                                             │
        │   weighted_sum(signals) × honeypot_trust ────► final score │
        └─────────────────────────────────────────────────────────────┘
                          │
                sort (score desc, id asc) ─► top 100 ─► rank 1..100
                          │
        submission.csv (contract-exact)  +  submission.audit.json
```

## Modules (`engine/`, standard library only)

| File | Responsibility |
|---|---|
| `role.py` | The role model: skill taxonomy (core/support + synonyms), title-relevance weights, JD loading & keyword enrichment. |
| `loader.py` | Read `.jsonl`/`.json` candidates, preserving the full nested schema. |
| `textsim.py` | TF-IDF (unigram+bigram) + cosine, pure Python. The semantic channel. |
| `signals.py` | Extract each [0,1] signal from a profile: title/career, trust-weighted skills, experience, seniority, behavioral. |
| `scoring.py` | Blend signals, compute honeypot trust, build the rationale. |
| `submission.py` | Rank, take top-N, write the exact CSV + JSON audit. |
| `rank.py` (root) | CLI orchestration. |

## Scoring detail

**Additive base** (weights normalized):

```
base = ( 0.30·title_career + 0.24·skills + 0.18·semantic
       + 0.10·experience + 0.06·seniority + 0.12·behavioral ) / Σweights
final = base × trust
```

**Per-skill trust** (why stuffing fails):

```
backing = 0.30·min(endorsements/15, 1) + 0.30·min(duration_months/24, 1)
        + 0.40·proficiency
# if the platform has an assessment score for the skill:
backing = 0.60·backing + 0.40·(assessment/100)
```

Skill coverage sums `weight × trust` over matched skills, core-weighted. So a
core skill listed with no endorsements/duration/assessment contributes almost
nothing — the profile has to *earn* the skill.

**Honeypot trust** (multiplicative, capped at −60%):

| Flag | Trigger |
|---|---|
| `title_skill_mismatch` | title/career fit < 0.2 **and** ≥ 4 core skills claimed |
| `unendorsed_skills` | ≥ 3 core skills, mean endorsements < 2 and mean duration < 8 mo |
| `no_assessment_backing` | ≥ 4 core skills but no platform assessments |
| `experience_inconsistency` | stated years vs career-history months disagree |
| `low_completeness` | profile completeness < 40 |
| `unverified` | neither email nor phone verified |

## Determinism & the compute contract

- No network, no GPU, no API keys, no pip install — standard library only.
- Same input ⇒ identical output (stable sort with an explicit tie-break).
- Ranking sorts on the **rounded** score that is actually written, so the
  `score` column is guaranteed non-increasing and ties break by `candidate_id`
  ascending — exactly what `validate_submission.py` checks.
- Complexity is ~O(total tokens); thousands of candidates rank in seconds.

## Swapping the role

The reproduce command takes no JD argument, so the role lives in
`job_description.txt`. Replace its contents and the pipeline re-derives the
keyword set automatically; the skill taxonomy in `role.py` can be extended for a
substantially different domain.
