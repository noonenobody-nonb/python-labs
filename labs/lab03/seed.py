import json
import sqlite3
from pathlib import Path

from labs.lab03.config import JSON_FILE_PATH
from labs.lab03.database import get_connection


def load_json_to_sqlite(json_path: Path):
    with open(json_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict):
        records_data = data["records"]
        categories_data = data["categories"]
    else:
        raise TypeError

    connection = get_connection()
    try:
        cursor = connection.cursor()
        query_recs = "INSERT INTO records (code, title, category_id, value, status) VALUES (?, ?, ?, ?, ?)"
        query_cats = "INSERT INTO categories (id, name) VALUES (?, ?)"
        rows_to_insert_recs = [
            (
                item.get("code"),
                item.get("title"),
                item.get("category_id"),
                item.get("value"),
                item.get("status"),
            )
            for item in records_data
        ]

        rows_to_insert_cats = [
            (item.get("id"), item.get("name")) for item in categories_data
        ]

        with connection:
            cursor.executemany(query_cats, rows_to_insert_cats)
        with connection:
            cursor.executemany(query_recs, rows_to_insert_recs)

        print(f"Успішно імпортовано {len(rows_to_insert_recs)} записів у базу даних!")
    except sqlite3.IntegrityError as e:
        print(e)
        print("seed.py script has been already used")
        connection.rollback()
    except sqlite3.Error:
        connection.rollback()
    finally:
        connection.close()


load_json_to_sqlite(JSON_FILE_PATH)
