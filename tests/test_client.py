from decimal import Decimal

import pytest
import respx
from httpx import Response

from cc_billing_sdk.client import BillingClient
from cc_billing_sdk.exceptions import AuthError, BUMUnavailableError, QuotaExhaustedError
from cc_billing_sdk.models import QuotaStatus, RunCostSummary

BASE_URL = "https://bum.internal"
JWT = "test.jwt.token"

QUOTA_ACTIVE_PAYLOAD = {
    "org_id": "org-123",
    "quota_remaining_usd": "150.00000",
    "quota_limit_usd": "2000.00000",
    "subscription_status": "active",
    "is_exhausted": False,
    "is_active": True,
}

QUOTA_EXHAUSTED_PAYLOAD = {
    "org_id": "org-123",
    "quota_remaining_usd": "0.00000",
    "quota_limit_usd": "2000.00000",
    "subscription_status": "active",
    "is_exhausted": True,
    "is_active": True,
}

QUOTA_PAUSED_PAYLOAD = {
    "org_id": "org-123",
    "quota_remaining_usd": "50.00000",
    "quota_limit_usd": "2000.00000",
    "subscription_status": "paused",
    "is_exhausted": False,
    "is_active": False,
}

RUN_COST_PAYLOAD = {
    "source_request_id": "req-abc",
    "org_id": "org-123",
    "raw_cost_usd": "0.01234",
    "customer_price_usd": "0.06170",
    "markup_multiplier": "5.0",
    "tokens_in": 1000,
    "tokens_out": 500,
    "model": "claude-sonnet-4-6",
    "processed_at": "2026-05-23T12:00:00Z",
}


@pytest.fixture
def client():
    return BillingClient(base_url=BASE_URL, jwt=JWT)


class TestCheckQuota:
    @respx.mock
    async def test_success(self, client):
        respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(200, json=QUOTA_ACTIVE_PAYLOAD)
        )
        status = await client.check_quota("org-123")
        assert isinstance(status, QuotaStatus)
        assert status.org_id == "org-123"
        assert status.quota_remaining_usd == Decimal("150.00000")
        assert status.is_active is True

    @respx.mock
    async def test_bearer_token_sent(self, client):
        route = respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(200, json=QUOTA_ACTIVE_PAYLOAD)
        )
        await client.check_quota("org-123")
        assert route.calls[0].request.headers["authorization"] == f"Bearer {JWT}"

    @respx.mock
    async def test_quota_exhausted_remaining_zero(self, client):
        respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(200, json=QUOTA_EXHAUSTED_PAYLOAD)
        )
        with pytest.raises(QuotaExhaustedError) as exc_info:
            await client.check_quota("org-123")
        assert exc_info.value.quota_remaining_usd == Decimal("0.00000")

    @respx.mock
    async def test_quota_exhausted_paused_subscription(self, client):
        respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(200, json=QUOTA_PAUSED_PAYLOAD)
        )
        with pytest.raises(QuotaExhaustedError) as exc_info:
            await client.check_quota("org-123")
        assert "paused" in str(exc_info.value)

    @respx.mock
    async def test_quota_exhausted_canceled_subscription(self, client):
        payload = {**QUOTA_PAUSED_PAYLOAD, "subscription_status": "canceled"}
        respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(200, json=payload)
        )
        with pytest.raises(QuotaExhaustedError):
            await client.check_quota("org-123")

    @respx.mock
    async def test_401_raises_auth_error(self, client):
        respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(401)
        )
        with pytest.raises(AuthError):
            await client.check_quota("org-123")

    @respx.mock
    async def test_403_raises_auth_error(self, client):
        respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(403)
        )
        with pytest.raises(AuthError):
            await client.check_quota("org-123")

    @respx.mock
    async def test_503_raises_unavailable(self, client):
        respx.get(f"{BASE_URL}/internal/quota/org-123").mock(
            return_value=Response(503)
        )
        with pytest.raises(BUMUnavailableError):
            await client.check_quota("org-123")


class TestGetRunCostSummary:
    @respx.mock
    async def test_success(self, client):
        respx.get(f"{BASE_URL}/internal/run-cost/org-123/req-abc").mock(
            return_value=Response(200, json=RUN_COST_PAYLOAD)
        )
        result = await client.get_run_cost_summary("req-abc", "org-123")
        assert isinstance(result, RunCostSummary)
        assert result.source_request_id == "req-abc"
        assert result.customer_price_usd == Decimal("0.06170")
        assert result.markup_multiplier == Decimal("5.0")

    @respx.mock
    async def test_not_yet_processed_returns_none(self, client):
        respx.get(f"{BASE_URL}/internal/run-cost/org-123/req-missing").mock(
            return_value=Response(404)
        )
        result = await client.get_run_cost_summary("req-missing", "org-123")
        assert result is None

    @respx.mock
    async def test_401_raises_auth_error(self, client):
        respx.get(f"{BASE_URL}/internal/run-cost/org-123/req-abc").mock(
            return_value=Response(401)
        )
        with pytest.raises(AuthError):
            await client.get_run_cost_summary("req-abc", "org-123")

    @respx.mock
    async def test_503_raises_unavailable(self, client):
        respx.get(f"{BASE_URL}/internal/run-cost/org-123/req-abc").mock(
            return_value=Response(503)
        )
        with pytest.raises(BUMUnavailableError):
            await client.get_run_cost_summary("req-abc", "org-123")

    @respx.mock
    async def test_bearer_token_sent(self, client):
        route = respx.get(f"{BASE_URL}/internal/run-cost/org-123/req-abc").mock(
            return_value=Response(200, json=RUN_COST_PAYLOAD)
        )
        await client.get_run_cost_summary("req-abc", "org-123")
        assert route.calls[0].request.headers["authorization"] == f"Bearer {JWT}"
