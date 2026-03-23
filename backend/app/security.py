"""认证安全工具模块。"""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Any
from uuid import uuid4

import bcrypt
import jwt


def _get_jwt_secret() -> str:
    """读取 JWT 签名密钥。"""
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("Missing JWT_SECRET_KEY.")
    return secret


def get_access_token_expire_minutes() -> int:
    """读取 Access Token 过期分钟数。"""
    raw_value = os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "120")
    return int(raw_value)


def hash_password(plain_password: str) -> str:
    """对明文密码执行 bcrypt 哈希。"""
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """校验明文密码与哈希是否匹配。"""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(*, user_id: int, username: str, role: str) -> tuple[str, str, datetime]:
    """签发 JWT Access Token。"""
    now = datetime.utcnow()
    expire_minutes = get_access_token_expire_minutes()
    expires_at = now + timedelta(minutes=expire_minutes)
    jti = str(uuid4())
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "type": "access",
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, _get_jwt_secret(), algorithm="HS256")
    return token, jti, expires_at


def decode_access_token(token: str) -> dict[str, Any]:
    """解析并验证 JWT Access Token。"""
    return jwt.decode(
        token,
        _get_jwt_secret(),
        algorithms=["HS256"],
    )
