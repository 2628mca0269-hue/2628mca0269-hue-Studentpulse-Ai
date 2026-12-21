import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database import User, get_db

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    if ":" not in stored:
        return False
    try:
        salt = bytes.fromhex(stored.split(":", 1)[0])
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def make_token(user: User) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=8)
    return jwt.encode(
        {"sub": str(user.id), "exp": expires},
        settings.secret_key,
        algorithm="HS256",
    )


def require(role: str):
    def check(
        cred: HTTPAuthorizationCredentials | None = Depends(bearer),
        db: Session = Depends(get_db),
    ) -> User:
        if not cred or not cred.credentials:
            raise HTTPException(401, "Authentication required")
        try:
            data = jwt.decode(
                cred.credentials, settings.secret_key, algorithms=["HS256"]
            )
            user_id = int(data["sub"])
        except (jwt.InvalidTokenError, KeyError, ValueError):
            raise HTTPException(401, "Session expired or invalid")

        user = db.get(User, user_id)
        if not user:
            raise HTTPException(401, "Account not found")
        if user.role != role:
            raise HTTPException(403, "You do not have access to this page")
        return user

    return check
