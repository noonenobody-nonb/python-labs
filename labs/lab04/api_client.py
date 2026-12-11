"""HTTP-клієнт для NVD CVE API 2.0."""

import os
from typing import Any

import requests


class UnexpectedStatusError(Exception):
    """Сервер повернув статус, відмінний від 200, який не є HTTP-помилкою"""

    def __init__(self, status_code: int) -> None:
        # Зберігає отриманий код статусу в атрибуті ``status_code``
        self.status_code = status_code
        super().__init__(
            f"Status code is not 200! Your actual status code is {status_code}"
        )


def build_headers() -> dict[str, str]:
    """Повертає заголовки запиту до NVD API"""
    headers = {
        "Accept": "application/json",
    }
    value = os.getenv("NVD_API_KEY", default="").strip()
    if value:
        headers["apiKey"] = value

    return headers


def fetch_response(cve_id: str) -> Any:
    """Виконує один GET-запит до NVD API і повертає декодовану JSON-відповідь.

    Таймаут з'єднання 3.05 с і читання 10 с, перенаправлення вимкнені,
    перевірка TLS-сертифіката залишається ввімкненою. Структура відповіді
    тут не перевіряється — це робить ``analysis.extract_record()``.

    Raises:
        requests.exceptions.Timeout: перевищено таймаут з'єднання або читання.
        requests.exceptions.ConnectionError: не вдалося з'єднатися із сервером.
        requests.exceptions.HTTPError: сервер повернув статус 4xx або 5xx.
        UnexpectedStatusError: статус не 4xx/5xx, але й не 200.
        requests.exceptions.JSONDecodeError: тіло відповіді не є коректним JSON.
    """
    response = requests.get(
        "https://services.nvd.nist.gov/rest/json/cves/2.0",
        params={"cveId": cve_id},
        headers=build_headers(),
        timeout=(3.05, 10),
        allow_redirects=False,
    )
    response.raise_for_status()
    if response.status_code != 200:
        raise UnexpectedStatusError(response.status_code)
    return response.json()
