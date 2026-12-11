from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup, Tag

CONTAINER_SELECTOR = "main#measurements"
CARD_SELECTOR = "article.measurement"
RAW_COLUMNS = [
    "source_file",
    "card_index",
    "record_id",
    "observed_at",
    "group",
    "x",
    "y",
]
PAGE_NAMES = ("page_1.html", "page_2.html")

# Парсинг html-сторінок


class PageStructureError(ValueError):
    """Сторінка не містить очікуваного контейнера або карток"""


def _field_text(card: Tag, selector: str) -> str:
    """Повертає текст поля картки без крайніх пробілів або "" за його відсутності"""
    element = card.select_one(selector)
    if element is None:
        return ""
    return element.get_text(" ", strip=True)


def _attr_text(element: Tag | None, name: str) -> str:
    """Повертає значення атрибута без крайніх пробілів або "" за його відсутності"""
    if element is None:
        return ""
    value = element.get(name)
    if value is None:
        return ""
    if isinstance(value, list):
        value = " ".join(value)
    return str(value).strip()


def parse_page(html: str, source_file: str) -> list[dict[str, object]]:
    """Розбирає текст HTML і повертає первинні записи карток

    Raises:
        PageStructureError: немає контейнера або в ньому немає жодної картки.
    """
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one(CONTAINER_SELECTOR)
    if container is None:
        raise PageStructureError(
            f"{source_file}: не знайдено контейнер {CONTAINER_SELECTOR}"
        )
    cards = container.select(CARD_SELECTOR)
    if not cards:
        raise PageStructureError(
            f"{source_file}: у контейнері немає карток {CARD_SELECTOR}"
        )

    records: list[dict[str, object]] = []
    for index, card in enumerate(cards, start=1):
        records.append(
            {
                "source_file": source_file,
                "card_index": index,
                "record_id": _attr_text(card, "data-id"),
                "observed_at": _attr_text(card.select_one("time"), "datetime"),
                "group": _field_text(card, ".group"),
                "x": _field_text(card, ".x"),
                "y": _field_text(card, ".y"),
            }
        )
    return records


def read_html(path: Path) -> str:
    """Читає HTML-файл у кодуванні UTF-8

    Raises:
        OSError: файл відсутній або недоступний.
        UnicodeDecodeError: вміст не є коректним UTF-8.
    """
    return path.read_text(encoding="utf-8")


def load_raw_table(input_dir: Path) -> pd.DataFrame:
    """Читає page_1.html і page_2.html і повертає датафрейм"""
    records: list[dict[str, object]] = []
    for name in PAGE_NAMES:
        records.extend(parse_page(read_html(input_dir / name), name))
    return pd.DataFrame(records, columns=RAW_COLUMNS)
