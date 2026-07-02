"""Pure-Python TF-IDF + cosine similarity for the semantic channel.

No numpy / scikit-learn required. Unigrams + bigrams capture skill phrases like
"machine learning" or "computer vision". This is deterministic and fast enough
for tens of thousands of profiles well within the 5-minute CPU budget.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, List

_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#.&-]*")
# Very common words that add noise to profile/JD similarity.
_STOP = {
    "the", "and", "for", "with", "that", "this", "have", "has", "was", "were",
    "are", "our", "you", "your", "will", "who", "from", "into", "out", "not",
    "but", "all", "can", "his", "her", "their", "them", "they", "i'm", "i've",
    "a", "an", "of", "to", "in", "on", "at", "as", "is", "it", "by", "or", "we",
    "my", "me", "so", "up", "if", "be", "do", "am",
}


def tokenize(text: str) -> List[str]:
    raw = [t for t in _TOKEN.findall(str(text).lower())
           if (len(t) > 1 and t not in _STOP)]
    grams = list(raw)
    grams.extend(f"{raw[i]} {raw[i + 1]}" for i in range(len(raw) - 1))
    return grams


class Tfidf:
    """Fit idf on a document corpus; score arbitrary queries against it."""

    def __init__(self, corpus: List[str]):
        self.docs_tokens = [tokenize(d) for d in corpus]
        n = len(self.docs_tokens)
        df: Counter = Counter()
        for toks in self.docs_tokens:
            for term in set(toks):
                df[term] += 1
        self.n = n
        self.idf: Dict[str, float] = {
            t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()
        }
        self._default_idf = math.log((n + 1) / 1) + 1.0
        self.doc_vecs = [self._vectorize(toks) for toks in self.docs_tokens]
        self.doc_norms = [math.sqrt(sum(v * v for v in vec.values())) or 1.0
                          for vec in self.doc_vecs]

    def _idf(self, term: str) -> float:
        return self.idf.get(term, self._default_idf)

    def _vectorize(self, tokens: List[str]) -> Dict[str, float]:
        counts = Counter(tokens)
        return {t: (1.0 + math.log(c)) * self._idf(t) for t, c in counts.items()}

    def query_scores(self, query: str) -> List[float]:
        q_vec = self._vectorize(tokenize(query))
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
        scores: List[float] = []
        for vec, norm in zip(self.doc_vecs, self.doc_norms):
            # iterate the smaller vector for the dot product
            if len(q_vec) < len(vec):
                dot = sum(w * vec.get(t, 0.0) for t, w in q_vec.items())
            else:
                dot = sum(w * q_vec.get(t, 0.0) for t, w in vec.items())
            scores.append(dot / (q_norm * norm))
        return scores
