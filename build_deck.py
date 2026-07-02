"""Generate the India.RUNS submission deck as a .pptx (offline).

    pip install python-pptx
    python build_deck.py            # -> docs/redrob_deck.pptx

Then export to PDF (PowerPoint / LibreOffice / Google Slides) for submission.
Mirrors the official template's 11 slides; edit TEAM_* below before running.
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Emu, Inches, Pt
except ImportError:
    sys.exit("Missing dependency. Run:  pip install python-pptx")

# ---- EDIT THESE ------------------------------------------------------------
TEAM_NAME = "chungus"
TEAM_LEADER = "Ayush Anand"
GITHUB = "https://github.com/anandd2006/candidate_picker"
SANDBOX = "https://huggingface.co/spaces/ayushanand16333_3190/redrob-ranker"
# ---------------------------------------------------------------------------

BG = RGBColor(0x0B, 0x08, 0x1A)      # near-black indigo
ACCENT = RGBColor(0x6D, 0x4A, 0xFF)  # violet
ACCENT2 = RGBColor(0xFF, 0x5A, 0x36)  # ember
WHITE = RGBColor(0xF5, 0xF5, 0xFA)
MUTED = RGBColor(0xB8, 0xB4, 0xCC)

SLIDES = [
    ("Solution Overview", [
        ("What is your proposed solution?", [
            "Offline, deterministic, standard-library-only ranker: JD -> structured role model.",
            "Scores every candidate on six signals, blends them, applies a honeypot trust multiplier.",
            "Emits a validator-conformant top-100 shortlist with a written reason per candidate.",
            "One command; no network, no GPU, no pip install; runs in seconds on a laptop.",
        ]),
        ("What differentiates you from traditional matching?", [
            "Keyword filters match strings; we make title & career trajectory the decisive signal.",
            "Skills count only when trust-backed (endorsements x duration x platform assessment).",
            "A multiplicative penalty demotes keyword-stuffers (e.g. 'Accountant with 8 AI skills').",
        ]),
    ]),
    ("JD Understanding & Candidate Evaluation", [
        ("Key requirements extracted from the JD", [
            "Role title + seniority; core (must-have) skills; support skills; experience band.",
        ]),
        ("Which signals matter most (beyond keywords)", [
            "1. Title/career fit (recency-weighted) - decisive.",
            "2. Trust-weighted skill coverage (endorsements, duration, assessments).",
            "3. Semantic fit of the whole profile; 4-5. experience/seniority + behavioral.",
        ]),
        ("Fit beyond keyword matching", [
            "Skill canonicalization + fuzzy matching; TF-IDF over summary & role descriptions.",
        ]),
    ]),
    ("Ranking Methodology", [
        ("Retrieve, score, and rank", [
            "Score all candidates on six [0,1] signals -> blend -> x trust.",
            "Sort by score desc, tie-break candidate_id asc -> top 100, ranks 1-100.",
        ]),
        ("Models / algorithms / heuristics", [
            "TF-IDF (unigram+bigram) + cosine (pure Python) for semantic fit.",
            "Transparent weighted linear blend; rule-based honeypot heuristics; fuzzy matching.",
        ]),
        ("Combining signals", [
            "final = (0.30*title_career + 0.24*skills + 0.18*semantic + 0.10*experience"
            " + 0.06*seniority + 0.12*behavioral) x honeypot_trust",
        ]),
    ]),
    ("Explainability & Data Validation", [
        ("How decisions are explained", [
            "One-line evidence-grounded rationale per candidate (title, years, top skills, flags).",
            "Full submission.audit.json with all sub-scores, matched skills, and trust.",
        ]),
        ("Preventing hallucinations", [
            "100% deterministic; reads only structured fields; no LLM in the scoring path.",
        ]),
        ("Inconsistent / low-quality / suspicious profiles", [
            "Six honeypot flags -> multiplicative trust penalty (capped -60%):",
            "title_skill_mismatch, unendorsed_skills, no_assessment_backing,",
            "experience_inconsistency, low_completeness, unverified.",
        ]),
    ]),
    ("End-to-End Workflow", [
        ("From JD input to ranked output", [
            "job_description.txt -> role model (skills taxonomy + title weights + keywords).",
            "candidates.jsonl -> load (schema-preserving) -> profile_text.",
            "TF-IDF semantic + 5 structured signals -> weighted blend x honeypot trust.",
            "sort (score down, id up) -> top 100 -> submission.csv + submission.audit.json.",
            "Command: python rank.py --candidates ./candidates.jsonl --out ./submission.csv",
        ]),
    ]),
    ("System Architecture", [
        ("Pipeline (pure std-lib, offline, deterministic)", [
            "RoleModel (engine/role.py): core/support skill taxonomy + title-relevance weights.",
            "loader.py -> profiles ; textsim.py -> semantic channel.",
            "signals.py: semantic | title/career | skills(trust) | experience | seniority | behavioral.",
            "scoring.py: blend x honeypot trust -> submission.py: CSV (top-100) + JSON audit.",
        ]),
    ]),
    ("Results & Performance", [
        ("Ranking quality", [
            "Genuine ML engineers rise; keyword-stuffer honeypots are demoted.",
            "This is the exact failure mode the naive baseline (sample_submission.csv) shows.",
            "Regression test: genuine engineer outranks an identical-skills honeypot, which is flagged.",
        ]),
        ("Runtime & compute constraints", [
            "No network, no GPU, no pip install; standard library only.",
            "Thousands of candidates in seconds on 8-core CPU / 16GB - inside the 5-min budget.",
            "Output passes validate_submission.py.",
        ]),
    ]),
    ("Technologies Used", [
        ("Stack & rationale", [
            "Python 3 standard library only: json, csv, math, re, difflib, dataclasses.",
            "No pandas / scikit-learn / PyTorch required for ranking.",
            "Why: offline, deterministic, reproducible; meets compute rules; fully auditable.",
            "(Deck generation optionally uses python-pptx - not part of the ranking path.)",
        ]),
    ]),
    ("Submission Assets", [
        ("Deliverables", [
            f"GitHub repo: {GITHUB}",
            "Ranked output: submission.csv (top-100) + submission.audit.json.",
            "Reproduce: python rank.py --candidates ./candidates.jsonl --out ./submission.csv",
            f"Sandbox link: {SANDBOX}",
            "This deck as PDF; optional demo video.",
        ]),
    ]),
]


def _fill(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def _bg(slide, prs):
    r = slide.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
    _fill(r, BG)
    r.shadow.inherit = False
    # accent side bar
    bar = slide.shapes.add_shape(1, 0, 0, Inches(0.18), prs.slide_height)
    _fill(bar, ACCENT)
    bar.shadow.inherit = False


def _text(slide, left, top, width, height, runs, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (txt, size, color, bold) in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = txt
        f = run.font
        f.size = Pt(size)
        f.color.rgb = color
        f.bold = bold
        f.name = "Calibri"
    return tb


def _brand(slide, prs):
    _text(slide, prs.slide_width - Inches(2.6), Inches(0.2), Inches(2.4),
          Inches(0.4), [("INDIA.RUNS  ·  redrob", 12, MUTED, True)],
          align=PP_ALIGN.RIGHT)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---- Title slide ----
    s = prs.slides.add_slide(blank)
    _bg(s, prs)
    band = s.shapes.add_shape(1, 0, Inches(2.2), prs.slide_width, Inches(0.06))
    _fill(band, ACCENT2)
    band.shadow.inherit = False
    _text(s, Inches(0.7), Inches(1.1), Inches(12), Inches(1.4),
          [("INDIA.RUNS", 54, WHITE, True)])
    _text(s, Inches(0.72), Inches(2.4), Inches(12), Inches(0.6),
          [("Build what next India runs on", 18, ACCENT, True)])
    _text(s, Inches(0.72), Inches(3.5), Inches(12), Inches(3),
          [(f"Team Name:  {TEAM_NAME}", 22, WHITE, False),
           (f"Team Leader Name:  {TEAM_LEADER}", 22, WHITE, False),
           ("Problem Statement:  Intelligent Candidate Discovery & Ranking -",
            20, MUTED, False),
           ("rank candidates by genuine fit, not keyword matching.", 20, MUTED, False)])

    # ---- Content slides ----
    for title, blocks in SLIDES:
        s = prs.slides.add_slide(blank)
        _bg(s, prs)
        _brand(s, prs)
        _text(s, Inches(0.6), Inches(0.45), Inches(11.5), Inches(0.9),
              [(title, 30, WHITE, True)])
        underline = s.shapes.add_shape(1, Inches(0.62), Inches(1.25),
                                       Inches(3.2), Inches(0.05))
        _fill(underline, ACCENT)
        underline.shadow.inherit = False

        runs = []
        for heading, bullets in blocks:
            runs.append((heading, 18, ACCENT2, True))
            for b in bullets:
                runs.append(("•  " + b, 14, WHITE, False))
            runs.append((" ", 6, MUTED, False))
        _text(s, Inches(0.7), Inches(1.5), Inches(12), Inches(5.6), runs)

    # ---- Thank-you slide ----
    s = prs.slides.add_slide(blank)
    _bg(s, prs)
    _text(s, Inches(0.7), Inches(2.4), Inches(12), Inches(1.2),
          [("INDIA.RUNS", 40, WHITE, True)])
    _text(s, Inches(0.72), Inches(3.4), Inches(12), Inches(1.4),
          [("THANK YOU", 60, ACCENT, True)])
    _text(s, Inches(0.72), Inches(4.9), Inches(12), Inches(0.6),
          [("Smarter hiring: understanding, not keyword matching.", 18, MUTED, False)])

    out = Path(__file__).resolve().parent / "docs" / "redrob_deck.pptx"
    out.parent.mkdir(exist_ok=True)
    prs.save(out)
    print(f"Deck written -> {out}")
    print("Export to PDF via PowerPoint / LibreOffice / Google Slides for submission.")


if __name__ == "__main__":
    build()
