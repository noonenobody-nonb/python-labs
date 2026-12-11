"""Консольна утиліта: отримує запис CVE з NVD або з файлу і виводить JSON-звіт."""

import argparse
import json
import re
import sys
from pathlib import Path
from pprint import pprint
from typing import Any

import requests
from shared.student import VARIANT_NUMBER

from labs.lab04 import analysis, api_client

CVE_PATTERN = re.compile(r"CVE-[0-9]{4}-[0-9]{4,}")


def load_response(path: str | Path) -> Any:
    """Читає локальну відповідь NVD з UTF-8 JSON-файлу і повертає її.

    Raises:
        OSError: файл не знайдено або його неможливо прочитати.
        UnicodeDecodeError: файл не в кодуванні UTF-8.
        json.JSONDecodeError: вміст файлу не є коректним JSON.
    """
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
        return data


def main(argv: list[str] | None = None) -> int:
    """Запускає утиліту і повертає код завершення.

    0 — звіт сформовано; 1 — помилка отримання, читання або перевірки даних;
    2 — неправильні аргументи або номер варіанта.
    """
    parser = argparse.ArgumentParser(
        prog="python -m labs.lab04.main",
        description="Перегляд запису CVE з NVD і JSON-звіт за правилом варіанта.",
    )
    parser.add_argument(
        "--cve", required=True, help="ідентифікатор, напр. CVE-2021-44228"
    )
    parser.add_argument("--input", help="шлях до локальної відповіді NVD (без мережі)")
    args = parser.parse_args(argv)

    if not CVE_PATTERN.fullmatch(args.cve):
        parser.error(f"неправильний ідентифікатор CVE: {args.cve!r}")

    variant = VARIANT_NUMBER
    if type(variant) is not int or not 1 <= variant <= 15:
        (
            print(
                f"Помилка: номер варіанта має бути цілим числом від 1 до 15, "
                f"отримано {variant!r}",
                file=sys.stderr,
            )
        )
        return 2

    try:
        if args.input is not None:
            payload = load_response(args.input)
        else:
            payload = api_client.fetch_response(args.cve)
        record = analysis.extract_record(payload, args.cve)
        report = analysis.build_report(record, args.cve, variant)
    except requests.exceptions.Timeout:
        print("Помилка: перевищено час очікування відповіді NVD", file=sys.stderr)
        return 1
    except requests.exceptions.ConnectionError:
        print("Помилка: не вдалося з'єднатися з NVD", file=sys.stderr)
        return 1
    except requests.exceptions.HTTPError as exc:
        status = getattr(exc.response, "status_code", "невідомий")
        print(f"Помилка: NVD повернув HTTP-статус {status}", file=sys.stderr)
        return 1
    except api_client.UnexpectedStatusError as exc:
        print(f"Помилка: неочікуваний HTTP-статус {exc.status_code}", file=sys.stderr)
        return 1
    except requests.exceptions.JSONDecodeError:
        print("Помилка: відповідь NVD не є коректним JSON", file=sys.stderr)
        return 1
    except requests.exceptions.RequestException:
        print("Помилка: запит до NVD не виконано", file=sys.stderr)
        return 1
    except OSError as exc:
        (
            print(
                f"Помилка: не вдалося прочитати файл {args.input}: {exc.strerror}",
                file=sys.stderr,
            )
        )
        return 1
    except UnicodeDecodeError:
        print(f"Помилка: файл {args.input} не в кодуванні UTF-8", file=sys.stderr)
        return 1
    except json.JSONDecodeError as exc:
        (
            print(
                f"Помилка: файл {args.input} містить некоректний JSON (рядок {exc.lineno})",
                file=sys.stderr,
            )
        )
        return 1
    except ValueError as exc:
        print(f"Помилка даних: {exc}", file=sys.stderr)
        return 1

    pprint(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
