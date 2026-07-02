"""Per-candidate signal extraction from the rich Redrob schema.

Each function returns a value in [0, 1] (except helpers). These are the
"understanding the whole profile" primitives: title/career fit, trust-weighted
skill coverage, experience fit, seniority fit, and behavioral signals. Honeypot
detection lives in scoring.py and reuses these.
"""
from __future__ import annotations

import difflib
from typing import Dict, List, Tuple

from .role import RoleModel, canonical_skill, title_fit

_PROFICIENCY = {"beginner": 0.25, "intermediate": 0.5, "advanced": 0.8, "expert": 1.0}


# --- accessors ---------------------------------------------------------------
def profile(c: Dict) -> Dict:
    return c.get("profile") or {}


def signals(c: Dict) -> Dict:
    return c.get("redrob_signals") or {}


def years(c: Dict) -> float:
    try:
        return float(profile(c).get("years_of_experience") or 0.0)
    except (TypeError, ValueError):
        return 0.0


def career(c: Dict) -> List[Dict]:
    ch = c.get("career_history")
    return ch if isinstance(ch, list) else []


def skills(c: Dict) -> List[Dict]:
    sk = c.get("skills")
    return sk if isinstance(sk, list) else []


# --- text for the semantic channel ------------------------------------------
def profile_text(c: Dict) -> str:
    p = profile(c)
    parts = [
        p.get("headline", ""), p.get("summary", ""),
        p.get("current_title", ""), p.get("current_industry", ""),
    ]
    for r in career(c):
        parts.append(r.get("title", ""))
        parts.append(r.get("description", ""))
    parts.append(" ".join(s.get("name", "") for s in skills(c)))
    for e in c.get("education", []) or []:
        parts.append(e.get("field_of_study", ""))
        parts.append(e.get("degree", ""))
    for cert in c.get("certifications", []) or []:
        parts.append(cert.get("name", ""))
    return "\n".join(str(x) for x in parts if x)


# --- skill matching ----------------------------------------------------------
def _match_skill(cand_skill: str, target_skills: List[str]) -> str | None:
    cs = canonical_skill(cand_skill)
    if cs in target_skills:
        return cs
    # fuzzy: catch typos / near variants without over-matching
    hit = difflib.get_close_matches(cs, target_skills, n=1, cutoff=0.9)
    if hit:
        return hit[0]
    for t in target_skills:
        if len(t) >= 5 and (t in cs or cs in t):
            return t
    return None


def matched_skills(c: Dict, role: RoleModel) -> Dict[str, Dict]:
    """canonical role-skill -> the candidate's best skill record for it."""
    weights = role.all_skill_weights()
    targets = list(weights)
    assessment = {canonical_skill(k): v
                  for k, v in (signals(c).get("skill_assessment_scores") or {}).items()}
    found: Dict[str, Dict] = {}
    for s in skills(c):
        name = s.get("name", "")
        canon = _match_skill(name, targets)
        if not canon:
            continue
        prof = _PROFICIENCY.get(str(s.get("proficiency", "")).lower(), 0.4)
        endorsements = _safe_int(s.get("endorsements"))
        duration = _safe_int(s.get("duration_months"))
        # per-skill trust: how believable is this claimed skill?
        assess = assessment.get(canon)
        backing = (
            0.30 * min(endorsements / 15.0, 1.0)
            + 0.30 * min(duration / 24.0, 1.0)
            + 0.40 * prof
        )
        if assess is not None:
            backing = 0.6 * backing + 0.4 * (assess / 100.0)
        rec = {
            "weight": weights[canon], "proficiency": prof,
            "endorsements": endorsements, "duration": duration,
            "assessment": assess, "trust": max(0.0, min(1.0, backing)),
            "is_core": canon in role.core_skills,
        }
        # keep the strongest record if the skill appears twice
        if canon not in found or rec["trust"] > found[canon]["trust"]:
            found[canon] = rec
    return found


# --- signals -----------------------------------------------------------------
def skill_fit(c: Dict, role: RoleModel, matched: Dict[str, Dict]) -> float:
    """Trust-weighted coverage of core + support skills.

    A stuffed skill (no endorsements, no duration, no assessment) contributes
    almost nothing because its per-skill trust is low. Core skills dominate.
    """
    core_got = sum(m["weight"] * m["trust"] for m in matched.values() if m["is_core"])
    support_got = sum(m["weight"] * m["trust"]
                      for m in matched.values() if not m["is_core"])
    # Normalize against a realistic "enough core coverage" target (~5 weighted
    # trust-backed core skills = full marks), not the whole taxonomy, so a
    # genuine specialist can reach 1.0 while a low-trust stuffer stays low.
    core_cov = min(core_got / 5.0, 1.0)
    support_cov = min(support_got / 2.0, 1.0)  # support saturates quickly
    return max(0.0, min(1.0, 0.8 * core_cov + 0.2 * support_cov))


def title_career_fit(c: Dict) -> float:
    """Recency-weighted relevance of the candidate's titles to the role."""
    cur = title_fit(profile(c).get("current_title", ""))
    roles = career(c)
    if not roles:
        return cur
    # weight recent roles more; is_current first, else by order
    ordered = sorted(roles, key=lambda r: (not r.get("is_current", False)))
    weights = [0.9 ** i for i in range(len(ordered))]
    wsum = sum(weights)
    recent = sum(w * title_fit(r.get("title", "")) for w, r in zip(weights, ordered)) / wsum
    best = max(title_fit(r.get("title", "")) for r in ordered)
    return max(0.0, min(1.0, 0.5 * cur + 0.3 * recent + 0.2 * best))


def experience_fit(c: Dict, role: RoleModel) -> float:
    y = years(c)
    lo_i, hi_i = role.ideal_years
    lo_a, hi_a = role.acceptable_years
    if lo_i <= y <= hi_i:
        return 1.0
    if y < lo_i:
        if y <= lo_a:
            return max(0.15, 0.3 * (y / lo_a) if lo_a else 0.15)
        return 0.3 + 0.7 * (y - lo_a) / (lo_i - lo_a)
    # overqualified: gentle decay
    if y >= hi_a:
        return 0.5
    return 1.0 - 0.5 * (y - hi_i) / (hi_a - hi_i)


def seniority_fit(c: Dict) -> float:
    y = years(c)
    title = profile(c).get("current_title", "").lower()
    if "intern" in title or y < 1.5:
        return 0.35
    if "junior" in title or y < 3:
        return 0.6
    if "principal" in title or "head" in title or "vp" in title or y > 15:
        return 0.8
    return 1.0  # mid/senior sweet spot


def behavioral(c: Dict) -> float:
    s = signals(c)
    comps: List[Tuple[float, float]] = []  # (value in [0,1], weight)

    def add(val, weight, neutral=0.4):
        comps.append((neutral if val is None else max(0.0, min(1.0, val)), weight))

    add(_safe_float(s.get("recruiter_response_rate")), 0.18)
    add(_safe_float(s.get("interview_completion_rate")), 0.14)

    gh = _safe_float(s.get("github_activity_score"))
    add(None if gh is None or gh < 0 else gh / 100.0, 0.18)

    oa = _safe_float(s.get("offer_acceptance_rate"))
    add(None if oa is None or oa < 0 else oa, 0.10)

    assess = s.get("skill_assessment_scores") or {}
    if assess:
        vals = [v for v in assess.values() if isinstance(v, (int, float))]
        add(sum(vals) / len(vals) / 100.0 if vals else None, 0.18)
    else:
        add(None, 0.18)

    comp = _safe_float(s.get("profile_completeness_score"))
    add(None if comp is None else comp / 100.0, 0.10)

    # small engagement + intent bonuses
    intent = 0.0
    if s.get("open_to_work_flag"):
        intent += 0.5
    saved = _safe_int(s.get("saved_by_recruiters_30d"))
    intent += min(saved / 10.0, 0.5)
    add(min(intent, 1.0), 0.12)

    total_w = sum(w for _, w in comps) or 1.0
    return sum(v * w for v, w in comps) / total_w


# --- helpers -----------------------------------------------------------------
def _safe_int(v) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def _safe_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
