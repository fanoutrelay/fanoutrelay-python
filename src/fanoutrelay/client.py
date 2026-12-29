from typing import Any, Dict, Mapping, Optional
from urllib.parse import quote

import httpx

from .errors import FanoutRelayError, error_from_response, require_api_key

DEFAULT_BASE_URL = "https://hooks.fanoutrelay.com"
JsonDict = Dict[str, Any]


def _clean_query(query: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    if not query:
        return {}
    cleaned = {}
    for key, value in query.items():
        if value is None or value == "":
            continue
        cleaned[key] = value
    return cleaned


def _encode_id(value: str) -> str:
    return quote(value, safe="")


class _Base:
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _headers(self, auth: bool, extra: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
        headers = dict(extra or {})
        if auth:
            headers["Authorization"] = "Bearer {0}".format(require_api_key(self.api_key))
        return headers

    def _url(self, path: str) -> str:
        return "{0}{1}".format(self.base_url, path)


def _parse_json(response: httpx.Response) -> Any:
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        return response.text


def _raise_for_status(response: httpx.Response) -> None:
    if response.is_success:
        return
    raise error_from_response(response.status_code, _parse_json(response))


class FanoutRelay(_Base):
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(api_key=api_key, base_url=base_url, timeout=timeout)
        self._client = client or httpx.Client(timeout=timeout)
        self._owns_client = client is None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "FanoutRelay":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        json: Any = None,
        headers: Optional[Mapping[str, str]] = None,
        auth: bool = True,
        raw: bool = False,
    ) -> Any:
        response = self._client.request(
            method,
            self._url(path),
            params=_clean_query(query),
            json=json,
            headers=self._headers(auth, headers),
        )
        if raw:
            _raise_for_status(response)
            return response.content
        _raise_for_status(response)
        return _parse_json(response)

    def health(self) -> JsonDict:
        return self.request("GET", "/health", auth=False)

    def ingest(
        self,
        source_id: str,
        payload: Any,
        stripe_signature: Optional[str] = None,
        shopify_hmac: Optional[str] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> JsonDict:
        extra = dict(headers or {})
        if stripe_signature:
            extra["stripe-signature"] = stripe_signature
        if shopify_hmac:
            extra["x-shopify-hmac-sha256"] = shopify_hmac
        return self.request(
            "POST",
            "/v1/ingest/{0}".format(_encode_id(source_id)),
            json=payload,
            headers=extra,
            auth=False,
        )

    def list_sources(self) -> JsonDict:
        return self.request("GET", "/v1/sources")

    def create_source(self, **fields: Any) -> JsonDict:
        return self.request("POST", "/v1/sources", json=fields)

    def update_source(self, source_id: str, **fields: Any) -> JsonDict:
        return self.request("PATCH", "/v1/sources/{0}".format(_encode_id(source_id)), json=fields)

    def delete_source(self, source_id: str) -> JsonDict:
        return self.request("DELETE", "/v1/sources/{0}".format(_encode_id(source_id)))

    def list_endpoints(self) -> JsonDict:
        return self.request("GET", "/v1/endpoints")

    def create_endpoint(self, **fields: Any) -> JsonDict:
        return self.request("POST", "/v1/endpoints", json=fields)

    def update_endpoint(self, endpoint_id: str, **fields: Any) -> JsonDict:
        return self.request("PATCH", "/v1/endpoints/{0}".format(_encode_id(endpoint_id)), json=fields)

    def delete_endpoint(self, endpoint_id: str) -> JsonDict:
        return self.request("DELETE", "/v1/endpoints/{0}".format(_encode_id(endpoint_id)))

    def ping_endpoint(self, endpoint_id: str) -> JsonDict:
        return self.request("POST", "/v1/endpoints/{0}/ping".format(_encode_id(endpoint_id)))

    def list_events(self, **query: Any) -> JsonDict:
        return self.request("GET", "/v1/events", query=query)

    def send_event(
        self,
        payload: Any,
        endpoint_ids: Optional[Any] = None,
        idempotency_key: Optional[str] = None,
    ) -> JsonDict:
        body: JsonDict = {"payload": payload}
        if endpoint_ids is not None:
            body["endpoint_ids"] = endpoint_ids
        if idempotency_key is not None:
            body["idempotency_key"] = idempotency_key
        return self.request("POST", "/v1/events", json=body)

    def get_event_attempts(self, event_id: str) -> JsonDict:
        return self.request("GET", "/v1/events/{0}/attempts".format(_encode_id(event_id)))

    def replay_event(self, event_id: str) -> JsonDict:
        return self.request("POST", "/v1/events/{0}/replay".format(_encode_id(event_id)))

    def replay_dlq_batch(self, **fields: Any) -> JsonDict:
        return self.request("POST", "/v1/dlq/replay-batch", json=fields)

    def list_alerts(self) -> JsonDict:
        return self.request("GET", "/v1/alerts")

    def create_alert(self, **fields: Any) -> JsonDict:
        return self.request("POST", "/v1/alerts", json=fields)

    def update_alert(self, alert_id: str, **fields: Any) -> JsonDict:
        return self.request("PATCH", "/v1/alerts/{0}".format(_encode_id(alert_id)), json=fields)

    def delete_alert(self, alert_id: str) -> JsonDict:
        return self.request("DELETE", "/v1/alerts/{0}".format(_encode_id(alert_id)))

    def list_test_inbox(self) -> JsonDict:
        return self.request("GET", "/v1/test-inbox")

    def receive_test_inbox(self, token: str, payload: Any) -> JsonDict:
        return self.request("POST", "/v1/test-inbox/{0}".format(_encode_id(token)), json=payload, auth=False)

    def append_audit_event(self, idempotency_key: Optional[str] = None, **fields: Any) -> JsonDict:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self.request("POST", "/v1/audit/events", json=fields, headers=headers)

    def list_audit_events(self, **query: Any) -> JsonDict:
        return self.request("GET", "/v1/audit/events", query=query)

    def append_audit_events(self, events: Any) -> JsonDict:
        return self.request("POST", "/v1/audit/events/batch", json={"events": events})

    def get_audit_event(self, event_id: str) -> JsonDict:
        return self.request("GET", "/v1/audit/events/{0}".format(_encode_id(event_id)))

    def verify_audit_chain(self, tenant_id: str) -> JsonDict:
        return self.request("GET", "/v1/audit/verify", query={"tenant_id": tenant_id})

    def create_audit_export(self, **fields: Any) -> JsonDict:
        return self.request("POST", "/v1/audit/exports", json=fields)

    def get_audit_export(self, export_id: str) -> JsonDict:
        return self.request("GET", "/v1/audit/exports/{0}".format(_encode_id(export_id)))

    def download_audit_export(self, download_url: str) -> str:
        response = self._client.get(download_url)
        _raise_for_status(response)
        return response.text

    def create_pdf(self, **fields: Any) -> JsonDict:
        return self.request("POST", "/v1/pdf", json=fields)

    def list_pdf_jobs(self) -> JsonDict:
        return self.request("GET", "/v1/pdf")

    def get_pdf_job(self, job_id: str) -> JsonDict:
        return self.request("GET", "/v1/pdf/{0}".format(_encode_id(job_id)))

    def delete_pdf_job(self, job_id: str) -> JsonDict:
        return self.request("DELETE", "/v1/pdf/{0}".format(_encode_id(job_id)))

    def download_pdf(self, job_id: str) -> bytes:
        return self.request("GET", "/v1/pdf/{0}/file".format(_encode_id(job_id)), raw=True)

    def list_pdf_templates(self) -> JsonDict:
        return self.request("GET", "/v1/pdf/templates")

    def create_pdf_template(self, **fields: Any) -> JsonDict:
        return self.request("POST", "/v1/pdf/templates", json=fields)

    def delete_pdf_template(self, template_id: str) -> JsonDict:
        return self.request("DELETE", "/v1/pdf/templates/{0}".format(_encode_id(template_id)))

    def wait_for_pdf(self, job_id: str, timeout: float = 30.0, interval: float = 1.0) -> JsonDict:
        import time

        deadline = time.time() + timeout
        while time.time() <= deadline:
            job = self.get_pdf_job(job_id)
            status = job.get("status")
            if status == "ready":
                return job
            if status == "failed":
                raise FanoutRelayError(409, "pdf_failed", str(job.get("error") or "PDF job failed"), job)
            time.sleep(interval)
        raise FanoutRelayError(408, "pdf_timeout", "PDF job did not become ready in time", {"id": job_id})


class AsyncFanoutRelay(_Base):
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        super().__init__(api_key=api_key, base_url=base_url, timeout=timeout)
        self._client = client or httpx.AsyncClient(timeout=timeout)
        self._owns_client = client is None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> "AsyncFanoutRelay":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()

    async def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        json: Any = None,
        headers: Optional[Mapping[str, str]] = None,
        auth: bool = True,
        raw: bool = False,
    ) -> Any:
        response = await self._client.request(
            method,
            self._url(path),
            params=_clean_query(query),
            json=json,
            headers=self._headers(auth, headers),
        )
        if raw:
            _raise_for_status(response)
            return response.content
        _raise_for_status(response)
        return _parse_json(response)

    async def health(self) -> JsonDict:
        return await self.request("GET", "/health", auth=False)

    async def ingest(
        self,
        source_id: str,
        payload: Any,
        stripe_signature: Optional[str] = None,
        shopify_hmac: Optional[str] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> JsonDict:
        extra = dict(headers or {})
        if stripe_signature:
            extra["stripe-signature"] = stripe_signature
        if shopify_hmac:
            extra["x-shopify-hmac-sha256"] = shopify_hmac
        return await self.request(
            "POST",
            "/v1/ingest/{0}".format(_encode_id(source_id)),
            json=payload,
            headers=extra,
            auth=False,
        )

    async def list_sources(self) -> JsonDict:
        return await self.request("GET", "/v1/sources")

    async def create_source(self, **fields: Any) -> JsonDict:
        return await self.request("POST", "/v1/sources", json=fields)

    async def update_source(self, source_id: str, **fields: Any) -> JsonDict:
        return await self.request("PATCH", "/v1/sources/{0}".format(_encode_id(source_id)), json=fields)

    async def delete_source(self, source_id: str) -> JsonDict:
        return await self.request("DELETE", "/v1/sources/{0}".format(_encode_id(source_id)))

    async def list_endpoints(self) -> JsonDict:
        return await self.request("GET", "/v1/endpoints")

    async def create_endpoint(self, **fields: Any) -> JsonDict:
        return await self.request("POST", "/v1/endpoints", json=fields)

    async def update_endpoint(self, endpoint_id: str, **fields: Any) -> JsonDict:
        return await self.request("PATCH", "/v1/endpoints/{0}".format(_encode_id(endpoint_id)), json=fields)

    async def delete_endpoint(self, endpoint_id: str) -> JsonDict:
        return await self.request("DELETE", "/v1/endpoints/{0}".format(_encode_id(endpoint_id)))

    async def ping_endpoint(self, endpoint_id: str) -> JsonDict:
        return await self.request("POST", "/v1/endpoints/{0}/ping".format(_encode_id(endpoint_id)))

    async def list_events(self, **query: Any) -> JsonDict:
        return await self.request("GET", "/v1/events", query=query)

    async def send_event(
        self,
        payload: Any,
        endpoint_ids: Optional[Any] = None,
        idempotency_key: Optional[str] = None,
    ) -> JsonDict:
        body: JsonDict = {"payload": payload}
        if endpoint_ids is not None:
            body["endpoint_ids"] = endpoint_ids
        if idempotency_key is not None:
            body["idempotency_key"] = idempotency_key
        return await self.request("POST", "/v1/events", json=body)

    async def get_event_attempts(self, event_id: str) -> JsonDict:
        return await self.request("GET", "/v1/events/{0}/attempts".format(_encode_id(event_id)))

    async def replay_event(self, event_id: str) -> JsonDict:
        return await self.request("POST", "/v1/events/{0}/replay".format(_encode_id(event_id)))

    async def replay_dlq_batch(self, **fields: Any) -> JsonDict:
        return await self.request("POST", "/v1/dlq/replay-batch", json=fields)

    async def list_alerts(self) -> JsonDict:
        return await self.request("GET", "/v1/alerts")

    async def create_alert(self, **fields: Any) -> JsonDict:
        return await self.request("POST", "/v1/alerts", json=fields)

    async def update_alert(self, alert_id: str, **fields: Any) -> JsonDict:
        return await self.request("PATCH", "/v1/alerts/{0}".format(_encode_id(alert_id)), json=fields)

    async def delete_alert(self, alert_id: str) -> JsonDict:
        return await self.request("DELETE", "/v1/alerts/{0}".format(_encode_id(alert_id)))

    async def list_test_inbox(self) -> JsonDict:
        return await self.request("GET", "/v1/test-inbox")

    async def receive_test_inbox(self, token: str, payload: Any) -> JsonDict:
        return await self.request(
            "POST",
            "/v1/test-inbox/{0}".format(_encode_id(token)),
            json=payload,
            auth=False,
        )

    async def append_audit_event(self, idempotency_key: Optional[str] = None, **fields: Any) -> JsonDict:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return await self.request("POST", "/v1/audit/events", json=fields, headers=headers)

    async def list_audit_events(self, **query: Any) -> JsonDict:
        return await self.request("GET", "/v1/audit/events", query=query)

    async def append_audit_events(self, events: Any) -> JsonDict:
        return await self.request("POST", "/v1/audit/events/batch", json={"events": events})

    async def get_audit_event(self, event_id: str) -> JsonDict:
        return await self.request("GET", "/v1/audit/events/{0}".format(_encode_id(event_id)))

    async def verify_audit_chain(self, tenant_id: str) -> JsonDict:
        return await self.request("GET", "/v1/audit/verify", query={"tenant_id": tenant_id})

    async def create_audit_export(self, **fields: Any) -> JsonDict:
        return await self.request("POST", "/v1/audit/exports", json=fields)

    async def get_audit_export(self, export_id: str) -> JsonDict:
        return await self.request("GET", "/v1/audit/exports/{0}".format(_encode_id(export_id)))

    async def download_audit_export(self, download_url: str) -> str:
        response = await self._client.get(download_url)
        _raise_for_status(response)
        return response.text

    async def create_pdf(self, **fields: Any) -> JsonDict:
        return await self.request("POST", "/v1/pdf", json=fields)

    async def list_pdf_jobs(self) -> JsonDict:
        return await self.request("GET", "/v1/pdf")

    async def get_pdf_job(self, job_id: str) -> JsonDict:
        return await self.request("GET", "/v1/pdf/{0}".format(_encode_id(job_id)))

    async def delete_pdf_job(self, job_id: str) -> JsonDict:
        return await self.request("DELETE", "/v1/pdf/{0}".format(_encode_id(job_id)))

    async def download_pdf(self, job_id: str) -> bytes:
        return await self.request("GET", "/v1/pdf/{0}/file".format(_encode_id(job_id)), raw=True)

    async def list_pdf_templates(self) -> JsonDict:
        return await self.request("GET", "/v1/pdf/templates")

    async def create_pdf_template(self, **fields: Any) -> JsonDict:
        return await self.request("POST", "/v1/pdf/templates", json=fields)

    async def delete_pdf_template(self, template_id: str) -> JsonDict:
        return await self.request("DELETE", "/v1/pdf/templates/{0}".format(_encode_id(template_id)))

    async def wait_for_pdf(self, job_id: str, timeout: float = 30.0, interval: float = 1.0) -> JsonDict:
        import asyncio
        import time

        deadline = time.time() + timeout
        while time.time() <= deadline:
            job = await self.get_pdf_job(job_id)
            status = job.get("status")
            if status == "ready":
                return job
            if status == "failed":
                raise FanoutRelayError(409, "pdf_failed", str(job.get("error") or "PDF job failed"), job)
            await asyncio.sleep(interval)
        raise FanoutRelayError(408, "pdf_timeout", "PDF job did not become ready in time", {"id": job_id})
