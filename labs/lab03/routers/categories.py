import sqlite3

from fastapi import APIRouter, HTTPException, status

from labs.lab03.database import get_connection
from labs.lab03.repository import (
    category_create_sqlite,
    category_delete_sqlite,
    category_read_pydantic,
    category_read_single,
)
from labs.lab03.schemas import CategoryCreate

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("/")
def categories_get():
    categories_list = category_read_pydantic(get_connection())
    return categories_list


@router.post("/", status_code=status.HTTP_201_CREATED)
def categories_post(category: CategoryCreate):
    category_id = category_create_sqlite(get_connection(), category)
    category = category_read_single(get_connection(), category_id)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def categories_delete(category_id: int):
    try:
        category_delete_sqlite(get_connection(), category_id)
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category with ID {category_id} is in use.",
        )
