# tiny_search (Python版)

標準ライブラリだけで書いた小さな全文検索ライブラリです。Ruby版のステップ5〜6（転置インデックス、TF-IDF）を先取りした実装です。

- 転置インデックス（`語 -> {文書ID: 出現回数}`）
- 文書の追加（`add`）
- AND検索（クエリの語をすべて含む文書だけを返す）
- TF-IDF のスコアが高い順に並べた結果

## 必要なもの

- Python 3.9 以上（依存ライブラリなし）
- テスト実行には `pytest`

## 使い方

```python
from tiny_search import SearchIndex

index = SearchIndex()
index.add(1, "Building a small search engine in Ruby")
index.add(2, "An inverted index maps each term to documents")
index.add(3, "Search engines rank documents with TF-IDF and search scores")

for r in index.search("search"):
    print(r.doc_id, round(r.score, 3))
# 3 0.258
# 1 0.184

index.search("search ruby")         # AND検索 → 文書1だけ
index.search("search", limit=1)     # 上位1件だけ
index.search("java")                # 当たりなし → []
```

`search()` は `SearchResult(doc_id, score)` のリストを返します。同点の場合は追加した順です。

### docs.json で試す

```python
import json
from tiny_search import SearchIndex

docs = json.load(open("../docs.json"))
index = SearchIndex()
for doc_id, doc in docs.items():
    index.add(doc_id, f"{doc['title']} {doc['body']}")
print(index.search("inverted index"))
```

## 仕様

| 項目 | 内容 |
|---|---|
| トークナイズ | 小文字化して `[a-z0-9]+` を1語とする（Ruby版ステップ2と同じ。日本語は未対応） |
| TF | 文書内の出現回数 ÷ 文書の語数 |
| IDF | `log((1 + N) / (1 + df)) + 1`（N=文書数、df=その語を含む文書数）。全文書に出る語でも0にならない |
| スコア | クエリの各語の TF × IDF の合計（重複した語は1回と数える） |
| 文書ID | ハッシュ可能な任意の値。同じIDを2回 `add` すると `ValueError` |

## テスト

```sh
cd python
python -m pytest
```
