from typing import Any, Optional


class FanoutRelayError(Exception):
    def __init__(self, status: int, code: str, message: str, body: Any = None) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.body = body


def error_from_response(status: int, body: Any) -> FanoutRelayError:
    if isinstance(body, dict) and "error" in body:
        error = body.get("error")
        if isinstance(error, str):
            return FanoutRelayError(status, error, error, body)
        if isinstance(error, dict):
            code = str(error.get("code") or "request_failed")
            message = str(error.get("message") or "Request failed with status {0}".format(status))
            return FanoutRelayError(status, code, message, body)
    return FanoutRelayError(status, "request_failed", "Request failed with status {0}".format(status), body)


def require_api_key(api_key: Optional[str]) -> str:
    if not api_key:
        raise FanoutRelayError(401, "unauthorized", "API key is required for this request")
    return api_key
