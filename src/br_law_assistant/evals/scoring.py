"""Pure scoring for the eval set. No I/O, so it is unit-tested."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CaseResult:
    question: str
    answerable: bool
    expected: list[str]
    retrieved: list[str]
    cited: list[str]
    refused: bool

    @property
    def retrieval_hit(self) -> bool:
        return any(ref in self.retrieved for ref in self.expected)

    @property
    def correct(self) -> bool:
        if not self.answerable:
            return self.refused
        return not self.refused and any(ref in self.cited for ref in self.expected)


def _rate(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def summarize(results: list[CaseResult]) -> dict:
    inside = [r for r in results if r.answerable]
    outside = [r for r in results if not r.answerable]
    return {
        "answerable": len(inside),
        "out_of_scope": len(outside),
        "retrieval_hit_rate": _rate(sum(r.retrieval_hit for r in inside), len(inside)),
        "answer_accuracy": _rate(sum(r.correct for r in inside), len(inside)),
        "false_refusal_rate": _rate(sum(r.refused for r in inside), len(inside)),
        "out_of_scope_refusal_rate": _rate(sum(r.refused for r in outside), len(outside)),
    }
