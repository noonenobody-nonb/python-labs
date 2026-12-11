import math
from typing import Any

ALLOWED_VALUES: dict[str, frozenset[str]] = {
    "attackVector": frozenset({"NETWORK", "ADJACENT_NETWORK", "LOCAL", "PHYSICAL"}),
    "attackComplexity": frozenset({"LOW", "HIGH"}),
    "privilegesRequired": frozenset({"NONE", "LOW", "HIGH"}),
    "userInteraction": frozenset({"NONE", "REQUIRED"}),
    "scope": frozenset({"UNCHANGED", "CHANGED"}),
    "confidentialityImpact": frozenset({"NONE", "LOW", "HIGH"}),
    "integrityImpact": frozenset({"NONE", "LOW", "HIGH"}),
    "availabilityImpact": frozenset({"NONE", "LOW", "HIGH"}),
}

VARIANT_RULES: dict[int, tuple[float, str, str]] = {
    1: (7.0, "attackVector", "NETWORK"),
    2: (8.0, "attackComplexity", "LOW"),
    3: (7.0, "privilegesRequired", "NONE"),
    4: (8.0, "userInteraction", "NONE"),
    5: (7.0, "confidentialityImpact", "HIGH"),
    6: (7.0, "integrityImpact", "HIGH"),
    7: (7.0, "availabilityImpact", "HIGH"),
    8: (9.0, "scope", "CHANGED"),
    9: (5.0, "attackVector", "LOCAL"),
    10: (6.0, "privilegesRequired", "LOW"),
    11: (6.0, "userInteraction", "REQUIRED"),
    12: (6.0, "confidentialityImpact", "LOW"),
    13: (6.0, "integrityImpact", "LOW"),
    14: (6.0, "availabilityImpact", "LOW"),
    15: (8.0, "attackComplexity", "HIGH"),
}


def extract_record(payload: Any, cve_id: str) -> dict[str, Any] | None:
    """
    Response format:

        {
            "description": str | None,
            "vuln_status": str | None,
            "cvss": None | {
                "score": float,
                "source": str | None,
                "version": str | None,
                "vector": str | None,
                "data": dict,
            },
        }
    """
    # Primary checks
    if type(payload) is not dict:
        raise ValueError("Відповідь має бути JSON-об'єктом")
    vulnerabilities = payload.get("vulnerabilities")
    if type(vulnerabilities) is not list:
        raise ValueError("Поле 'vulnerabilities' має бути списком")
    if not vulnerabilities:
        return None
    if len(vulnerabilities) != 1:
        raise ValueError("Очікувався не більше ніж один запис")
    item = vulnerabilities[0]
    if type(item) is not dict or type(item.get("cve")) is not dict:
        raise ValueError("Запис має містити об'єкт 'cve'")
    cve = item["cve"]
    if cve.get("id") != cve_id:
        raise ValueError("Ідентифікатор запису не збігається із запитаним")

    # Status and description
    vuln_status = cve.get("vulnStatus")
    if "vulnStatus" in cve and (type(vuln_status) is not str or not vuln_status):
        raise ValueError("Поле 'vulnStatus' має бути непорожнім рядком")

    description = None
    descriptions = cve.get("descriptions", [])
    if type(descriptions) is not list:
        raise ValueError("Поле 'descriptions' має бути списком")
    for entry in descriptions:
        if type(entry) is not dict:
            raise ValueError("Елементи 'descriptions' мають бути об'єктами")
        lang = entry.get("lang")
        value = entry.get("value")
        if type(lang) is not str or type(value) is not str:
            raise ValueError("Поля 'lang' і 'value' мають бути рядками")
        if description is None and lang == "en" and value:
            description = value

    record: dict[str, Any] = {
        "description": description,
        "vuln_status": vuln_status,
        "cvss": None,
    }

    # Rejected
    if vuln_status is None or vuln_status == "Rejected":
        return record

    # metric
    metrics = cve.get("metrics", {})
    if type(metrics) is not dict:
        raise ValueError("Поле 'metrics' має бути об'єктом")
    items = metrics.get("cvssMetricV31", [])
    if type(items) is not list:
        raise ValueError("Поле 'cvssMetricV31' має бути списком")
    if not items:
        return record
    for entry in items:
        if type(entry) is not dict:
            raise ValueError("Елементи 'cvssMetricV31' мають бути об'єктами")
    metric = items[0]
    for m in items:
        if m.get("type") == "Primary":
            metric = m
            break

    # cvssData and baseScore check
    cvss_data = metric.get("cvssData")
    if type(cvss_data) is not dict:
        raise ValueError("Поле 'cvssData' має бути об'єктом")
    score = cvss_data.get("baseScore")
    if type(score) not in (int, float):
        raise ValueError("Поле 'baseScore' має бути числом")
    if not math.isfinite(score) or not 0 <= score <= 10:
        raise ValueError("Поле 'baseScore' має бути скінченним числом від 0 до 10")

    # No field -> None; otherwise non-empty string
    extra = {}
    for name, container, key in (
        ("version", cvss_data, "version"),
        ("vector", cvss_data, "vectorString"),
        ("source", metric, "source"),
    ):
        value = container.get(key)
        if key in container and (type(value) is not str or not value):
            raise ValueError(f"Поле {key!r} має бути непорожнім рядком")
        extra[name] = value
    if extra["version"] is not None and extra["version"] != "3.1":
        raise ValueError("Поле 'version' має дорівнювати '3.1'")

    record["cvss"] = {"score": float(score), **extra, "data": cvss_data}
    return record


def build_report(
    record: dict[str, Any] | None, cve_id: str, variant: int
) -> dict[str, Any]:
    """
    check order: not_found, rejected, insufficient_data, review, other.
    """
    if isinstance(variant, bool) or variant not in VARIANT_RULES:
        raise ValueError(f"Невідомий номер варіанта: {variant!r}")
    threshold, field, expected = VARIANT_RULES[variant]

    report: dict[str, Any] = {
        "cve_id": cve_id,
        "variant": variant,
        "description": None,
        "vuln_status": None,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "rule": {"threshold": threshold, "field": field, "expected": expected},
        "observed": None,
        "decision": None,
    }

    if record is None:
        report["decision"] = "not_found"
        return report

    report["description"] = record["description"]
    report["vuln_status"] = record["vuln_status"]

    if record["vuln_status"] == "Rejected":
        report["decision"] = "rejected"
        return report

    cvss = record["cvss"]
    if record["vuln_status"] is None or cvss is None:
        report["decision"] = "insufficient_data"
        return report

    report["cvss_version"] = cvss["version"]
    report["score"] = cvss["score"]
    report["score_source"] = cvss["source"]
    report["vector"] = cvss["vector"]

    data = cvss["data"]
    if field not in data:
        report["decision"] = "insufficient_data"
        return report

    observed = data[field]
    if not isinstance(observed, str) or observed not in ALLOWED_VALUES[field]:
        raise ValueError(f"Недопустиме значення поля {field!r}: {observed!r}")
    report["observed"] = observed

    if cvss["score"] >= threshold and observed == expected:
        report["decision"] = "review"
    else:
        report["decision"] = "other"
    return report
