from br_law_assistant.evals.scoring import CaseResult, summarize


def case(answerable, expected, retrieved, cited, refused):
    return CaseResult("q", answerable, expected, retrieved, cited, refused)


def test_summary_counts_each_metric():
    results = [
        case(True, ["lgpd:art-7"], ["lgpd:art-7", "lgpd:art-11"], ["lgpd:art-7"], False),  # hit + correct
        case(True, ["lai:art-11"], ["lai:art-12"], ["lai:art-12"], False),  # miss + wrong citation
        case(True, ["lgpd:art-18"], ["lgpd:art-18"], [], True),  # hit but refused
        case(False, [], [], [], True),  # correct refusal
        case(False, [], ["lai:art-45"], ["lai:art-45"], False),  # answered out of scope
    ]
    s = summarize(results)
    assert s["answerable"] == 3 and s["out_of_scope"] == 2
    assert s["retrieval_hit_rate"] == 2 / 3
    assert s["answer_accuracy"] == 1 / 3
    assert s["false_refusal_rate"] == 1 / 3
    assert s["out_of_scope_refusal_rate"] == 1 / 2


def test_case_is_correct_when_any_expected_article_is_cited():
    assert case(True, ["lgpd:art-41", "lgpd:art-5"], ["lgpd:art-5"], ["lgpd:art-5"], False).correct
    assert not case(True, ["lgpd:art-41"], ["lgpd:art-5"], ["lgpd:art-5"], False).correct
    assert case(False, [], [], [], True).correct
