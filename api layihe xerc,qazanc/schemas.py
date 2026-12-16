import datetime as dt
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

Category = Literal[
    "qida",
    "neqliyyat",
    "eylence",
    "kommunal",
    "alis-veris",
    "tehsil",
    "saglamliq",
    "maas",
    "diger",
]


# ---------- İstifadəçi və token ----------
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=6, max_length=100)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: str


# ---------- Əsas resurs: Transaction ----------
class TransactionCreate(BaseModel):
    """Client-in göndərdiyi məlumat. `id` burada yoxdur, onu baza yaradır."""

    title: str = Field(min_length=2, max_length=100)
    amount: float = Field(gt=0, le=1_000_000)
    type: Literal["gelir", "xerc"]
    category: Category
    payment_method: Literal["nagd", "kart"]
    date: dt.date
    is_recurring: bool = False
    note: Optional[str] = Field(default=None, max_length=200)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Açıqlama boşluqlardan ibarət ola bilməz")
        return v

    @field_validator("date")
    @classmethod
    def date_not_in_future(cls, v: dt.date) -> dt.date:
        if v > dt.date.today():
            raise ValueError("Tarix gələcəkdə ola bilməz")
        return v

    @model_validator(mode="after")
    def salary_must_be_income(self):
        if self.category == "maas" and self.type == "xerc":
            raise ValueError("'maas' kateqoriyası yalnız gəlir ola bilər")
        return self


class TransactionResponse(TransactionCreate):
    id: int


# ---------- Statistika ----------
class Summary(BaseModel):
    month: str
    total_income: float
    total_expense: float
    balance: float
    expense_by_category: Dict[str, float]


class MonthlyStat(BaseModel):
    month: str
    income: float
    expense: float


class MonthlyStats(BaseModel):
    items: List[MonthlyStat]
