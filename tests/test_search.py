import numpy as np

from passenger_rights.evaluate import score
from passenger_rights.questions import Question, load_questions
from passenger_rights.rules import Piece, load_pieces
from passenger_rights.search import Search, combine

PIECES = [
    Piece("1.1", "Bags", "url", "A lost bag is paid for."),
    Piece("1.2", "Animals", "url", "A guide dog may fly."),
    Piece("1.3", "Delays", "url", "A late flight is refunded."),
]


class StubEmbedder:
    """Places texts by whether they mention a dog or a refund."""

    def vector(self, text):
        return np.array([float("dog" in text), float("refund" in text)])

    def embed(self, documents):
        return [self.vector(text) for text in documents]

    def query_embed(self, query):
        return [self.vector(query)]


class StubReranker:
    """Prefers texts about bags."""

    def rerank(self, query, documents):
        return [float("bag" in text) for text in documents]


SEARCH = Search(PIECES, StubEmbedder(), StubReranker())


def test_keyword_finds_shared_words():
    assert SEARCH.keyword("my bag is lost")[0] == 0


def test_meaning_uses_the_vectors():
    assert SEARCH.meaning("can my dog come")[0] == 1


def test_combining_rewards_agreement():
    assert combine([[0, 1, 2], [1, 2, 0]]) == [1, 0, 2]


def test_reranking_reorders_every_piece():
    ranking = SEARCH.reranked("is there a refund")
    assert ranking[0] == 0
    assert sorted(ranking) == [0, 1, 2]


def test_rephrasing_adds_to_the_search():
    assert SEARCH.combined("suitcase")[0] == 0
    assert SEARCH.combined("suitcase dog")[0] == 1
    assert sorted(SEARCH.reranked("suitcase", ["dog"])) == [0, 1, 2]


def test_both_needs_must_be_found():
    filler = [Piece("9.9", "Other", "url", "Nothing here.")] * 5
    both = Question("Q", "tuning", "?", [{"1.1": "lost bag"}, {"1.3": "refunded"}])
    found = score(both, PIECES + filler)
    assert (found.section_found, found.proof_found) == (True, True)
    assert found.reciprocal_rank == (1 + 1 / 3) / 2
    missed = score(both, PIECES[:1] + filler + PIECES[1:])
    assert not missed.section_found


def test_the_right_section_without_the_proof_is_not_enough():
    other_half = Piece("1.1", "Bags", "url", "Definitions.")
    filler = [Piece("9.9", "Other", "url", "Nothing here.")] * 5
    question = Question("Q", "tuning", "?", [{"1.1": "lost bag"}])
    result = score(question, [other_half, *filler, *PIECES])
    assert (result.section_found, result.proof_found) == (True, False)


def test_every_proof_sits_inside_one_piece():
    pieces = load_pieces()
    for question in load_questions():
        for need in question.needs:
            for section, quote in need.items():
                assert any(p.section == section and quote in p.text for p in pieces)


def test_every_wording_counts_when_reranking():
    class SharedWords:
        def rerank(self, query, documents):
            return [float(query in text) for text in documents]

    search = Search(PIECES, StubEmbedder(), SharedWords())
    assert search.reranked("dog")[0] == 1
    assert search.reranked("dog", ["refunded", "refunded"])[0] == 2
