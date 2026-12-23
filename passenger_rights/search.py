"""Four ways to find the pieces of the rules that answer a question."""

import hashlib
import re
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Protocol

import numpy as np
from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
from rank_bm25 import BM25Okapi

from passenger_rights.rules import Definition, Piece, load_definitions, load_pieces

CACHE = Path(__file__).parents[1] / ".cache"
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
RERANKING_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
RERANK_DEPTH = 20
# The usual constant for combining rankings: it stops first place from dominating.
RANK_OFFSET = 60


class Embedder(Protocol):
    def embed(self, documents: list[str]) -> Iterable[np.ndarray]: ...
    def query_embed(self, query: str) -> Iterable[np.ndarray]: ...


class Reranker(Protocol):
    def rerank(self, query: str, documents: list[str]) -> Iterable[float]: ...


def words(text: str) -> list[str]:
    """Return a text's words in lower case."""
    return re.findall(r"[a-z0-9]+", text.lower())


def combine(rankings: list[list[int]]) -> list[int]:
    """Merge rankings: a piece scores more the higher it is in each one."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, index in enumerate(ranking, 1):
            scores[index] = scores.get(index, 0) + 1 / (RANK_OFFSET + rank)
    return sorted(scores, key=lambda index: -scores[index])


class Search:
    """Every approach returns the positions of all pieces, best first."""

    def __init__(
        self,
        pieces: list[Piece],
        embedder: Embedder,
        reranker: Reranker,
        definitions: Iterable[Definition] = (),
    ):
        self.pieces = pieces
        self.definitions = list(definitions)
        self.texts = [f"{piece.title} {piece.text}" for piece in pieces]
        self.embedder = embedder
        self.reranker = reranker
        self.bm25 = BM25Okapi([words(text) for text in self.texts])
        self.vectors = np.array(list(embedder.embed(self.texts)))

    def keyword(self, question: str) -> list[int]:
        """Rank by shared words, with rare words counting for more."""
        scores = self.bm25.get_scores(words(question))
        return np.argsort(-scores, kind="stable").tolist()

    def meaning(self, question: str) -> list[int]:
        """Rank by how close the meaning is."""
        vector = next(iter(self.embedder.query_embed(question)))
        return np.argsort(-(self.vectors @ vector), kind="stable").tolist()

    def combined(self, question: str) -> list[int]:
        """Merge the keyword and meaning rankings."""
        return combine([self.keyword(question), self.meaning(question)])

    def reranked(self, question: str, rewordings: Sequence[str] = ()) -> list[int]:
        """Reread the best combined results next to the question, and reorder them.

        Each rewording adds a search, and scores every result as the question does.
        The average decides, so one poor rewording can't lead the search astray.
        """
        queries = [question, *rewordings]
        ranking = combine([self.combined(query) for query in queries])
        top, rest = ranking[:RERANK_DEPTH], ranking[RERANK_DEPTH:]
        texts = [self.texts[index] for index in top]
        scores = np.mean(
            [list(self.reranker.rerank(query, texts)) for query in queries], axis=0
        )
        return [top[position] for position in np.argsort(-scores, kind="stable")] + rest


class CachedEmbedder:
    """Embeds the rules once and keeps the result on disk."""

    def __init__(self, model: TextEmbedding):
        self.model = model

    def embed(self, documents: list[str]) -> np.ndarray:
        key = hashlib.sha256("\n".join([EMBEDDING_MODEL, *documents]).encode())
        path = CACHE / f"{key.hexdigest()[:16]}.npy"
        if not path.exists():
            CACHE.mkdir(exist_ok=True)
            np.save(path, np.array(list(self.model.embed(documents))))
        return np.load(path)

    def query_embed(self, query: str) -> Iterable[np.ndarray]:
        return self.model.query_embed(query)


def load_search() -> Search:
    """Set up search over the rules with the real models."""
    models = str(CACHE / "models")
    return Search(
        load_pieces(),
        CachedEmbedder(TextEmbedding(EMBEDDING_MODEL, cache_dir=models)),
        TextCrossEncoder(RERANKING_MODEL, cache_dir=models),
        load_definitions(),
    )
