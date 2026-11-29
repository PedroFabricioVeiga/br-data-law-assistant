from types import SimpleNamespace

from br_law_assistant.adapters.gemini_embedder import GeminiEmbedder


class FakeModels:
    def __init__(self):
        self.calls = []

    def embed_content(self, *, model, contents, config):
        self.calls.append((model, list(contents), config.task_type, config.output_dimensionality))
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[float(len(c))] * 3) for c in contents])


def make(batch_size=2):
    models = FakeModels()
    embedder = GeminiEmbedder(SimpleNamespace(models=models), model="m", dimensions=3, batch_size=batch_size)
    return embedder, models


def test_embeds_documents_in_batches_keeping_order():
    embedder, models = make(batch_size=2)
    vectors = embedder.embed_documents(["a", "bb", "ccc"])
    assert vectors == [[1.0] * 3, [2.0] * 3, [3.0] * 3]
    assert [c[1] for c in models.calls] == [["a", "bb"], ["ccc"]]


def test_documents_and_queries_use_retrieval_task_types():
    embedder, models = make()
    embedder.embed_documents(["doc"])
    embedder.embed_query("question")
    assert [(c[2], c[3]) for c in models.calls] == [("RETRIEVAL_DOCUMENT", 3), ("RETRIEVAL_QUERY", 3)]


def test_query_returns_single_vector():
    embedder, _ = make()
    assert embedder.embed_query("abcd") == [4.0] * 3


class RateLimited(Exception):
    code = 429


class FlakyModels(FakeModels):
    def __init__(self, failures):
        super().__init__()
        self.failures = failures

    def embed_content(self, *, model, contents, config):
        if self.failures:
            self.failures -= 1
            raise RateLimited("429 RESOURCE_EXHAUSTED")
        return super().embed_content(model=model, contents=contents, config=config)


def test_retries_rate_limited_batches_with_growing_waits():
    models, waits = FlakyModels(failures=2), []
    embedder = GeminiEmbedder(SimpleNamespace(models=models), model="m", dimensions=3, sleep=waits.append)
    assert embedder.embed_documents(["ab"]) == [[2.0] * 3]
    assert waits == [15, 30]


def test_gives_up_after_max_retries():
    models = FlakyModels(failures=10)
    embedder = GeminiEmbedder(SimpleNamespace(models=models), model="m", dimensions=3, sleep=lambda s: None, max_retries=3)
    try:
        embedder.embed_query("x")
    except RateLimited:
        return
    raise AssertionError("expected the rate-limit error to propagate")


def test_other_errors_are_not_retried():
    class Boom(Exception):
        code = 400

    class BadModels:
        calls = 0

        def embed_content(self, **kwargs):
            BadModels.calls += 1
            raise Boom("bad request")

    embedder = GeminiEmbedder(SimpleNamespace(models=BadModels()), model="m", dimensions=3, sleep=lambda s: None)
    try:
        embedder.embed_query("x")
    except Boom:
        assert BadModels.calls == 1
        return
    raise AssertionError("expected Boom")
