from types import SimpleNamespace

from br_law_assistant.adapters.gemini_generator import GeminiGenerator


class FakeModels:
    def __init__(self, failures=0):
        self.calls, self.failures = [], failures

    def generate_content(self, *, model, contents, config):
        if self.failures:
            self.failures -= 1
            err = Exception("429")
            err.code = 429
            raise err
        self.calls.append((model, contents, config.system_instruction, config.temperature))
        return SimpleNamespace(text="resposta [lgpd:art-7]")


def test_generates_deterministically_with_system_instruction():
    models = FakeModels()
    gen = GeminiGenerator(SimpleNamespace(models=models), model="m")
    assert gen.generate("regras", "pergunta") == "resposta [lgpd:art-7]"
    assert models.calls == [("m", "pergunta", "regras", 0.0)]


def test_retries_rate_limits():
    waits = []
    gen = GeminiGenerator(SimpleNamespace(models=FakeModels(failures=1)), model="m", sleep=waits.append)
    assert gen.generate("s", "p") == "resposta [lgpd:art-7]"
    assert waits == [15]
