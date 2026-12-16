import sqlite3
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

import schemas
from auth import get_current_user
from database import get_db

router = APIRouter(prefix="/transactions", tags=["transactions"])

COLUMNS = "id, title, amount, type, category, payment_method, date, is_recurring, note"
MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


def _get_owned(db: sqlite3.Connection, transaction_id: int, user_id: int) -> Dict:
    """Əməliyyatı yalnız sahibi üçün qaytarır, yoxdursa 404 verir."""
    row = db.execute(
        f"SELECT {COLUMNS} FROM transactions WHERE id = ? AND user_id = ?",
        (transaction_id, user_id),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Əməliyyat tapılmadı")
    return dict(row)


@router.get("", response_model=List[schemas.TransactionResponse])
def list_transactions(
    month: Optional[str] = Query(default=None, pattern=MONTH_PATTERN),
    tx_type: Optional[Literal["gelir", "xerc"]] = Query(default=None, alias="type"),
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    sql = f"SELECT {COLUMNS} FROM transactions WHERE user_id = ?"
    params: list = [user["id"]]

    if month:
        sql += " AND strftime('%Y-%m', date) = ?"
        params.append(month)
    if tx_type:
        sql += " AND type = ?"
        params.append(tx_type)

    sql += " ORDER BY date DESC, id DESC"
    return [dict(row) for row in db.execute(sql, params).fetchall()]


@router.get("/{transaction_id}", response_model=schemas.TransactionResponse)
def get_transaction(
    transaction_id: int,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    return _get_owned(db, transaction_id, user["id"])


@router.post("", response_model=schemas.TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    data: schemas.TransactionCreate,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    cursor = db.execute(
        """
        INSERT INTO transactions
            (user_id, title, amount, type, category, payment_method, date, is_recurring, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user["id"],
            data.title,
            data.amount,
            data.type,
            data.category,
            data.payment_method,
            data.date.isoformat(),
            int(data.is_recurring),
            data.note,
        ),
    )
    db.commit()
    return _get_owned(db, cursor.lastrowid, user["id"])


@router.put("/{transaction_id}", response_model=schemas.TransactionResponse)
def update_transaction(
    transaction_id: int,
    data: schemas.TransactionCreate,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    _get_owned(db, transaction_id, user["id"])  # yoxlama: mövcuddur və bu istifadəçinindir

    db.execute(
        """
        UPDATE transactions
        SET title = ?, amount = ?, type = ?, category = ?, payment_method = ?,
            date = ?, is_recurring = ?, note = ?
        WHERE id = ? AND user_id = ?
        """,
        (
            data.title,
            data.amount,
            data.type,
            data.category,
            data.payment_method,
            data.date.isoformat(),
            int(data.is_recurring),
            data.note,
            transaction_id,
            user["id"],
        ),
    )
    db.commit()
    return _get_owned(db, transaction_id, user["id"])


@router.delete("/{transaction_id}")
def delete_transaction(
    transaction_id: int,
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    _get_owned(db, transaction_id, user["id"])
    db.execute("DELETE FROM transactions WHERE id = ? AND user_id = ?", (transaction_id, user["id"]))
    db.commit()
    return {"detail": "Silindi"}
