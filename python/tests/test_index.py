import json
import math
from pathlib import Path

import pytest

from tiny_search import SearchIndex, SearchResult, tokenize

DOCS_JSON = Path(__file__).resolve().parents[2] / "docs.json"


def ids(results):
    return [r.doc_id for r in results]


@pytest.fixture
def index():
    idx = SearchIndex()
    idx.add(1, "ruby search engine")
    idx.add(2, "python search search engine")
    idx.add(3, "ruby gems")
    return idx


def test_tokenize_lowercases_and_splits_on_non_alnum():
    assert tokenize("TF-IDF gives Ruby 3.3!") == ["tf", "idf", "gives", "ruby", "3", "3"]
    assert tokenize("") == []


def test_add_and_len(index):
    assert len(index) == 3
    assert 1 in index and 4 not in index


def test_add_duplicate_id_raises(index):
    with pytest.raises(ValueError):
        index.add(1, "again")


def test_single_term_search(index):
    assert set(ids(index.search("ruby"))) == {1, 3}


def test_and_search_requires_all_terms(index):
    assert ids(index.search("ruby engine")) == [1]
    assert ids(index.search("ruby python")) == []


def test_unknown_term_and_empty_query(index):
    assert index.search("java") == []
    assert index.search("") == []
    assert index.search("!!!") == []


def test_query_is_case_insensitive(index):
    assert set(ids(index.search("RUBY"))) == {1, 3}


def test_word_boundary_not_substring():
    idx = SearchIndex()
    idx.add("a", "indexing documents")
    idx.add("b", "an index")
    assert ids(idx.search("index")) == ["b"]


def test_results_sorted_by_tf(index):
    # "search" は文書2で 2/4、文書1で 1/3 → 文書2が上
    assert ids(index.search("search")) == [2, 1]


def test_rare_term_scores_higher_via_idf():
    idx = SearchIndex()
    idx.add("common", "apple apple")
    idx.add("rare", "apple kiwi")
    idx.add("other", "apple banana")
    # 両方 TF は 1/2 だが、kiwi は1文書にしか出ないので IDF が大きい
    assert idx.idf("kiwi") > idx.idf("apple")
    assert ids(idx.search("apple")) == ["common", "rare", "other"]


def test_score_value(index):
    n, df = 3, 2
    expected = (1 / 3) * (math.log((1 + n) / (1 + df)) + 1)
    [r] = [r for r in index.search("ruby") if r.doc_id == 1]
    assert r.score == pytest.approx(expected)


def test_ties_keep_insertion_order():
    idx = SearchIndex()
    for i in [5, 3, 9]:
        idx.add(i, "same text")
    assert ids(idx.search("same")) == [5, 3, 9]


def test_limit(index):
    assert ids(index.search("search", limit=1)) == [2]
    assert index.search("search", limit=0) == []


def test_duplicate_query_terms_counted_once(index):
    assert index.search("ruby ruby") == index.search("ruby")


def test_result_type(index):
    assert all(isinstance(r, SearchResult) for r in index.search("ruby"))


def test_document_frequency(index):
    assert index.document_frequency("search") == 2
    assert index.document_frequency("SEARCH") == 2
    assert index.document_frequency("missing") == 0


@pytest.mark.skipif(not DOCS_JSON.exists(), reason="docs.json not found")
def test_matches_ruby_step2_on_docs_json():
    """Ruby版ステップ2（全文スキャン+AND）と同じ文書集合が返ること。"""
    docs = json.loads(DOCS_JSON.read_text())
    idx = SearchIndex()
    for doc_id, doc in docs.items():
        idx.add(doc_id, f"{doc['title']} {doc['body']}")

    def scan(query):
        terms = tokenize(query)
        return {
            i for i, d in docs.items()
            if terms and all(t in tokenize(f"{d['title']} {d['body']}") for t in terms)
        }

    for q in ["ruby", "index", "is", "search engine", "tf-idf", "ruby gem", "nothing"]:
        assert set(ids(idx.search(q))) == scan(q), q
