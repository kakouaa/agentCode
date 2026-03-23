"""用户仓储模块。"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import select

from ..db import SessionLocal
from ..models import SysUserModel


class UserRepository:
    """负责用户数据的查询与写入。"""

    def list_users(self) -> list[SysUserModel]:
        """查询用户列表。"""
        with SessionLocal() as session:
            return (
                session.execute(select(SysUserModel).order_by(SysUserModel.id))
                .scalars()
                .all()
            )

    def get_by_username(self, *, username: str) -> Optional[SysUserModel]:
        """按用户名查询用户。"""
        with SessionLocal() as session:
            return (
                session.execute(select(SysUserModel).where(SysUserModel.username == username))
                .scalars()
                .first()
            )

    def get_by_id(self, *, user_id: int) -> Optional[SysUserModel]:
        """按用户主键查询用户。"""
        with SessionLocal() as session:
            return session.get(SysUserModel, user_id)

    def create_user(
        self,
        *,
        username: str,
        password_hash: str,
        real_name: Optional[str],
        role: str = "patient",
        status: int = 1,
    ) -> SysUserModel:
        """创建用户。"""
        with SessionLocal() as session:
            row = SysUserModel(
                username=username,
                password_hash=password_hash,
                real_name=real_name,
                role=role,
                status=status,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return row

    def update_user_fields(
        self,
        *,
        user_id: int,
        fields: Mapping[str, Any],
    ) -> Optional[SysUserModel]:
        """按字段更新用户。"""
        with SessionLocal() as session:
            row = session.get(SysUserModel, user_id)
            if row is None:
                return None

            for key, value in fields.items():
                setattr(row, key, value)
            row.updated_at = datetime.utcnow()
            session.commit()
            session.refresh(row)
            return row

    def delete_user(self, *, user_id: int) -> bool:
        """删除用户。"""
        with SessionLocal() as session:
            row = session.get(SysUserModel, user_id)
            if row is None:
                return False
            session.delete(row)
            session.commit()
            return True

    def update_last_login_time(self, *, user_id: int) -> None:
        """更新最后登录时间。"""
        with SessionLocal() as session:
            row = session.get(SysUserModel, user_id)
            if row is None:
                return
            now = datetime.utcnow()
            row.last_login_time = now
            row.updated_at = now
            session.commit()
