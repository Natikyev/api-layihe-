import sqlite3

from fastapi import APIRouter, Depends, Query

import schemas
from auth import get_current_user
from database import get_db

router = APIRouter(tags=["stats"])

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


@router.get("/summary", response_model=schemas.Summary)
def get_summary(
    month: str = Query(..., pattern=MONTH_PATTERN),
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    totals = db.execute(
        """
        SELECT type, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ? AND strftime('%Y-%m', date) = ?
        GROUP BY type
        """,
        (user["id"], month),
    ).fetchall()

    income = 0.0
    expense = 0.0
    for row in totals:
        if row["type"] == "gelir":
            income = row["total"]
        else:
            expense = row["total"]

    categories = db.execute(
        """
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ? AND type = 'xerc' AND strftime('%Y-%m', date) = ?
        GROUP BY category
        ORDER BY total DESC
        """,
        (user["id"], month),
    ).fetchall()

    return schemas.Summary(
        month=month,
        total_income=round(income, 2),
        total_expense=round(expense, 2),
        balance=round(income - expense, 2),
        expense_by_category={row["category"]: round(row["total"], 2) for row in categories},
    )


@router.get("/stats/monthly", response_model=schemas.MonthlyStats)
def get_monthly_stats(
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    rows = db.execute(
        """
        SELECT strftime('%Y-%m', date) AS month,
               SUM(CASE WHEN type = 'gelir' THEN amount ELSE 0 END) AS income,
               SUM(CASE WHEN type = 'xerc'  THEN amount ELSE 0 END) AS expense
        FROM transactions
        WHERE user_id = ?
        GROUP BY month
        ORDER BY month
        """,
        (user["id"],),
    ).fetchall()

    return schemas.MonthlyStats(
        items=[
            schemas.MonthlyStat(
                month=row["month"],
                income=round(row["income"], 2),
                expense=round(row["expense"], 2),
            )
            for row in rows
        ]
    )
