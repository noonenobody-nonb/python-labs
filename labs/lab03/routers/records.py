from fastapi import APIRouter, Query, status

from labs.lab03.database import get_connection
from labs.lab03.repository import (
    record_change_sqlite,
    record_create_bulk,
    record_create_sqlite,
    record_delete_sqlite,
    record_read_pydantic,
    record_read_single,
)
from labs.lab03.schemas import RecordCreate

router = APIRouter(prefix="/records", tags=["Records"])


@router.get("/")
def records_get(
    category_id: int | None = Query(
        default=None, gt=0, description="Лише записи категорії"
    ),
    status: str | None = Query(default=None, description="Лише записи з цим статусом"),
    min_value: int | None = Query(default=None, ge=0, description="value >= min_value"),
    q: str | None = Query(
        default=None,
        min_length=1,
        max_length=20,
        description="Буквальний підрядок у title, з урахуванням регістру",
    ),
    limit: int | None = Query(
        default=20, ge=1, le=100, description="Максимальна кількість записів"
    ),
    offset: int | None = Query(
        default=0, ge=0, description="Кількість пропущених записів"
    ),
):
    records_list = record_read_pydantic(
        get_connection(), category_id, status, min_value, q, limit, offset
    )
    return records_list


@router.get("/{record_id}")
def records_get_single(record_id: int):
    record = record_read_single(get_connection(), record_id)
    return record


@router.post("/", status_code=status.HTTP_201_CREATED)
def records_post(record: RecordCreate):
    record_id = record_create_sqlite(get_connection(), record)
    record = record_read_single(get_connection(), record_id)
    return record


@router.put("/{record_id}")
def records_put(record_id: int, record: RecordCreate):
    record_change_sqlite(get_connection(), record_id, record)
    record = record_read_single(get_connection(), record_id)
    return record


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def records_delete(record_id: int):
    record_delete_sqlite(get_connection(), record_id)


@router.post("/bulk", status_code=status.HTTP_201_CREATED)
def records_bulk(records: list[RecordCreate]):
    record_ids = record_create_bulk(get_connection(), records)
    records = []
    if record_ids is not None:
        for record_id in record_ids:
            record = record_read_single(get_connection(), record_id)
            records.append(record)
    return records
