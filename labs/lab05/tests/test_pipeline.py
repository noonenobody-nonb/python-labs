import numpy as np
import pandas as pd
import pytest

from labs.lab05.analysis import analyze, clean_data, correlate
from labs.lab05.parsing import parse_page


def make_raw(rows: list[dict[str, object]]) -> pd.DataFrame:
    """Первинна таблиця з типовими значеннями полівpyth"""
    base = {
        "source_file": "page_1.html",
        "observed_at": "2026-10-19",
        "group": "group-1",
    }
    records = [{**base, "card_index": i, **row} for i, row in enumerate(rows, start=1)]
    return pd.DataFrame(records)


def test_parse_page_keeps_cards_inside_container_only():
    html = """
    <aside><span class="y">999999</span>Це не запис.</aside>
    <main id="measurements">
      <article class="measurement" data-id="T-001">
        <h2>Спостереження <span>1</span></h2>
        <time datetime="2026-10-19">Дата: 2026-10-19</time>
        <span class="group"> group-2 </span>
        <span class="x"> 3 </span>
        <span class="y"> 12,5 </span>
      </article>
    </main>
    <article class="measurement" data-id="OUT-1"><span class="x">1</span></article>
    """
    records = parse_page(html, "page_1.html")

    assert records == [
        {
            "source_file": "page_1.html",
            "card_index": 1,
            "record_id": "T-001",
            "observed_at": "2026-10-19",
            "group": "group-2",
            "x": "3",
            "y": "12,5",
        }
    ]


def test_cleaning_converts_comma_keeps_missing_y_rejects_bad_text():
    raw = make_raw(
        [
            {"record_id": "A", "x": "1,5", "y": "10,25"},
            {"record_id": "B", "x": "2", "y": "—"},
            {"record_id": "C", "x": "3", "y": "abc"},
        ]
    )
    clean, rejected, quality = clean_data(raw)

    assert clean["record_id"].tolist() == ["A", "B"]
    assert clean.loc[0, "x"] == pytest.approx(1.5)
    assert clean.loc[0, "y"] == pytest.approx(10.25)
    assert pd.isna(clean.loc[1, "y"])
    assert rejected["record_id"].tolist() == ["C"]
    assert rejected.loc[0, "y"] == "abc"
    assert rejected.loc[0, "reason"] != ""
    assert quality["missing_y_count"] == 1


def test_duplicate_id_keeps_first_valid_record():
    raw = make_raw(
        [
            {"record_id": "D", "x": "1", "y": "100"},
            {"record_id": "D", "x": "9", "y": "900", "source_file": "page_2.html"},
            {"record_id": "E", "x": "2", "y": "200"},
        ]
    )
    clean, rejected, quality = clean_data(raw)

    assert clean["record_id"].tolist() == ["D", "E"]
    first = clean.iloc[0]
    assert (first["source_file"], first["card_index"], first["y"]) == (
        "page_1.html",
        1,
        100.0,
    )
    assert rejected.empty
    assert quality == {
        "raw_count": 3,
        "rejected_count": 0,
        "duplicate_count": 1,
        "clean_count": 2,
        "missing_y_count": 0,
    }


def test_control_example_from_section_6_2():
    raw = make_raw(
        [
            {"record_id": "R1", "x": "1", "y": "10"},
            {"record_id": "R2", "x": "2", "y": ""},
            {"record_id": "R3", "x": "3", "y": "30"},
        ]
    )
    result = analyze(raw, threshold=30, variant=1)

    row = result.group_summary.iloc[0]
    assert len(result.group_summary) == 1
    assert row["group"] == "group-1"
    assert (row["rows"], row["known_y"], row["missing_y"]) == (3, 2, 1)
    assert row["mean_y"] == pytest.approx(20.0)
    assert row["median_y"] == pytest.approx(20.0)
    assert row["above_count"] == 1

    assert result.summary == {
        "variant": 1,
        "threshold": 30,
        "quality": {
            "raw_count": 3,
            "rejected_count": 0,
            "duplicate_count": 0,
            "clean_count": 3,
            "missing_y_count": 1,
        },
        "numpy_summary": {"mean_y": pytest.approx(20.0), "std_y": pytest.approx(10.0)},
        "correlation": {
            "overall": {"pairs": 2, "r": None, "status": "insufficient_data"},
            "by_group": {
                "group-1": {"pairs": 2, "r": None, "status": "insufficient_data"}
            },
        },
    }


def test_paired_observations_give_negative_one():
    result = correlate(pd.Series([1.0, 2.0, 3.0]), pd.Series([3.0, 2.0, 1.0]))

    assert result["status"] == "ok"
    assert result["pairs"] == 3
    assert np.isclose(result["r"], -1.0)
