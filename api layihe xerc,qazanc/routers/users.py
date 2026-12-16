import sqlite3
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

import schemas
from auth import (
    bearer_scheme,
    create_token,
    get_current_user,
    hash_password,
    verify_password,
)
from database import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: schemas.UserCreate, db: sqlite3.Connection = Depends(get_db)):
    existing = db.execute("SELECT id FROM users WHERE username = ?", (data.username,)).fetchone()
    if existing:
        raise HTTPException(status_code=409, detail="Bu istifadəçi adı artıq mövcuddur")

    cursor = db.execute(
        "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
        (data.username, hash_password(data.password), datetime.now(timezone.utc).isoformat()),
    )
    db.commit()
    return {"id": cursor.lastrowid, "username": data.username}


@router.post("/login", response_model=schemas.TokenResponse)
def login(data: schemas.UserLogin, db: sqlite3.Connection = Depends(get_db)):
    user = db.execute(
        "SELECT id, password_hash FROM users WHERE username = ?", (data.username,)
    ).fetchone()

    # İstifadəçinin olub-olmadığını açıqlamamaq üçün eyni xəta mesajı verilir
    if user is None or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="İstifadəçi adı və ya parol yanlışdır")

    token, expires_at = create_token(db, user["id"])
    return {"access_token": token, "token_type": "bearer", "expires_at": expires_at}


@router.get("/me", response_model=schemas.UserResponse)
def me(user=Depends(get_current_user)):
    return user


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    user=Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    db.execute("DELETE FROM tokens WHERE token = ?", (credentials.credentials,))
    db.commit()
    return {"detail": "Çıxış edildi"}
