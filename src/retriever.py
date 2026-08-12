import re
from rank_bm25 import BM25Okapi
from . import embedder


def tokenize(text):
    return re.findall(r"[a-z0-9+#./-]+", text.lower())


class HybridRetriever:
    def __init__(self, chunks):
        self.chunks = chunks
        self.dense = embedder.Index(chunks)
        self.bm25 = BM25Okapi([tokenize(c) for c in chunks]) if chunks else None

    def _rank(self, scores):
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return {idx: rank for rank, idx in enumerate(order)}

    def search(self, query, top_k=4, k=60):
        if not self.chunks:
            return []

        q_vec = embedder.embed_one(query, is_query=True)
        dense_scores = self.dense.vectors @ q_vec
        dense_rank = self._rank(dense_scores)

        bm25_scores = self.bm25.get_scores(tokenize(query))
        bm25_rank = self._rank(bm25_scores)

        fused = {}
        for i in range(len(self.chunks)):
            fused[i] = 1.0 / (k + dense_rank[i]) + 1.0 / (k + bm25_rank[i])

        best = sorted(fused, key=lambda i: fused[i], reverse=True)[:top_k]
        return [(self.chunks[i], round(fused[i], 5)) for i in best]
