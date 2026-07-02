"""The structured role model the ranker scores against.

The challenge ships a single fixed job description (the reproduce command takes
no JD argument), so the role is embedded here and can be swapped by editing
`job_description.txt` at the repo root — its text enriches the keyword set and
feeds the semantic channel, while the skill/title taxonomy below gives the
ranker its "understanding" of what the role actually needs.

Everything is lowercase-normalized. Weights are relative, not probabilities.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


# --- Skill canonicalization --------------------------------------------------
# Map the many ways a skill is written on a profile onto one canonical token,
# so "PyTorch", "torch", "Fine-tuning LLMs", "LLMs" collapse correctly.
SKILL_SYNONYMS: Dict[str, str] = {
    "ml": "machine learning",
    "machine-learning": "machine learning",
    "dl": "deep learning",
    "deep-learning": "deep learning",
    "nn": "neural networks",
    "neural network": "neural networks",
    "torch": "pytorch",
    "py-torch": "pytorch",
    "tf": "tensorflow",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "natural language processing": "nlp",
    "cv": "computer vision",
    "large language models": "llm",
    "large language model": "llm",
    "llms": "llm",
    "fine-tuning llms": "llm",
    "fine tuning": "fine-tuning",
    "finetuning": "fine-tuning",
    "genai": "generative ai",
    "gen ai": "generative ai",
    "huggingface": "hugging face",
    "hf transformers": "transformers",
    "rlhf": "reinforcement learning",
    "rl": "reinforcement learning",
    "w&b": "weights & biases",
    "wandb": "weights & biases",
    "vector db": "vector database",
    "vector databases": "vector database",
    "faiss": "vector database",
    "milvus": "vector database",
    "pinecone": "vector database",
    "gcp": "cloud",
    "aws": "cloud",
    "azure": "cloud",
}

# Core competencies for an AI/ML Engineer role (high weight, must-have flavor).
CORE_SKILLS: Dict[str, float] = {
    "machine learning": 1.0,
    "deep learning": 1.0,
    "pytorch": 1.0,
    "tensorflow": 0.9,
    "nlp": 0.95,
    "computer vision": 0.9,
    "llm": 1.0,
    "transformers": 0.95,
    "fine-tuning": 0.9,
    "generative ai": 0.9,
    "rag": 0.85,
    "langchain": 0.7,
    "hugging face": 0.8,
    "scikit-learn": 0.75,
    "neural networks": 0.85,
    "reinforcement learning": 0.7,
    "model deployment": 0.8,
    "mlops": 0.85,
    "python": 0.9,
}

# Supporting skills — genuinely relevant, lower weight (nice-to-have flavor).
SUPPORT_SKILLS: Dict[str, float] = {
    "sql": 0.4,
    "spark": 0.4,
    "airflow": 0.35,
    "cloud": 0.45,
    "docker": 0.4,
    "kubernetes": 0.4,
    "pandas": 0.35,
    "numpy": 0.35,
    "feature engineering": 0.5,
    "data pipelines": 0.4,
    "statistics": 0.45,
    "mlflow": 0.45,
    "kubeflow": 0.4,
    "weights & biases": 0.4,
    "vector database": 0.55,
    "onnx": 0.4,
    "cuda": 0.45,
    "distributed training": 0.55,
    "data engineering": 0.4,
    "kafka": 0.3,
    "etl": 0.3,
}

# --- Title relevance ---------------------------------------------------------
# Longest / most specific phrases first; scan stops at the best match.
# Titles that match nothing here score `TITLE_FLOOR` (near-zero) — this is what
# keeps keyword-stuffing "Accountant with 8 AI skills" honeypots out of the top.
TITLE_WEIGHTS: List[tuple] = [
    ("machine learning engineer", 1.0),
    ("ml engineer", 1.0),
    ("ai engineer", 1.0),
    ("applied scientist", 1.0),
    ("nlp engineer", 1.0),
    ("computer vision engineer", 1.0),
    ("deep learning", 0.95),
    ("research engineer", 0.9),
    ("mlops", 0.9),
    ("applied ml", 0.9),
    ("machine learning", 0.9),
    ("ai/ml", 0.9),
    ("data scientist", 0.8),
    ("research scientist", 0.8),
    ("ml researcher", 0.8),
    ("ai researcher", 0.75),
    ("data engineer", 0.55),
    ("software engineer", 0.5),
    ("backend engineer", 0.5),
    ("analytics engineer", 0.45),
    ("platform engineer", 0.45),
    ("full stack", 0.4),
    ("data analyst", 0.3),
    ("business analyst", 0.2),
    ("product manager", 0.2),
]
TITLE_FLOOR = 0.05  # unrelated titles (accountant, civil engineer, ...) land here


@dataclass
class RoleModel:
    title: str = "AI/ML Engineer"
    seniority: str = "senior"          # target band
    ideal_years: tuple = (4.0, 9.0)    # sweet spot for years of experience
    acceptable_years: tuple = (2.0, 14.0)
    core_skills: Dict[str, float] = field(default_factory=lambda: dict(CORE_SKILLS))
    support_skills: Dict[str, float] = field(default_factory=lambda: dict(SUPPORT_SKILLS))
    keywords: List[str] = field(default_factory=list)
    jd_text: str = ""

    def all_skill_weights(self) -> Dict[str, float]:
        merged = dict(self.support_skills)
        merged.update(self.core_skills)  # core overrides support on overlap
        return merged

    def query_text(self) -> str:
        """Text used for the semantic (tf-idf) channel."""
        parts = [self.title, self.title]  # title twice = mild emphasis
        parts += list(self.core_skills) * 2
        parts += list(self.support_skills)
        parts += self.keywords
        if self.jd_text:
            parts.append(self.jd_text)
        return " ".join(parts)


def canonical_skill(name: str) -> str:
    s = re.sub(r"\s+", " ", str(name).strip().lower())
    s = s.replace("_", " ")
    return SKILL_SYNONYMS.get(s, s)


def title_fit(title: str) -> float:
    """Relevance of a single job title to the role, in [0, 1]."""
    t = str(title).lower()
    for phrase, w in TITLE_WEIGHTS:
        if phrase in t:
            return w
    return TITLE_FLOOR


DEFAULT_JD = """\
AI/ML Engineer

We are hiring an AI/ML Engineer to design, build, and ship machine learning
systems in production. You will own models end to end: framing the problem,
building data and feature pipelines, training and evaluating models (classical
ML and deep learning), and deploying them reliably.

What the role needs
- Strong Python and solid machine learning / deep learning foundations.
- Hands-on experience with modern frameworks: PyTorch or TensorFlow, and the
  Hugging Face / transformers ecosystem.
- Practical NLP, LLM, and generative-AI experience: fine-tuning, RAG,
  transformers, embeddings and vector databases.
- Ability to take a model to production: model deployment, MLOps, containers,
  monitoring, and cloud (AWS/GCP/Azure).
- Comfort with the data stack that feeds models: SQL, Spark/Airflow pipelines,
  feature engineering.

Nice to have
- Distributed training, CUDA, ONNX, MLflow / Weights & Biases.
- Research or open-source contribution in ML.

We value engineers who have genuinely built and shipped ML — not resumes that
merely list the keywords. Depth, real project ownership, and evidence of impact
matter more than the length of a skills list.
"""


def load_role(jd_path: str | Path | None = None) -> RoleModel:
    """Build the role model, enriching keywords from the JD text file if present."""
    text = DEFAULT_JD
    if jd_path:
        p = Path(jd_path)
        if p.exists():
            try:
                loaded = p.read_text(encoding="utf-8").strip()
                if loaded:
                    text = loaded
            except OSError:
                pass
    role = RoleModel(jd_text=text)
    # Pull any known skills that literally appear in the JD into the keyword set
    # (helps the semantic channel and lets a swapped JD steer the model).
    low = text.lower()
    kws = [s for s in role.all_skill_weights() if s in low]
    # First non-empty line is the role title if it looks like one.
    first = text.strip().splitlines()[0].strip() if text.strip() else ""
    if first and len(first) < 60:
        role.title = first
    role.keywords = kws
    return role
