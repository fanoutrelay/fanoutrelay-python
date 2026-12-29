import json

import httpx
import pytest

from fanoutrelay import AsyncFanoutRelay, FanoutRelay, FanoutRelayError


def test_sync_client_lists_sources_and_sends_auth():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer rk_test_xxx"
        assert str(request.url) == "https://hooks.fanoutrelay.com/v1/sources"
        return httpx.Response(200, json={"data": [{"public_id": "src_abc"}]})

    transport = httpx.MockTransport(handler)
    with FanoutRelay(api_key="rk_test_xxx", client=httpx.Client(transport=transport)) as client:
        result = client.list_sources()
    assert result["data"][0]["public_id"] == "src_abc"


def test_ingest_does_not_send_api_key():
    def handler(request: httpx.Request) -> httpx.Response:
        assert "Authorization" not in request.headers
        assert request.url.path == "/v1/ingest/src_abc"
        return httpx.Response(202, json={"id": "evt1", "status": "queued", "deliveries": 1})

    transport = httpx.MockTransport(handler)
    client = FanoutRelay(client=httpx.Client(transport=transport))
    result = client.ingest("src_abc", {"type": "invoice.paid"})
    assert result["id"] == "evt1"


def test_quota_error_shape():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(402, json={"error": "quota_exceeded"})

    transport = httpx.MockTransport(handler)
    client = FanoutRelay(api_key="rk_test_xxx", client=httpx.Client(transport=transport))
    with pytest.raises(FanoutRelayError) as exc:
        client.append_audit_event(tenant_id="t1", action="invoice.export", actor_id="user_42")
    assert exc.value.status == 402
    assert exc.value.code == "quota_exceeded"


def test_download_pdf_bytes():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"%PDF")

    transport = httpx.MockTransport(handler)
    client = FanoutRelay(api_key="rk_test_xxx", client=httpx.Client(transport=transport))
    assert client.download_pdf("pdf1") == b"%PDF"


def test_covers_public_endpoints():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append("{0} {1}".format(request.method, request.url.path))
        if request.url.path.endswith("/file") and "/pdf/" in request.url.path:
            return httpx.Response(200, content=b"%PDF")
        return httpx.Response(200, json={"ok": True, "data": [], "id": "id1", "status": "queued"})

    transport = httpx.MockTransport(handler)
    client = FanoutRelay(
        api_key="rk_test_xxx",
        base_url="https://hooks.example.test",
        client=httpx.Client(transport=transport),
    )
    client.health()
    client.create_source(name="demo")
    client.update_source("s1", enabled=False)
    client.delete_source("s1")
    client.list_endpoints()
    client.create_endpoint(test_inbox=True)
    client.update_endpoint("e1", rotate_secret=True)
    client.delete_endpoint("e1")
    client.ping_endpoint("e1")
    client.list_events(status="dlq", limit=10)
    client.send_event({"ok": True})
    client.get_event_attempts("evt")
    client.replay_event("evt")
    client.replay_dlq_batch(limit=5)
    client.list_alerts()
    client.create_alert(type="webhook", target="https://hooks.example.test/alerts")
    client.update_alert("a1", enabled=False)
    client.delete_alert("a1")
    client.list_test_inbox()
    client.receive_test_inbox("tok", {"ping": True})
    client.list_audit_events(tenant_id="t1")
    client.append_audit_events([{"tenant_id": "t1", "action": "a", "actor_id": "u"}])
    client.get_audit_event("aud1")
    client.verify_audit_chain("t1")
    client.create_audit_export(format="jsonl")
    client.get_audit_export("ex1")
    client.create_pdf(html="<h1>Hi</h1>")
    client.list_pdf_jobs()
    client.get_pdf_job("pdf1")
    client.delete_pdf_job("pdf1")
    client.list_pdf_templates()
    client.create_pdf_template(name="invoice", html="<h1>{{title}}</h1>")
    client.delete_pdf_template("tpl1")
    assert "GET /health" in seen
    assert "POST /v1/events" in seen
    assert "POST /v1/pdf" in seen


@pytest.mark.asyncio
async def test_async_client_create_endpoint():
    def handler(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content.decode("utf-8")) == {"test_inbox": True}
        return httpx.Response(201, json={"id": "ep1", "signing_secret": "whsec_x"})

    transport = httpx.MockTransport(handler)
    async with AsyncFanoutRelay(
        api_key="rk_live_xxx",
        client=httpx.AsyncClient(transport=transport),
    ) as client:
        result = await client.create_endpoint(test_inbox=True)
    assert result["signing_secret"] == "whsec_x"
