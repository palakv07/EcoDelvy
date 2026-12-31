"""API key check, active only when API_KEY is set."""

import secrets
from typing import Optional

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from ..config import get_settings

api_key_header = APIKeyHeader(name="api-key", auto_error=False)


def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> None:
    expected = get_settings().api_key
    if not expected:
        return
    if not api_key or not secrets.compare_digest(api_key.encode(), expected.encode()):
        raise HTTPException(401, "Invalid API key" if api_key else
                            "Missing API key. Send it in the 'api-key' header.")
