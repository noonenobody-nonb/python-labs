"""Очищення первинної таблиці, групові зведення, NumPy-статистики та кореляція"""

import re
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from labs.lab05.parsing import RAW_COLUMNS

VALID_GROUPS = ("group-1", "group-2", "group-3", "group-4")
MISSING_Y_MARKERS = ("", "—")
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
MIN_PAIRS = 3

CLEAN_COLUMNS = RAW_COLUMNS
REJECTED_COLUMNS = [*RAW_COLUMNS, "reason"]
SUMMARY_COLUMNS = [
    "group",
    "rows",
    "known_y",
    "missing_y",
    "mean_y",
    "median_y",
    "above_count",
]

# Налаштування свого варіанта
VARIANT_SETTINGS: dict[int, dict[str, Any]] = {
    6: {
        "domain": "Туристичні пропозиції: тур",
        "x_label": "Кількість ночей",
        "y_label": "Вартість, грн",
        "threshold": 20000,
    },
}


class AnalysisError(ValueError):
    """Помилка обчислення: невизначений або нескінченний результат"""


class NoValidRowsError(ValueError):
    """Після очищення не залишилося жодного придатного рядка"""


@dataclass
class AnalysisResult:
    clean: pd.DataFrame
    rejected: pd.DataFrame
    group_summary: pd.DataFrame
    summary: dict[str, Any]


def _to_number(text: pd.Series) -> pd.Series:
    """Перетворює текст на числа"""
    normalized = text.astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(normalized, errors="coerce").astype("float64")


def _is_valid_number(values: pd.Series) -> pd.Series:
    """True/false для ряду скінченних невід'ємних чисел"""
    array = values.to_numpy(dtype="float64")
    return pd.Series(np.isfinite(array) & (array >= 0), index=values.index)


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """Повертає (clean, rejected, quality)"""
    table = raw.reindex(columns=RAW_COLUMNS).copy()
    for column in ("record_id", "observed_at", "group", "x", "y"):
        table[column] = table[column].fillna("").astype("string").str.strip()

    dates_text = table["observed_at"]
    date_format_ok = dates_text.map(lambda s: bool(DATE_PATTERN.fullmatch(s)))
    dates = pd.to_datetime(
        dates_text.where(date_format_ok), format="%Y-%m-%d", errors="coerce"
    )

    x_values = _to_number(table["x"])
    y_missing = table["y"].isin(MISSING_Y_MARKERS)
    y_values = _to_number(table["y"].where(~y_missing))

    # Перша конкретна причина відхилення для кожного рядка по порядку
    checks = [
        (table["record_id"] == "", "порожній record_id"),
        (dates.isna(), "неправильна дата observed_at (потрібно YYYY-MM-DD)"),
        (~table["group"].isin(VALID_GROUPS), "невідома група"),
        (table["x"] == "", "відсутнє значення x"),
        (~_is_valid_number(x_values), "x не є скінченним невід'ємним числом"),
        (
            ~y_missing & ~_is_valid_number(y_values),
            "y не є скінченним невід'ємним числом",
        ),
    ]
    reason = pd.Series("", index=table.index, dtype="string")
    for mask, message in checks:
        reason = reason.mask((reason == "") & mask, message)

    bad = reason != ""
    rejected = raw.reindex(columns=RAW_COLUMNS).loc[bad].copy()
    rejected["reason"] = reason[bad].astype(str)
    rejected = rejected.reset_index(drop=True)[REJECTED_COLUMNS]

    valid = table.loc[~bad, ["source_file", "card_index", "record_id", "group"]].copy()
    valid["observed_at"] = dates[~bad]
    valid["x"] = x_values[~bad]
    valid["y"] = y_values[~bad]
    valid["record_id"] = valid["record_id"].astype(str)
    valid["group"] = valid["group"].astype(str)

    clean = valid.drop_duplicates(subset="record_id", keep="first")
    clean = clean.reset_index(drop=True)[CLEAN_COLUMNS]

    quality = {
        "raw_count": len(table),
        "rejected_count": int(bad.sum()),
        "duplicate_count": int(len(valid) - len(clean)),
        "clean_count": len(clean),
        "missing_y_count": int(clean["y"].isna().sum()),
    }
    lost = (
        quality["rejected_count"] + quality["duplicate_count"] + quality["clean_count"]
    )
    if quality["raw_count"] != lost:
        raise AnalysisError(
            "порушено рівність raw_count = rejected + duplicate + clean"
        )
    return clean, rejected, quality


def summarize_groups(clean: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Будує зведення за групами; невідомі y не враховуються в середньому й порозі"""
    grouped = clean.assign(above=clean["y"] >= threshold).groupby("group", sort=True)
    summary = grouped.agg(
        rows=("y", "size"),
        known_y=("y", "count"),
        mean_y=("y", "mean"),
        median_y=("y", "median"),
        above_count=("above", "sum"),
    ).reset_index()
    summary["missing_y"] = summary["rows"] - summary["known_y"]
    summary["above_count"] = summary["above_count"].astype(int)
    return summary.sort_values("group").reset_index(drop=True)[SUMMARY_COLUMNS]


def numpy_summary(y: pd.Series) -> dict[str, float | None]:
    """Середнє та стандартне відхилення (ddof=0) усіх відомих y"""
    values = y.dropna().to_numpy(dtype="float64")
    if values.size == 0:
        return {"mean_y": None, "std_y": None}
    if not np.all(np.isfinite(values)):
        raise AnalysisError("масив y містить нескінченні значення")
    mean = float(np.mean(values))
    std = float(np.std(values, ddof=0))
    if not (np.isfinite(mean) and np.isfinite(std)):
        raise AnalysisError("середнє або стандартне відхилення не є скінченним")
    return {"mean_y": mean, "std_y": std}


def correlate(x: pd.Series, y: pd.Series) -> dict[str, Any]:
    """Коефіцієнт Пірсона для повних пар (x, y), відібраних однією маскою"""
    complete = x.notna() & y.notna()
    x_values = x[complete].to_numpy(dtype="float64")
    y_values = y[complete].to_numpy(dtype="float64")
    pairs = int(complete.sum())

    if pairs < MIN_PAIRS:
        return {"pairs": pairs, "r": None, "status": "insufficient_data"}
    if np.all(x_values == x_values[0]) or np.all(y_values == y_values[0]):
        return {"pairs": pairs, "r": None, "status": "constant_input"}

    r = float(stats.pearsonr(x_values, y_values).statistic)
    if not np.isfinite(r):
        raise AnalysisError("pearsonr повернув невизначений коефіцієнт")
    return {"pairs": pairs, "r": r, "status": "ok"}


def _optional_float(value: Any) -> float | None:
    return None if pd.isna(value) else float(value)


def analyze(raw: pd.DataFrame, threshold: float, variant: int) -> AnalysisResult:
    """Повний аналіз первинної таблиці без запису файлів

    Raises:
        NoValidRowsError: після очищення немає придатних рядків.
        AnalysisError: невизначений або нескінченний результат обчислень.
    """
    clean, rejected, quality = clean_data(raw)
    if clean.empty:
        raise NoValidRowsError("після очищення не залишилося придатних рядків")

    group_summary = summarize_groups(clean, threshold)
    by_group = {
        str(name): correlate(part["x"], part["y"])
        for name, part in clean.groupby("group", sort=True)
    }
    summary = {
        "variant": int(variant),
        "threshold": threshold,
        "quality": quality,
        "numpy_summary": numpy_summary(clean["y"]),
        "correlation": {
            "overall": correlate(clean["x"], clean["y"]),
            "by_group": by_group,
        },
    }
    return AnalysisResult(clean, rejected, group_summary, summary)


def build_conclusion(result: AnalysisResult, settings: dict[str, Any]) -> str:
    """Короткий висновок"""
    threshold = result.summary["threshold"]
    groups = result.group_summary
    lines = []

    top = int(groups["above_count"].max())
    leaders = groups.loc[groups["above_count"] == top, "group"].tolist()
    lines.append(
        f"Відбір y >= {threshold} ({settings['y_label']}): найбільше записів "
        f"({top}) у {', '.join(leaders)}. Це лише відбір за порогом вправи, "
        "а не оцінка доцільності чи завищення ціни."
    )

    overall = result.summary["correlation"]["overall"]
    if overall["status"] == "ok":
        r = overall["r"]
        direction = "зворотний" if r < 0 else "прямий"
        strength = (
            "сильний" if abs(r) >= 0.7 else "помірний" if abs(r) >= 0.3 else "слабкий"
        )
        lines.append(
            f"Загальний r = {r:.3f} за {overall['pairs']} парами: {strength} "
            f"{direction} лінійний зв'язок між x ({settings['x_label']}) та y."
        )
    else:
        lines.append(f"Загальна кореляція: {overall['status']}.")

    for name, item in result.summary["correlation"]["by_group"].items():
        if item["status"] == "ok":
            lines.append(f"  {name}: r = {item['r']:.3f} ({item['pairs']} пар)")
        elif item["status"] == "constant_input":
            lines.append(
                f"  {name}: constant_input - x або y сталий, коефіцієнт не визначений"
            )
        else:
            lines.append(f"  {name}: insufficient_data - менше {MIN_PAIRS} пар")
    return "\n".join(lines)


def to_jsonable(value: Any) -> Any:
    """Перетворює числа NumPy на числа Python, NaN - на None для подальшого переведення у json"""
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return _optional_float(value)
    return value
