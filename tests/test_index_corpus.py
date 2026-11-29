import json

from br_law_assistant.domain.models import Article
from br_law_assistant.ingestion.index_corpus import index, load_articles


class FakeEmbedder:
    def embed_documents(self, texts):
        return [[float(i)] for i, _ in enumerate(texts)]


class FakeStore:
    def __init__(self):
        self.items = []

    def upsert(self, items):
        self.items.extend(items)


def test_load_and_index_pairs_each_article_with_its_vector(tmp_path):
    path = tmp_path / "articles.jsonl"
    rows = [
        {"law_id": "lgpd", "number": "1", "text": "a", "source_url": "u#art1"},
        {"law_id": "lai", "number": "2", "text": "b", "source_url": "v#art2"},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    store = FakeStore()
    assert index(load_articles(path), FakeEmbedder(), store) == 2
    assert [(a.ref, v) for a, v in store.items] == [("lgpd:art-1", [0.0]), ("lai:art-2", [1.0])]
