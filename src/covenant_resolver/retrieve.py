from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from .schemas import Chunk

TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


class HybridIndex:
    """BM25 plus TF IDF cosine with reciprocal rank fusion.

    Keyword search protects exact covenant names, borrower aliases, and
    dates. TF IDF cosine catches paraphrased wording. The index runs fully
    offline with the standard library, so benchmark numbers reproduce on
    any machine with no downloads and no API key.
    """

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.tokens = [tokenize(chunk.text) for chunk in chunks]
        self.counters = [Counter(tokens) for tokens in self.tokens]
        self.lengths = [len(tokens) for tokens in self.tokens]
        self.average_length = sum(self.lengths) / max(len(self.lengths), 1)
        document_frequency: Counter = Counter()
        for counter in self.counters:
            document_frequency.update(counter.keys())
        total = max(len(chunks), 1)
        self.idf = {
            term: math.log(1 + (total - count + 0.5) / (count + 0.5))
            for term, count in document_frequency.items()
        }
        self.vectors = [self._tfidf(counter) for counter in self.counters]
        self.norms = [
            math.sqrt(sum(value * value for value in vector.values())) or 1.0
            for vector in self.vectors
        ]

    def _tfidf(self, counter: Counter) -> dict[str, float]:
        return {
            term: (1 + math.log(count)) * self.idf.get(term, 0.0)
            for term, count in counter.items()
        }

    def bm25_scores(self, query: str) -> list[float]:
        terms = tokenize(query)
        scores = [0.0] * len(self.chunks)
        k1, b = 1.5, 0.75
        for index, counter in enumerate(self.counters):
            length = self.lengths[index]
            for term in terms:
                frequency = counter.get(term, 0)
                if not frequency:
                    continue
                denominator = frequency + k1 * (1 - b + b * length / self.average_length)
                scores[index] += self.idf.get(term, 0.0) * frequency * (k1 + 1) / denominator
        return scores

    def tfidf_scores(self, query: str) -> list[float]:
        query_vector = self._tfidf(Counter(tokenize(query)))
        query_norm = math.sqrt(sum(value * value for value in query_vector.values())) or 1.0
        scores = []
        for vector, norm in zip(self.vectors, self.norms):
            dot = sum(value * vector.get(term, 0.0) for term, value in query_vector.items())
            scores.append(dot / (query_norm * norm))
        return scores

    @staticmethod
    def _ranked(scores: list[float], limit: int) -> list[int]:
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [index for index in order[:limit] if scores[index] > 0]

    def search(self, query: str, limit: int = 10, method: str = "hybrid") -> list[tuple[Chunk, float]]:
        pool = max(limit * 4, 20)
        if method == "bm25":
            ranked = self._ranked(self.bm25_scores(query), limit)
            scores = self.bm25_scores(query)
            return [(self.chunks[i], scores[i]) for i in ranked]
        if method == "tfidf":
            ranked = self._ranked(self.tfidf_scores(query), limit)
            scores = self.tfidf_scores(query)
            return [(self.chunks[i], scores[i]) for i in ranked]
        fused: dict[int, float] = defaultdict(float)
        for ranking in [
            self._ranked(self.bm25_scores(query), pool),
            self._ranked(self.tfidf_scores(query), pool),
        ]:
            for rank, index in enumerate(ranking):
                fused[index] += 1.0 / (60 + rank + 1)
        ranked = sorted(fused, key=lambda i: fused[i], reverse=True)[:limit]
        return [(self.chunks[i], fused[i]) for i in ranked]
