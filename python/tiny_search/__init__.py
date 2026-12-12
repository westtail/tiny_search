"""tiny_search: 標準ライブラリだけで書いた小さな全文検索ライブラリ。"""

from .index import SearchIndex, SearchResult, tokenize

__all__ = ["SearchIndex", "SearchResult", "tokenize"]
