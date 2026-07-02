"""Combine signals into a transparent final score, with honeypot defense.

Design principle: a great recruiter is not fooled by a long skills list on an
unrelated career. So the *decisive* weight is title/career fit, skills only
count when they are trust-backed (endorsements + duration + assessments), and a
multiplicative honeypot penalty demotes classic keyword-stuffer profiles.

    final = weighted_sum(signals) * trust_multiplier
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from . import signals as sig
from .role import RoleModel

# Additive component weights (relative; the code normalizes).
WEIGHTS = {
    "title_career": 0.30,   # decisive — the anti-stuffer backbone
    "skills": 0.24,         # trust-weighted coverage
    "semantic": 0.18,       # JD vs whole-profile narrative
    "experience": 0.10,
    "seniority": 0.06,
    "behavioral": 0.12,
}
_WSUM = sum(WEIGHTS.values())

MAX_PENALTY = 0.60  # a clear honeypot loses up to 60% multiplicatively


@dataclass
class Scored:
    candidate_id: str
    score: float
    subscores: Dict[str, float]
    trust: float
    flags: List[str]
    matched_core: List[str]
    matched_support: List[str]
    reasoning: str
    profile_snapshot: Dict = field(default_factory=dict)


def _honeypot(c: Dict, role: RoleModel, matched: Dict[str, Dict],
              title_career: float) -> tuple:
    """Return (trust in [0,1], flags). Higher trust = more believable."""
    flags: List[str] = []
    penalty = 0.0
    core_claimed = [m for m in matched.values() if m["is_core"]]
    n_core = len(core_claimed)

    # 1) Classic honeypot: unrelated career but a pile of AI core skills.
    if title_career < 0.2 and n_core >= 4:
        penalty += 0.35
        flags.append("title_skill_mismatch")

    # 2) Lazy stuffing: core skills with no endorsements and no tenure.
    if n_core >= 3:
        mean_end = sum(m["endorsements"] for m in core_claimed) / n_core
        mean_dur = sum(m["duration"] for m in core_claimed) / n_core
        if mean_end < 2 and mean_dur < 8:
            penalty += 0.20
            flags.append("unendorsed_skills")

    # 3) Claims core skills but none are backed by a platform assessment.
    assessed = sig.signals(c).get("skill_assessment_scores") or {}
    if n_core >= 4 and not assessed:
        penalty += 0.08
        flags.append("no_assessment_backing")

    # 4) Stated experience inconsistent with career-history durations.
    yoe = sig.years(c)
    hist_months = sum(sig._safe_int(r.get("duration_months")) for r in sig.career(c))
    hist_years = hist_months / 12.0
    if yoe > 0 and abs(yoe - hist_years) > max(3.0, 0.6 * yoe):
        penalty += 0.10
        flags.append("experience_inconsistency")

    # 5) Thin / unverified profile.
    comp = sig._safe_float(sig.signals(c).get("profile_completeness_score"))
    if comp is not None and comp < 40:
        penalty += 0.08
        flags.append("low_completeness")
    s = sig.signals(c)
    if not s.get("verified_email") and not s.get("verified_phone"):
        penalty += 0.05
        flags.append("unverified")

    trust = 1.0 - min(MAX_PENALTY, penalty)
    return trust, flags


def _reasoning(c: Dict, sub: Dict[str, float], matched: Dict[str, Dict],
               trust: float, flags: List[str]) -> str:
    p = sig.profile(c)
    title = p.get("current_title", "?")
    yoe = sig.years(c)
    core = [k for k, m in matched.items() if m["is_core"]]
    core_sorted = sorted(core, key=lambda k: -matched[k]["trust"])[:3]
    resp = sig._safe_float(sig.signals(c).get("recruiter_response_rate"))

    bits = [f"{title}, {yoe:.1f} yrs"]
    if core_sorted:
        end = [matched[k]["endorsements"] for k in core]
        avg_end = sum(end) / len(end) if end else 0
        bits.append(f"core skills {'/'.join(core_sorted)} (avg {avg_end:.0f} endorsements)")
    else:
        bits.append("no trust-backed core ML skills")
    if sub["title_career"] >= 0.8:
        bits.append("strong ML career fit")
    elif sub["title_career"] >= 0.45:
        bits.append("adjacent/transitioning career")
    else:
        bits.append("career not aligned to ML")
    if resp is not None:
        bits.append(f"recruiter response {resp:.2f}")
    if flags:
        bits.append("flags: " + ", ".join(flags))
    return "; ".join(bits) + "."


def score_candidate(c: Dict, role: RoleModel, semantic: float) -> Scored:
    matched = sig.matched_skills(c, role)
    sub = {
        "title_career": sig.title_career_fit(c),
        "skills": sig.skill_fit(c, role, matched),
        "semantic": max(0.0, min(1.0, semantic)),
        "experience": sig.experience_fit(c, role),
        "seniority": sig.seniority_fit(c),
        "behavioral": sig.behavioral(c),
    }
    base = sum(WEIGHTS[k] * sub[k] for k in WEIGHTS) / _WSUM
    trust, flags = _honeypot(c, role, matched, sub["title_career"])
    final = base * trust

    matched_core = sorted([k for k, m in matched.items() if m["is_core"]])
    matched_support = sorted([k for k, m in matched.items() if not m["is_core"]])
    p = sig.profile(c)
    return Scored(
        candidate_id=c["candidate_id"],
        score=final,
        subscores={k: round(v, 4) for k, v in sub.items()},
        trust=round(trust, 4),
        flags=flags,
        matched_core=matched_core,
        matched_support=matched_support,
        reasoning=_reasoning(c, sub, matched, trust, flags),
        profile_snapshot={
            "current_title": p.get("current_title", ""),
            "years_of_experience": sig.years(c),
            "headline": p.get("headline", ""),
        },
    )
