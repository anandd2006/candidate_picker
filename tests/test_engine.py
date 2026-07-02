"""Offline tests for the Redrob ranking engine.

Runs under pytest *or* as a plain script (`python tests/test_engine.py`) with no
third-party dependencies — matching the offline, std-lib-only design.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine.role import load_role, title_fit  # noqa: E402
from engine.scoring import score_candidate  # noqa: E402
from engine.submission import rank_and_write  # noqa: E402


def _genuine_ml_engineer():
    return {
        "candidate_id": "CAND_0000001",
        "profile": {
            "anonymized_name": "A B", "headline": "ML Engineer | PyTorch, LLMs",
            "summary": "Built and shipped NLP and LLM systems in production, "
                       "fine-tuning transformers and deploying with MLOps.",
            "location": "Bangalore", "country": "India",
            "years_of_experience": 6.0, "current_title": "Machine Learning Engineer",
            "current_company": "Acme", "current_company_size": "501-1000",
            "current_industry": "Software",
        },
        "career_history": [
            {"company": "Acme", "title": "Machine Learning Engineer",
             "start_date": "2021-01-01", "end_date": None, "duration_months": 54,
             "is_current": True, "industry": "Software", "company_size": "501-1000",
             "description": "Fine-tuned LLMs, built RAG pipelines, deployed models."},
            {"company": "Beta", "title": "Data Scientist",
             "start_date": "2018-01-01", "end_date": "2020-12-01",
             "duration_months": 24, "is_current": False, "industry": "Software",
             "company_size": "51-200", "description": "Trained deep learning models."},
        ],
        "education": [{"institution": "IIT", "degree": "B.Tech",
                       "field_of_study": "Computer Science", "start_year": 2014,
                       "end_year": 2018, "grade": "8.5", "tier": "tier_1"}],
        "skills": [
            {"name": "PyTorch", "proficiency": "expert", "endorsements": 40, "duration_months": 60},
            {"name": "LLM", "proficiency": "advanced", "endorsements": 35, "duration_months": 36},
            {"name": "NLP", "proficiency": "advanced", "endorsements": 30, "duration_months": 48},
            {"name": "Machine Learning", "proficiency": "expert", "endorsements": 50, "duration_months": 72},
        ],
        "redrob_signals": {
            "profile_completeness_score": 95, "signup_date": "2020-01-01",
            "last_active_date": "2026-06-01", "open_to_work_flag": True,
            "profile_views_received_30d": 50, "applications_submitted_30d": 3,
            "recruiter_response_rate": 0.83, "avg_response_time_hours": 5,
            "skill_assessment_scores": {"PyTorch": 88, "LLM": 82, "Machine Learning": 90},
            "connection_count": 500, "endorsements_received": 155,
            "notice_period_days": 30, "expected_salary_range_inr_lpa": {"min": 30, "max": 45},
            "preferred_work_mode": "hybrid", "willing_to_relocate": True,
            "github_activity_score": 78, "search_appearance_30d": 40,
            "saved_by_recruiters_30d": 8, "interview_completion_rate": 0.9,
            "offer_acceptance_rate": 0.7, "verified_email": True,
            "verified_phone": True, "linkedin_connected": True,
        },
    }


def _honeypot_stuffer():
    c = _genuine_ml_engineer()
    c["candidate_id"] = "CAND_0000002"
    c["profile"]["current_title"] = "Accountant"
    c["profile"]["headline"] = "Accountant"
    c["profile"]["summary"] = "Chartered accountant handling audits and taxation."
    c["career_history"] = [
        {"company": "Ledger LLP", "title": "Accountant", "start_date": "2016-01-01",
         "end_date": None, "duration_months": 96, "is_current": True,
         "industry": "Finance", "company_size": "11-50",
         "description": "Bookkeeping, audits, GST filing, financial statements."},
    ]
    # Long list of AI skills, all unbacked — the classic stuffer.
    c["skills"] = [
        {"name": n, "proficiency": "beginner", "endorsements": 0, "duration_months": 1}
        for n in ["Machine Learning", "Deep Learning", "PyTorch", "TensorFlow",
                  "LLM", "NLP", "Transformers", "Generative AI"]
    ]
    c["redrob_signals"]["skill_assessment_scores"] = {}
    c["redrob_signals"]["profile_completeness_score"] = 35
    c["redrob_signals"]["verified_email"] = False
    c["redrob_signals"]["verified_phone"] = False
    return c


def test_title_fit_ranking():
    assert title_fit("Machine Learning Engineer") > title_fit("Data Scientist")
    assert title_fit("Data Scientist") > title_fit("Accountant")
    assert title_fit("Civil Engineer") < 0.2


def test_genuine_beats_honeypot():
    role = load_role()
    genuine = score_candidate(_genuine_ml_engineer(), role, semantic=0.6)
    honey = score_candidate(_honeypot_stuffer(), role, semantic=0.2)
    assert genuine.score > honey.score
    assert "title_skill_mismatch" in honey.flags
    assert genuine.trust >= honey.trust


def test_submission_format(tmp_path=None):
    import tempfile
    role = load_role()
    scored = [
        score_candidate(_genuine_ml_engineer(), role, 0.6),
        score_candidate(_honeypot_stuffer(), role, 0.2),
    ]
    out_dir = Path(tempfile.mkdtemp())
    out = out_dir / "sub.csv"
    meta = rank_and_write(scored, out, top_n=2)
    assert meta["written_rows"] == 2
    lines = out.read_text(encoding="utf-8").strip().splitlines()
    assert lines[0] == "candidate_id,rank,score,reasoning"
    # non-increasing score by rank
    import csv
    rows = list(csv.reader(lines[1:]))
    scores = [float(r[2]) for r in rows]
    assert scores == sorted(scores, reverse=True)
    assert [int(r[1]) for r in rows] == [1, 2]


def test_xlsx_output():
    """The .xlsx is a valid ZIP/OOXML package with the expected parts and data."""
    import tempfile, zipfile
    role = load_role()
    scored = [
        score_candidate(_genuine_ml_engineer(), role, 0.6),
        score_candidate(_honeypot_stuffer(), role, 0.2),
    ]
    out = Path(tempfile.mkdtemp()) / "sub.csv"
    meta = rank_and_write(scored, out, top_n=2)
    xlsx = Path(meta["output_xlsx"])
    assert xlsx.exists() and xlsx.suffix == ".xlsx"
    assert zipfile.is_zipfile(xlsx)
    with zipfile.ZipFile(xlsx) as z:
        names = set(z.namelist())
        for part in ("[Content_Types].xml", "xl/workbook.xml",
                     "xl/worksheets/sheet1.xml", "xl/styles.xml"):
            assert part in names, f"missing {part}"
        sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert "Reasoning" in sheet          # header row present
    assert "CAND_0000001" in sheet       # ranked data present


def _run_all():
    passed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"  ok  {name}")
            passed += 1
    print(f"\n{passed} tests passed.")


if __name__ == "__main__":
    _run_all()
