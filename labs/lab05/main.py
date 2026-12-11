"""Перетворює дві HTML-сторінки варіанта на відтворюваний аналітичний звіт"""

import argparse
import json
import sys
from pathlib import Path

from labs.lab05 import analysis, parsing
from shared.student import VARIANT_NUMBER


def check_output_dir(path: Path) -> None:
    """Перевіряє, що каталог результатів новий або порожній"""
    if path.exists():
        if not path.is_dir():
            raise FileExistsError(f"{path} існує і не є каталогом")
        if any(path.iterdir()):
            raise FileExistsError(f"каталог {path} непорожній; оберіть новий")


def write_outputs(result: analysis.AnalysisResult, output_dir: Path) -> None:
    """Записує clean.csv, rejected.csv, group_summary.csv і summary.json"""
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_options = {"index": False, "encoding": "utf-8"}
    result.clean.to_csv(output_dir / "clean.csv", date_format="%Y-%m-%d", **csv_options)
    result.rejected.to_csv(output_dir / "rejected.csv", **csv_options)
    result.group_summary.to_csv(output_dir / "group_summary.csv", **csv_options)
    with open(output_dir / "summary.json", "w", encoding="utf-8") as file:
        json.dump(
            analysis.to_jsonable(result.summary),
            file,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        file.write("\n")


def main(argv: list[str] | None = None) -> int:
    """Запускає обробку та повертає код завершення"""
    parser = argparse.ArgumentParser(
        prog="python -m labs.lab05.main",
        description="Парсинг HTML-сторінок варіанта, очищення та аналіз даних.",
    )
    parser.add_argument(
        "--input-dir", required=True, type=Path, help="каталог із page_1/2.html"
    )
    parser.add_argument(
        "--output-dir", required=True, type=Path, help="новий або порожній каталог"
    )
    args = parser.parse_args(argv)

    settings = analysis.VARIANT_SETTINGS.get(VARIANT_NUMBER)
    if settings is None:
        print(f"Помилка: немає налаштувань варіанта {VARIANT_NUMBER}", file=sys.stderr)
        return 2

    try:
        check_output_dir(args.output_dir)
    except OSError as exc:
        print(f"Помилка: {exc}. Нічого не записано.", file=sys.stderr)
        return 1

    try:
        raw = parsing.load_raw_table(args.input_dir)
        result = analysis.analyze(raw, settings["threshold"], VARIANT_NUMBER)
    except FileNotFoundError as exc:
        print(f"Помилка: файл не знайдено: {exc.filename}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"Помилка: файл у {args.input_dir} не є коректним UTF-8", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Помилка читання {exc.filename}: {exc.strerror}", file=sys.stderr)
        return 1
    except parsing.PageStructureError as exc:
        print(f"Помилка структури сторінки: {exc}", file=sys.stderr)
        return 1
    except analysis.NoValidRowsError as exc:
        print(f"Помилка: {exc} ({args.input_dir})", file=sys.stderr)
        return 1
    except analysis.AnalysisError as exc:
        print(f"Помилка обчислення: {exc}", file=sys.stderr)
        return 1

    try:
        write_outputs(result, args.output_dir)
    except (OSError, ValueError) as exc:
        print(
            f"Помилка запису в {args.output_dir}: {exc}. Результат неповний.",
            file=sys.stderr,
        )
        return 1

    quality = result.summary["quality"]
    print(f"Варіант {VARIANT_NUMBER}: {settings['domain']}")
    print(
        f"Карток: {quality['raw_count']}, відхилено: {quality['rejected_count']}, "
        f"дублікатів: {quality['duplicate_count']}, чистих: {quality['clean_count']}, "
        f"пропусків y: {quality['missing_y_count']}"
    )
    print(analysis.build_conclusion(result, settings))
    print(f"Готово: чотири файли записано до {args.output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
