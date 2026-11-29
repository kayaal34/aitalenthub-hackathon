"""Индекс проработанности и статистика: арифметика штрафов и границы."""

from __future__ import annotations

from tz_reviewer.models import Finding, Severity, TemplateCoverageItem
from tz_reviewer.scoring import (
    MISSING_SECTION_WEIGHT,
    SEVERITY_WEIGHT,
    build_stats,
    compose_fallback_summary,
    score_document,
)


def finding(severity: Severity, **kwargs) -> Finding:
    return Finding(severity=severity, issue=kwargs.pop("issue", "что-то неясно"), **kwargs)


def coverage(present: int, missing: int) -> list[TemplateCoverageItem]:
    items = [TemplateCoverageItem(section=f"Раздел {i}", present=True) for i in range(present)]
    items += [TemplateCoverageItem(section=f"Нет {i}", present=False) for i in range(missing)]
    return items


def test_clean_document_scores_100():
    score, verdict = score_document([], coverage(5, 0))
    assert score == 100
    assert "Замечаний не найдено" in verdict


def test_penalties_follow_severity_and_missing_sections():
    findings = [finding(Severity.major), finding(Severity.minor)]
    score, _ = score_document(findings, coverage(3, 2))
    expected = 100 - SEVERITY_WEIGHT[Severity.major] - SEVERITY_WEIGHT[Severity.minor] - 2 * MISSING_SECTION_WEIGHT
    assert score == expected


def test_score_never_goes_below_zero():
    findings = [finding(Severity.blocker) for _ in range(10)]
    score, verdict = score_document(findings, coverage(0, 10))
    assert score == 0
    assert "блокирующие" in verdict


def test_blocker_count_changes_the_verdict():
    _, few = score_document([finding(Severity.blocker)] * 2, coverage(5, 0))
    _, many = score_document([finding(Severity.blocker)] * 3, coverage(5, 0))
    assert "(2)" in few
    assert "(3)" in many and "Много замечаний" in many


def test_a_blocker_is_never_called_minor_even_with_a_high_score():
    # один блокер даёт 78 баллов, но вердикт не должен звучать как «в основном точечные»
    score, verdict = score_document([finding(Severity.blocker)], coverage(5, 0))
    assert score == 78
    assert "блокирующие" in verdict


def test_stats_count_by_severity_category_and_source():
    findings = [
        finding(Severity.major, category="data", category_title="Данные", source="rule"),
        finding(Severity.major, category="data", category_title="Данные"),
        finding(Severity.minor, category="naming"),
    ]
    stats = build_stats(findings, coverage(2, 1))
    assert stats["total"] == 3
    assert stats["by_severity"] == {"blocker": 0, "major": 2, "minor": 1}
    assert stats["by_category"] == {"Данные": 2, "naming": 1}
    assert stats["by_source"] == {"llm": 2, "rule": 1}
    assert stats["sections_expected"] == 3
    assert stats["sections_missing"] == ["Нет 0"]


def test_fallback_summary_mentions_llm_failure_and_trims_missing_list():
    text = compose_fallback_summary(
        "ТЗ", "итог", 50, [finding(Severity.blocker, issue="Нет типа поля.")], coverage(1, 8), "нет ключа"
    )
    assert "LLM-анализ не выполнен (нет ключа)" in text
    assert "…" in text
    assert "Нет типа поля;" not in text and "Нет типа поля." in text
    assert "решение о готовности документа принимает аналитик" in text
