"""転置インデックスと TF-IDF スコアリング。"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Hashable

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """小文字化し、英数字のまとまりを1語として取り出す（Ruby版ステップ2と同じ規則）。

    >>> tokenize("TF-IDF gives...")
    ['tf', 'idf', 'gives']
    """
    return _TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class SearchResult:
    doc_id: Hashable
    score: float


class SearchIndex:
    """文書を追加し、AND 検索の結果を TF-IDF スコアの高い順に返すインデックス。

    - 転置インデックス: ``term -> {doc_id: 出現回数}``
    - TF: 文書内の出現回数 / 文書の語数
    - IDF: ``log((1 + N) / (1 + df)) + 1``（全文書に出る語でも 0 にならない平滑化版）
    - スコア: クエリの各語の TF * IDF の合計
    """

    def __init__(self) -> None:
        self._postings: dict[str, dict[Hashable, int]] = {}
        self._doc_lengths: dict[Hashable, int] = {}
        self._order: dict[Hashable, int] = {}  # 同点時に追加順で並べるため

    def __len__(self) -> int:
        return len(self._doc_lengths)

    def __contains__(self, doc_id: object) -> bool:
        return doc_id in self._doc_lengths

    def add(self, doc_id: Hashable, text: str) -> None:
        """文書を追加する。同じ ID を2回追加すると ValueError。"""
        if doc_id in self._doc_lengths:
            raise ValueError(f"document {doc_id!r} already exists")
        tokens = tokenize(text)
        self._doc_lengths[doc_id] = len(tokens)
        self._order[doc_id] = len(self._order)
        for term, count in Counter(tokens).items():
            self._postings.setdefault(term, {})[doc_id] = count

    def document_frequency(self, term: str) -> int:
        """語を含む文書の数（クエリ同様にトークナイズしてから数える）。"""
        terms = tokenize(term)
        if len(terms) != 1:
            return 0
        return len(self._postings.get(terms[0], {}))

    def idf(self, term: str) -> float:
        n = len(self._doc_lengths)
        df = self.document_frequency(term)
        return math.log((1 + n) / (1 + df)) + 1

    def search(self, query: str, limit: int | None = None) -> list[SearchResult]:
        """クエリの全語を含む文書を、スコアの高い順に返す（AND 検索）。"""
        terms = list(dict.fromkeys(tokenize(query)))  # 重複を除き順序は保つ
        if not terms:
            return []

        postings = [self._postings.get(t) for t in terms]
        if any(p is None for p in postings):
            return []

        # 件数の少ない posting から積集合をとる
        by_size = sorted(postings, key=len)
        candidates = set(by_size[0])
        for p in by_size[1:]:
            candidates &= p.keys()
            if not candidates:
                return []

        idfs = [self.idf(t) for t in terms]
        results = []
        for doc_id in candidates:
            length = self._doc_lengths[doc_id]
            score = sum(p[doc_id] / length * w for p, w in zip(postings, idfs))
            results.append(SearchResult(doc_id, score))

        results.sort(key=lambda r: (-r.score, self._order[r.doc_id]))
        return results if limit is None else results[:limit]
