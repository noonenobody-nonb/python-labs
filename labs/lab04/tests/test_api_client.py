from unittest.mock import Mock

import pytest
import requests
from labs.lab04 import api_client

CVE = "CVE-2099-10001"

# Тести http-клієнта


def test_headers_without_key() -> None:
    assert api_client.build_headers() == {"Accept": "application/json"}


def test_headers_with_fake_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NVD_API_KEY", "fake-key")
    assert api_client.build_headers() == {
        "Accept": "application/json",
        "apiKey": "fake-key",
    }


def test_fetch_uses_expected_request(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"startIndex": 0, "totalResults": 0, "vulnerabilities": []}
    response = Mock(spec=requests.Response)
    response.status_code = 200
    response.headers = {"Content-Type": "application/json; charset=utf-8"}
    response.json.return_value = payload
    fake_get = Mock(return_value=response)
    monkeypatch.setattr("labs.lab04.api_client.requests.get", fake_get)

    assert api_client.fetch_response(CVE) == payload
    fake_get.assert_called_once_with(
        "https://services.nvd.nist.gov/rest/json/cves/2.0",
        params={"cveId": CVE},
        headers={"Accept": "application/json"},
        timeout=(3.05, 10),
        allow_redirects=False,
    )
    response.raise_for_status.assert_called_once_with()


def test_fetch_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    response = Mock(spec=requests.Response)
    response.status_code = 404
    response.raise_for_status.side_effect = requests.HTTPError(response=response)
    monkeypatch.setattr(
        "labs.lab04.api_client.requests.get", Mock(return_value=response)
    )

    with pytest.raises(requests.HTTPError):
        api_client.fetch_response(CVE)


def test_fetch_network_error(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_get = Mock(side_effect=requests.exceptions.ConnectionError())
    monkeypatch.setattr("labs.lab04.api_client.requests.get", fake_get)

    with pytest.raises(requests.exceptions.ConnectionError):
        api_client.fetch_response(CVE)


def test_fetch_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    response = Mock(spec=requests.Response)
    response.status_code = 200
    response.json.side_effect = requests.exceptions.JSONDecodeError(
        "Invalid JSON", "{", 1
    )
    monkeypatch.setattr(
        "labs.lab04.api_client.requests.get", Mock(return_value=response)
    )

    with pytest.raises(requests.exceptions.JSONDecodeError):
        api_client.fetch_response(CVE)
