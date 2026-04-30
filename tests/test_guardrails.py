from app.guardrails.permissions import check_permission
from app.guardrails.pii_masking import mask_pii


def test_mask_pii_email():
    assert "[EMAIL_MASKED]" in mask_pii("Contact john@example.com please")


def test_mask_pii_phone():
    assert "[PHONE_MASKED]" in mask_pii("Call 415-555-0101 today")


def test_mask_pii_idempotent_for_clean_text():
    text = "no PII here"
    assert mask_pii(text) == text


def test_permission_blocks_unconfirmed_write():
    decision = check_permission("write", {"user_confirmed": False})
    assert decision.allowed is False


def test_permission_allows_confirmed_write():
    decision = check_permission("write", {"user_confirmed": True})
    assert decision.allowed is True


def test_permission_allows_read():
    decision = check_permission("read", {})
    assert decision.allowed is True
