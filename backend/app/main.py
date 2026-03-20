from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

# Support two common dev run modes:
# 1) Uvicorn import (recommended): `uvicorn app.main:app --app-dir backend`
# 2) Direct script execution:       `python backend/app/main.py`
#
# When running as a script, relative imports (e.g. `from .api import router`) fail
# because there's no parent package. We add `backend/` to sys.path and import
# using the package name (`app.*`) instead.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from app.api import router  # noqa: E402
    from app.db import init_db  # noqa: E402
except ModuleNotFoundError:  # pragma: no cover
    from .api import router  # type: ignore  # noqa: E402
    from .db import init_db  # type: ignore  # noqa: E402

app = FastAPI(title="Medical Agent Prototype")
app.include_router(router)


@app.on_event("startup")
def startup_event() -> None:
    init_db()


@app.get("/")
def index() -> dict[str, str]:
    return {
        "name": "Medical Agent Prototype API",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


def _utc_timestamp() -> str:
    return datetime.utcnow().isoformat() + "Z"


def _error_payload(
    request: Request,
    code: str,
    message: str,
    details: Optional[dict] = None,
    field_violations: Optional[list[dict]] = None,
    retryable: bool = False,
) -> dict:
    request_id = getattr(request.state, "request_id", None) or str(uuid4())
    return {
        "success": False,
        "meta": {
            "request_id": request_id,
            "timestamp": _utc_timestamp(),
        },
        "data": None,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
            "field_violations": field_violations or [],
            "retryable": retryable,
        },
    }


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-Id") or str(uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    return response


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(request: Request, exc: StarletteHTTPException):
    status_to_code = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
        422: "VALIDATION_ERROR",
        429: "TOO_MANY_REQUESTS",
        500: "INTERNAL_SERVER_ERROR",
    }
    code = status_to_code.get(exc.status_code, "HTTP_ERROR")
    detail = exc.detail

    if isinstance(detail, dict):
        message = str(detail.get("message") or detail.get("detail") or code)
        details = detail
    else:
        message = str(detail) if detail else code
        details = {"detail": message}

    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(
            request=request,
            code=code,
            message=message,
            details=details,
            retryable=False,
        ),
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    violations = []
    for item in exc.errors():
        loc = item.get("loc", [])
        field = ".".join(str(v) for v in loc if v != "body")
        violations.append(
            {
                "field": field or "body",
                "message": item.get("msg", "invalid input"),
                "code": item.get("type"),
            }
        )

    return JSONResponse(
        status_code=422,
        content=_error_payload(
            request=request,
            code="VALIDATION_ERROR",
            message="Request validation failed",
            details={"error_count": len(violations)},
            field_violations=violations,
            retryable=False,
        ),
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=_error_payload(
            request=request,
            code="INTERNAL_SERVER_ERROR",
            message="Unexpected server error",
            details={"exception": exc.__class__.__name__},
            retryable=True,
        ),
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
