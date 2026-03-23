"""认证业务服务模块。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from jwt import ExpiredSignatureError, InvalidTokenError

from ..repositories import TokenRepository, UserRepository
from ..schemas import AuthUser, LoginRequest, LoginResponse, LogoutResponse, RegisterRequest
from ..security import create_access_token, decode_access_token, hash_password, verify_password


@dataclass
class AuthenticatedUser:
    """当前认证用户上下文。"""

    id: int
    username: str
    role: str
    token_jti: str
    token: str


class AuthService:
    """负责注册、登录、登出与 Token 鉴权。"""

    def __init__(
        self,
        user_repository: Optional[UserRepository] = None,
        token_repository: Optional[TokenRepository] = None,
    ) -> None:
        self._user_repository = user_repository or UserRepository()
        self._token_repository = token_repository or TokenRepository()

    def _to_auth_user(self, *, user_id: int) -> AuthUser:
        """将数据库用户转换为认证用户响应。"""
        user_row = self._user_repository.get_by_id(user_id=user_id)
        if user_row is None:
            raise PermissionError("用户不存在。")
        return AuthUser(
            id=int(user_row.id),
            username=user_row.username,
            real_name=user_row.real_name,
            role=user_row.role,
            status=int(user_row.status),
            created_at=user_row.created_at,
        )

    def register(self, payload: RegisterRequest) -> AuthUser:
        """注册新用户。"""
        existing = self._user_repository.get_by_username(username=payload.username)
        if existing is not None:
            raise ValueError("用户名已存在。")

        password_hash = hash_password(payload.password)
        user_row = self._user_repository.create_user(
            username=payload.username,
            password_hash=password_hash,
            real_name=payload.real_name,
            role="patient",
        )
        return AuthUser(
            id=int(user_row.id),
            username=user_row.username,
            real_name=user_row.real_name,
            role=user_row.role,
            status=int(user_row.status),
            created_at=user_row.created_at,
        )

    def login(self, payload: LoginRequest) -> LoginResponse:
        """用户名密码登录并签发 Access Token。"""
        user_row = self._user_repository.get_by_username(username=payload.username)
        if user_row is None:
            raise PermissionError("用户名或密码错误。")
        if not verify_password(payload.password, user_row.password_hash):
            raise PermissionError("用户名或密码错误。")
        if int(user_row.status) != 1:
            raise PermissionError("用户已禁用。")

        token, jti, expires_at = create_access_token(
            user_id=int(user_row.id),
            username=user_row.username,
            role=user_row.role,
        )
        self._token_repository.create_access_token_record(
            user_id=int(user_row.id),
            jti=jti,
            expires_at=expires_at,
        )
        self._user_repository.update_last_login_time(user_id=int(user_row.id))
        return LoginResponse(
            access_token=token,
            token_type="bearer",
            expires_at=expires_at,
            user=AuthUser(
                id=int(user_row.id),
                username=user_row.username,
                real_name=user_row.real_name,
                role=user_row.role,
                status=int(user_row.status),
                created_at=user_row.created_at,
            ),
        )

    def logout(self, *, token_jti: str) -> LogoutResponse:
        """撤销当前 Access Token。"""
        revoked = self._token_repository.revoke_by_jti(jti=token_jti)
        if not revoked:
            raise PermissionError("Token 无效。")
        return LogoutResponse(logged_out=True)

    def authenticate_access_token(self, *, token: str) -> AuthenticatedUser:
        """校验 Access Token 并返回认证用户上下文。"""
        try:
            payload = decode_access_token(token)
        except ExpiredSignatureError as exc:
            raise PermissionError("Token 已过期。") from exc
        except InvalidTokenError as exc:
            raise PermissionError("Token 无效。") from exc

        token_type = str(payload.get("type", ""))
        if token_type != "access":
            raise PermissionError("Token 类型错误。")

        user_id_text = str(payload.get("sub", ""))
        token_jti = str(payload.get("jti", ""))
        if not user_id_text.isdigit():
            raise PermissionError("Token 无效。")
        user_id = int(user_id_text)

        token_row = self._token_repository.get_by_jti(jti=token_jti)
        if token_row is None:
            raise PermissionError("Token 无效。")
        if token_row.revoked_at is not None:
            raise PermissionError("Token 已注销。")
        if token_row.expires_at <= datetime.utcnow():
            raise PermissionError("Token 已过期。")
        if int(token_row.user_id) != user_id:
            raise PermissionError("Token 无效。")

        user_row = self._user_repository.get_by_id(user_id=user_id)
        if user_row is None:
            raise PermissionError("用户不存在。")
        if int(user_row.status) != 1:
            raise PermissionError("用户已禁用。")

        return AuthenticatedUser(
            id=user_id,
            username=user_row.username,
            role=user_row.role,
            token_jti=token_jti,
            token=token,
        )

    def get_current_user(self, *, user_id: int) -> AuthUser:
        """读取当前用户信息。"""
        return self._to_auth_user(user_id=user_id)
