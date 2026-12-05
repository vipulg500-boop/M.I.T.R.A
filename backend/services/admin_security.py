import os
import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader


admin_key_header = APIKeyHeader(
    name="X-Admin-Key",
    auto_error=False,
)


def require_admin(
    api_key: str | None = Security(admin_key_header),
):
    expected_key = os.getenv("SMART_DOCS_ADMIN_KEY")

    if not expected_key or len(expected_key) < 32:
        raise HTTPException(
            status_code=503,
            detail="Administrative access is not configured.",
        )

    if not api_key or not secrets.compare_digest(
        api_key,
        expected_key,
    ):
        raise HTTPException(
            status_code=403,
            detail="Administrative access required.",
        )