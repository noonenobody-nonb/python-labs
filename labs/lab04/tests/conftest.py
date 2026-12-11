import json
from pathlib import Path
from typing import Any

import pytest

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "data" / "nvd_sample.json"


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Прибирає справжній ключ і забороняє справжні запити Requests"""
    monkeypatch.delenv("NVD_API_KEY", raising=False)
    monkeypatch.delattr("requests.sessions.Session.request")


@pytest.fixture
def sample_payload() -> dict[str, Any]:
    """Нова копія синтетичної відповіді NVD для кожного тесту"""
    with open(SAMPLE_PATH, encoding="utf-8") as file:
        return json.load(file)
