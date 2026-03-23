"""用户管理业务服务模块。"""

from __future__ import annotations

from typing import Optional

from ..models import SysUserModel
from ..repositories import UserRepository
from ..schemas import UserCreateRequest, UserInfo, UserUpdateRequest
from ..security import hash_password


class UserService:
    """负责管理员用户 CRUD 业务编排。"""

    def __init__(self, user_repository: Optional[UserRepository] = None) -> None:
        self._user_repository = user_repository or UserRepository()

    @staticmethod
    def _to_user_info(user_row: SysUserModel) -> UserInfo:
        """将用户实体转换为响应模型。"""
        return UserInfo(
            id=int(user_row.id),
            username=user_row.username,
            real_name=user_row.real_name,
            role=user_row.role,
            status=int(user_row.status),
            last_login_time=user_row.last_login_time,
            created_at=user_row.created_at,
            updated_at=user_row.updated_at,
        )

    def create_user(self, payload: UserCreateRequest) -> UserInfo:
        """创建用户。"""
        existing = self._user_repository.get_by_username(username=payload.username)
        if existing is not None:
            raise ValueError("用户名已存在。")

        password_hash = hash_password(payload.password)
        row = self._user_repository.create_user(
            username=payload.username,
            password_hash=password_hash,
            real_name=payload.real_name,
            role=payload.role,
            status=payload.status,
        )
        return self._to_user_info(row)

    def list_users(self) -> list[UserInfo]:
        """查询用户列表。"""
        rows = self._user_repository.list_users()
        return [self._to_user_info(row) for row in rows]

    def get_user(self, user_id: int) -> Optional[UserInfo]:
        """按 ID 查询用户。"""
        row = self._user_repository.get_by_id(user_id=user_id)
        if row is None:
            return None
        return self._to_user_info(row)

    def update_user(self, user_id: int, payload: UserUpdateRequest) -> Optional[UserInfo]:
        """按 ID 更新用户。"""
        existing_user = self._user_repository.get_by_id(user_id=user_id)
        if existing_user is None:
            return None

        update_fields = payload.model_dump(exclude_unset=True)
        username = update_fields.get("username")
        if isinstance(username, str):
            duplicated = self._user_repository.get_by_username(username=username)
            if duplicated is not None and int(duplicated.id) != user_id:
                raise ValueError("用户名已存在。")

        password = update_fields.pop("password", None)
        if isinstance(password, str):
            update_fields["password_hash"] = hash_password(password)

        row = self._user_repository.update_user_fields(
            user_id=user_id,
            fields=update_fields,
        )
        if row is None:
            return None
        return self._to_user_info(row)

    def delete_user(self, user_id: int) -> bool:
        """按 ID 删除用户。"""
        return self._user_repository.delete_user(user_id=user_id)
