"""Token 仓储模块。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import select

from ..db import SessionLocal
from ..models import UserAccessTokenModel


class TokenRepository:
    """负责 Token 发放记录与撤销状态管理。"""

    def create_access_token_record(
        self,
        *,
        user_id: int,
        jti: str,
        expires_at: datetime,
    ) -> None:
        """保存已签发 Access Token 记录。"""
        with SessionLocal() as session:
            row = UserAccessTokenModel(
                user_id=user_id,
                jti=jti,
                token_type="access",
                expires_at=expires_at,
                revoked_at=None,
                created_at=datetime.utcnow(),
            )
            session.add(row)
            session.commit()

    def get_by_jti(self, *, jti: str) -> Optional[UserAccessTokenModel]:
        """按 JTI 查询 Token 记录。"""
        with SessionLocal() as session:
            return (
                session.execute(select(UserAccessTokenModel).where(UserAccessTokenModel.jti == jti))
                .scalars()
                .first()
            )

    def revoke_by_jti(self, *, jti: str) -> bool:
        """按 JTI 撤销 Token。"""
        with SessionLocal() as session:
            row = (
                session.execute(select(UserAccessTokenModel).where(UserAccessTokenModel.jti == jti))
                .scalars()
                .first()
            )
            if row is None:
                return False
            row.revoked_at = datetime.utcnow()
            session.commit()
            return True
