from decimal import Decimal

import httpx

from .exceptions import AuthError, BUMUnavailableError, QuotaExhaustedError
from .models import QuotaStatus, RunCostSummary

_INACTIVE_STATUSES = {"paused", "canceled", "cancelled"}


class BillingClient:
    """Async HTTP client for the BUM internal API."""

    def __init__(self, base_url: str, jwt: str, timeout: float = 10.0):
        self._base_url = base_url.rstrip("/")
        self._jwt = jwt
        self._timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._jwt}"}

    async def check_quota(self, org_id: str) -> QuotaStatus:
        """GET /internal/quota/{org_id}

        Raises:
            QuotaExhaustedError: quota <= 0 or subscription paused/canceled
            AuthError: 401 or 403
            BUMUnavailableError: 503 or connection failure
        """
        url = f"{self._base_url}/internal/quota/{org_id}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(url, headers=self._headers())
        except httpx.ConnectError as exc:
            raise BUMUnavailableError(f"BUM unreachable: {exc}") from exc
        except httpx.TimeoutException as exc:
            raise BUMUnavailableError(f"BUM request timed out: {exc}") from exc

        if resp.status_code == 401:
            raise AuthError("Invalid or expired JWT")
        if resp.status_code == 403:
            raise AuthError("Insufficient permissions")
        if resp.status_code == 503:
            raise BUMUnavailableError("BUM returned 503")
        resp.raise_for_status()

        status = QuotaStatus.model_validate(resp.json())

        if status.subscription_status in _INACTIVE_STATUSES:
            raise QuotaExhaustedError(
                f"Subscription {status.subscription_status}",
                quota_remaining_usd=status.quota_remaining_usd,
            )

        if status.quota_remaining_usd <= Decimal("0"):
            raise QuotaExhaustedError(
                "Quota exhausted",
                quota_remaining_usd=status.quota_remaining_usd,
            )

        return status

    async def get_run_cost_summary(
        self,
        source_request_id: str,
        org_id: str,
    ) -> RunCostSummary | None:
        """GET /internal/run-cost/{org_id}/{source_request_id}

        Returns None if BUM has not yet processed the ledger entry.
        Caller should poll with backoff if needed.

        Raises:
            AuthError: 401 or 403
            BUMUnavailableError: 503 or connection failure
        """
        url = f"{self._base_url}/internal/run-cost/{org_id}/{source_request_id}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(url, headers=self._headers())
        except httpx.ConnectError as exc:
            raise BUMUnavailableError(f"BUM unreachable: {exc}") from exc
        except httpx.TimeoutException as exc:
            raise BUMUnavailableError(f"BUM request timed out: {exc}") from exc

        if resp.status_code == 401:
            raise AuthError("Invalid or expired JWT")
        if resp.status_code == 403:
            raise AuthError("Insufficient permissions")
        if resp.status_code == 503:
            raise BUMUnavailableError("BUM returned 503")
        if resp.status_code == 404:
            return None

        resp.raise_for_status()
        return RunCostSummary.model_validate(resp.json())
