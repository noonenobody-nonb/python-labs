import sqlite3

from fastapi import HTTPException

from labs.lab03.schemas import CategoryCreate, CategoryRead, RecordCreate, RecordRead


def category_read_pydantic(connection: sqlite3.Connection) -> list[CategoryRead]:
    with connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()
        cursor.execute("SELECT id, name FROM categories")
        categories = cursor.fetchall()
        category_read = [CategoryRead(**dict(category)) for category in categories]
        return category_read


def category_read_single(
    connection: sqlite3.Connection, category_id: int | None
) -> CategoryRead:
    with connection:
        cursor = connection.cursor()
        query = "SELECT id, name FROM categories WHERE id = (?)"
        cursor.execute(query, (category_id,))
        category = cursor.fetchone()
        if category is None:
            raise HTTPException(status_code=404, detail="Category not found")
        columns = [col[0] for col in cursor.description]
        category_dict = dict(zip(columns, category))
        category_read = CategoryRead(**category_dict)
        return category_read


def category_create_sqlite(
    connection: sqlite3.Connection, category: CategoryCreate
) -> int | None:
    with connection:
        cursor = connection.cursor()
        try:
            query = "INSERT INTO categories (name) VALUES (?)"
            cursor.execute(query, (category.name,))
            connection.commit()
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                connection.rollback()
                raise HTTPException(
                    status_code=409, detail="Category name already exists"
                )
        return cursor.lastrowid


def category_delete_sqlite(connection: sqlite3.Connection, category_id: int) -> None:
    with connection:
        try:
            cursor = connection.cursor()
            query = "DELETE FROM categories WHERE id = (?)"
            cursor.execute(query, (category_id,))
            connection.commit()
        except sqlite3.IntegrityError:
            connection.rollback()
            raise


def record_read_pydantic(
    connection: sqlite3.Connection,
    category_id: int | None = None,
    status: str | None = None,
    min_value: int | None = None,
    q: str | None = None,
    limit: int | None = 20,
    offset: int | None = 0,
) -> list[RecordRead]:
    with connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.cursor()

        query = (
            "SELECT id, category_id, status, value, code, title FROM records WHERE 1=1"
        )
        params = []

        if category_id is not None:
            query += " AND category_id = ?"
            params.append(category_id)

        if status is not None:
            query += " AND status = ?"
            params.append(status)

        if min_value is not None:
            query += " AND value >= ?"
            params.append(min_value)

        if q is not None:
            query += " AND title LIKE ? COLLATE BINARY"
            params.append(f"%{q}%")

        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        records = cursor.fetchall()
        records_list = [RecordRead(**dict(record)) for record in records]
        return records_list


def record_read_single(
    connection: sqlite3.Connection, record_id: int | None
) -> RecordRead:
    with connection:
        cursor = connection.cursor()
        query = "SELECT id, category_id, status, value, code, title FROM records WHERE id = (?)"
        cursor.execute(query, (record_id,))
        record = cursor.fetchone()
        if record is None:
            raise HTTPException(status_code=404, detail="Record not found")
        columns = [col[0] for col in cursor.description]
        record_dict = dict(zip(columns, record))
        record_read = RecordRead(**record_dict)
        return record_read


def record_create_sqlite(
    connection: sqlite3.Connection, record: RecordCreate
) -> int | None:
    with connection:
        cursor = connection.cursor()
        try:
            query = "INSERT INTO records (category_id, status, value, code, title) VALUES (?, ?, ?, ?, ?)"
            cursor.execute(query, tuple(record.model_dump().values()))
            connection.commit()
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                connection.rollback()
                raise HTTPException(
                    status_code=409, detail="Record code already exists"
                )
        return cursor.lastrowid


def record_delete_sqlite(connection: sqlite3.Connection, record_id: int | None) -> None:
    with connection:
        try:
            cursor = connection.cursor()
            query = "DELETE FROM records WHERE id = (?)"
            cursor.execute(query, (record_id,))
            connection.commit()
        except sqlite3.Error:
            connection.rollback()
            raise


def record_change_sqlite(
    connection: sqlite3.Connection, record_id: int | None, record: RecordCreate
) -> int | None:
    with connection:
        cursor = connection.cursor()
        query = """
                 UPDATE records
                 SET category_id = ?,
                     status = ?,
                     value = ?,
                     code = ?,
                     title = ?
                 WHERE id = ?
                 """

        cursor.execute(
            query,
            (
                record.category_id,
                record.status,
                record.value,
                record.code,
                record.title,
                record_id,
            ),
        )
        connection.commit()


def record_create_bulk(
    connection: sqlite3.Connection, records: list[RecordCreate]
) -> list[int] | None:
    with connection:
        cursor = connection.cursor()
        placeholders = ", ".join(["(?, ?, ?, ?, ?)"] * len(records))
        query = f"INSERT INTO records (category_id, status, value, code, title) VALUES {placeholders} RETURNING id"
        data = []
        for record in records:
            data.extend(tuple(record.model_dump().values()))
        try:
            cursor.execute(query, data)
            inserted_ids = [row[0] for row in cursor.fetchall()]
            connection.commit()
            return inserted_ids
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                connection.rollback()
                raise HTTPException(
                    status_code=409, detail="Record code already exists"
                )
            elif "FOREIGN KEY constraint failed" in str(e):
                connection.rollback()
                raise HTTPException(
                    status_code=404, detail="One or more category_ids do not exist"
                )
