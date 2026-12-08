import base64
import binascii
import json
from datetime import UTC, datetime

from reqai.domain.workspace import CursorPosition


def encode_cursor(cursor: CursorPosition | None) -> str | None:
    if cursor is None:
        return None
    created_at = cursor.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=UTC)
    payload = json.dumps(
        {"created_at": created_at.isoformat(), "id": cursor.id},
        separators=(",", ":"),
    ).encode()
    return base64.urlsafe_b64encode(payload).decode().rstrip("=")


def decode_cursor(value: str | None) -> CursorPosition | None:
    if value is None:
        return None
    try:
        padded = value + "=" * (-len(value) % 4)
        payload = json.loads(base64.b64decode(padded, altchars=b"-_", validate=True))
        created_at = datetime.fromisoformat(payload["created_at"])
        identifier = payload["id"]
        if created_at.tzinfo is None or not isinstance(identifier, str) or not identifier:
            raise ValueError("Cursor fields are invalid.")
    except (binascii.Error, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Cursor is invalid.") from exc
    return CursorPosition(created_at=created_at, id=identifier)
