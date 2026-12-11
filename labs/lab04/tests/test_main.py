import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from labs.lab04 import main as cli

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "data" / "nvd_sample.json"
CVE = "CVE-2099-10001"

# Тести CLI


def test_local_run_prints_report(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fetch = Mock()
    monkeypatch.setattr(cli.api_client, "fetch_response", fetch)

    assert cli.main(["--cve", CVE, "--input", str(SAMPLE_PATH)]) == 0
    out, err = capsys.readouterr()
    report = json.loads(out)
    assert report["variant"] == 6
    assert report["observed"] == "HIGH"
    assert report["decision"] == "review"
    assert err == ""
    fetch.assert_not_called()


def test_invalid_json_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not json", encoding="utf-8")

    assert cli.main(["--cve", CVE, "--input", str(bad_file)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "JSON" in err


def test_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    missing = tmp_path / "missing.json"

    assert cli.main(["--cve", CVE, "--input", str(missing)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "missing.json" in err


@pytest.mark.parametrize("cve", ["cve-2099-10001", "CVE-2099-10001x"])
def test_invalid_cve_exits_2(cve: str) -> None:
    with pytest.raises(SystemExit) as error:
        cli.main(["--cve", cve])
    assert error.value.code == 2


def test_invalid_variant_exits_2(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("labs.lab04.main.VARIANT_NUMBER", 16)

    assert cli.main(["--cve", CVE, "--input", str(SAMPLE_PATH)]) == 2
    assert capsys.readouterr().err != ""
