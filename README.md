# FanoutRelay Python SDK

Official Python client for [FanoutRelay](https://fanoutrelay.com): webhook router, audit logs API, and HTML-to-PDF API.

- Docs: [https://fanoutrelay.com/docs](https://fanoutrelay.com/docs)
- Pricing: [https://fanoutrelay.com/pricing](https://fanoutrelay.com/pricing)
- Support: [https://fanoutrelay.com/contact](https://fanoutrelay.com/contact)

Requires Python 3.9+. Uses `httpx`. Includes sync and async clients.

## Install

```bash
pip install fanoutrelay
```

## Quickstart

Create an API key at [https://fanoutrelay.com/app/keys](https://fanoutrelay.com/app/keys). Keys start with `rk_live_` or `rk_test_`.

```python
import os
from fanoutrelay import FanoutRelay, verify_signature

client = FanoutRelay(api_key=os.environ["FANOUTRELAY_API_KEY"])

endpoint = client.create_endpoint(test_inbox=True)
source = client.create_source(name="quickstart", provider="generic")
accepted = client.ingest(source["public_id"], {"type": "invoice.paid", "id": "evt_123"})
attempts = client.get_event_attempts(accepted["id"])

audit = client.append_audit_event(
    tenant_id="t1",
    action="invoice.export",
    actor_id="user_42",
)

job = client.create_pdf(html="<h1>Invoice</h1><p>Paid</p>")
client.wait_for_pdf(job["id"])
pdf = client.download_pdf(job["id"])

valid = verify_signature(
    endpoint["signing_secret"],
    "t=1767000000,v1=replace_me",
    '{"type":"invoice.paid"}',
)
```

## Async

```python
import os
from fanoutrelay import AsyncFanoutRelay

async with AsyncFanoutRelay(api_key=os.environ["FANOUTRELAY_API_KEY"]) as client:
    sources = await client.list_sources()
```

Outbound deliveries include `X-Relay-Signature: t=<unix>,v1=<hmac>`. HMAC-SHA256 is computed over `{timestamp}.{body}` with the endpoint `signing_secret`. Default tolerance is 300 seconds.

## Español

SDK oficial de FanoutRelay para Python 3.9+. Instala `fanoutrelay` y usa el cliente síncrono o asíncrono. Documentación: [https://fanoutrelay.com/docs](https://fanoutrelay.com/docs). Precios: [https://fanoutrelay.com/pricing](https://fanoutrelay.com/pricing).

## License

MIT © FanoutRelay
