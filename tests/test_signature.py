from fanoutrelay import sign_webhook_payload, verify_signature


def test_verify_signature_accepts_valid_header():
    secret = "whsec_test_secret"
    body = '{"type":"invoice.paid"}'
    timestamp = 1767000000
    digest = sign_webhook_payload(secret, timestamp, body)
    header = "t={0},v1={1}".format(timestamp, digest)
    assert verify_signature(secret, header, body, now_sec=timestamp + 10) is True


def test_verify_signature_rejects_tampering_and_expiry():
    secret = "whsec_test_secret"
    body = '{"ok":true}'
    timestamp = 1767000000
    digest = sign_webhook_payload(secret, timestamp, body)
    header = "t={0},v1={1}".format(timestamp, digest)
    assert verify_signature(secret, header, '{"ok":false}', now_sec=timestamp) is False
    assert verify_signature(secret, header, body, now_sec=timestamp + 301) is False
    assert verify_signature(secret, "v1=abc", body, now_sec=timestamp) is False
