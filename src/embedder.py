import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed(texts, is_query=False):
    model = get_model()
    if is_query:
        texts = [QUERY_PREFIX + t for t in texts]
    vectors = model.encode(texts, normalize_embeddings=True)
    return np.array(vectors)


def embed_one(text, is_query=False):
    return embed([text], is_query=is_query)[0]


def cosine(a, b):
    return float(np.dot(a, b))


class Index:
    def __init__(self, chunks):
        self.chunks = chunks
        self.vectors = embed(chunks) if chunks else np.zeros((0, 384))

    def search(self, query, top_k=4):
        if len(self.chunks) == 0:
            return []
        q = embed_one(query, is_query=True)
        scores = self.vectors @ q
        order = np.argsort(scores)[::-1][:top_k]
        return [(self.chunks[i], float(scores[i])) for i in order]
