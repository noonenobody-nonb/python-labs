"""Тести перевірки даних і правила варіанта 6 (integrityImpact = HIGH, поріг 7.0)."""

from typing import Any

import pytest
from labs.lab04 import analysis

CVE = "CVE-2099-10001"
VARIANT = 6


def decide(payload: dict[str, Any]) -> dict[str, Any]:
    """Проганяє відповідь через обидві функції аналізу"""
    record = analysis.extract_record(payload, CVE)
    return analysis.build_report(record, CVE, VARIANT)


def cve_of(payload: dict[str, Any]) -> dict[str, Any]:
    return payload["vulnerabilities"][0]["cve"]


def cvss_data_of(payload: dict[str, Any]) -> dict[str, Any]:
    return cve_of(payload)["metrics"]["cvssMetricV31"][0]["cvssData"]


# Поріг і ознака варіанта


@pytest.mark.parametrize(
    ("score", "expected"), [(6.9, "other"), (7.0, "review"), (9.8, "review")]
)
def test_threshold_with_high_integrity(
    sample_payload: dict[str, Any], score: float, expected: str
) -> None:
    cvss_data_of(sample_payload)["baseScore"] = score
    assert decide(sample_payload)["decision"] == expected


def test_high_score_with_other_integrity(sample_payload: dict[str, Any]) -> None:
    cvss_data_of(sample_payload)["integrityImpact"] = "LOW"
    report = decide(sample_payload)
    assert report["observed"] == "LOW"
    assert report["decision"] == "other"


# Стани not_found, rejected, insufficient_data


def test_not_found(sample_payload: dict[str, Any]) -> None:
    sample_payload["vulnerabilities"] = []
    report = decide(sample_payload)
    assert report["decision"] == "not_found"
    assert report["score"] is None


def test_rejected(sample_payload: dict[str, Any]) -> None:
    cve_of(sample_payload)["vulnStatus"] = "Rejected"
    report = decide(sample_payload)
    assert report["decision"] == "rejected"
    assert report["score"] is None
    assert report["observed"] is None


def test_missing_score_is_insufficient_data(sample_payload: dict[str, Any]) -> None:
    cve_of(sample_payload)["metrics"]["cvssMetricV31"] = []
    assert decide(sample_payload)["decision"] == "insufficient_data"


def test_missing_field_is_insufficient_data(sample_payload: dict[str, Any]) -> None:
    del cvss_data_of(sample_payload)["integrityImpact"]
    report = decide(sample_payload)
    assert report["decision"] == "insufficient_data"
    assert report["observed"] is None


@pytest.mark.parametrize("value", [None, "MEDIUM"])
def test_invalid_field_raises(sample_payload: dict[str, Any], value: Any) -> None:
    cvss_data_of(sample_payload)["integrityImpact"] = value
    with pytest.raises(ValueError):
        decide(sample_payload)


# Вибір оцінки


def metric(kind: str, source: str, integrity: str) -> dict[str, Any]:
    return {
        "source": source,
        "type": kind,
        "cvssData": {"baseScore": 9.0, "integrityImpact": integrity},
    }


def test_primary_has_priority(sample_payload: dict[str, Any]) -> None:
    cve_of(sample_payload)["metrics"]["cvssMetricV31"] = [
        metric("Secondary", "secondary@example.invalid", "LOW"),
        metric("Primary", "primary@example.invalid", "HIGH"),
    ]
    report = decide(sample_payload)
    assert report["score_source"] == "primary@example.invalid"
    assert report["decision"] == "review"


def test_first_metric_without_primary(sample_payload: dict[str, Any]) -> None:
    cve_of(sample_payload)["metrics"]["cvssMetricV31"] = [
        metric("Secondary", "first@example.invalid", "LOW"),
        metric("Secondary", "second@example.invalid", "HIGH"),
    ]
    report = decide(sample_payload)
    assert report["score_source"] == "first@example.invalid"
    assert report["decision"] == "other"
