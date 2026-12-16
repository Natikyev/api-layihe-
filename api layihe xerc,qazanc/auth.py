import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Dict, Tuple

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from database import get_db

TOKEN_LIFETIME_HOURS = 24
PBKDF2_ROUNDS = 100_000

# Swagger-də "Authorize" düyməsini və Authorization: Bearer <token> başlığını aktiv edir
bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    """Parolu düz mətn kimi saxlamırıq: təsadüfi salt + PBKDF2-SHA256."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    salt, digest = stored.split("$")
    new_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS
    ).hex()
    return hmac.compare_digest(new_digest, digest)  # zaman hücumlarına qarşı təhlükəsiz müqayisə


def create_token(db: sqlite3.Connection, user_id: int) -> Tuple[str, str]:
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now(timezone.utc) + timedelta(hours=TOKEN_LIFETIME_HOURS)).isoformat()
    db.execute(
        "INSERT INTO tokens (token, user_id, expires_at) VALUES (?, ?, ?)",
        (token, user_id, expires_at),
    )
    db.commit()
    return token, expires_at


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: sqlite3.Connection = Depends(get_db),
) -> Dict[str, object]:
    """Qorunan endpointlər üçün dependency: tokeni yoxlayır və istifadəçini qaytarır."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token yanlışdır və ya vaxtı bitib",
        headers={"WWW-Authenticate": "Bearer"},
    )

    row = db.execute(
        """
        SELECT u.id, u.username, t.expires_at
        FROM tokens t
        JOIN users u ON u.id = t.user_id
        WHERE t.token = ?
        """,
        (credentials.credentials,),
    ).fetchone()

    if row is None:
        raise unauthorized

    if datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
        db.execute("DELETE FROM tokens WHERE token = ?", (credentials.credentials,))
        db.commit()
        raise unauthorized

    return {"id": row["id"], "username": row["username"]}
