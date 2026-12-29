import hashlib
import hmac
import time
from typing import Optional, Union


def _parse_header(header: str) -> dict:
    parts = {}
    for item in header.split(","):
        if "=" not in item:
            continue
        key, value = item.strip().split("=", 1)
        parts[key] = value
    return parts


def _body_text(body: Union[str, bytes]) -> str:
    if isinstance(body, bytes):
        return body.decode("utf-8")
    return body


def sign_webhook_payload(secret: str, timestamp: Union[int, str], body: Union[str, bytes]) -> str:
    payload = "{0}.{1}".format(timestamp, _body_text(body)).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def verify_signature(
    secret: str,
    header: str,
    body: Union[str, bytes],
    now_sec: Optional[int] = None,
    tolerance_sec: int = 300,
) -> bool:
    """Verify `X-Relay-Signature: t=<unix>,v1=<hmac>` over `{timestamp}.{body}`."""
    parts = _parse_header(header)
    timestamp = parts.get("t")
    digest = parts.get("v1")
    if not timestamp or not digest:
        return False
    try:
        ts = int(timestamp)
    except ValueError:
        return False
    now = int(time.time()) if now_sec is None else now_sec
    if abs(now - ts) > tolerance_sec:
        return False
    expected = sign_webhook_payload(secret, timestamp, body)
    return hmac.compare_digest(expected, digest)
