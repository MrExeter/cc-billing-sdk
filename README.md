# cc-billing-sdk

Python SDK for the Commander Coconut BUM (Billing, Usage & Metering) service.

Platform apps use this SDK to interact with BUM. Never access BUM's DynamoDB tables directly.

## Installation

```bash
pip install git+https://github.com/MrExeter/cc-billing-sdk.git@v1.0.0
```

## Requirements

- Python 3.12+
- `httpx>=0.27`
- `pydantic>=2.7`

---

## Usage

### Pre-flight quota check

Call this before starting a research run to verify the org has available quota.

```python
import asyncio
from cc_billing_sdk import BillingClient, QuotaExhaustedError, AuthError

async def preflight(org_id: str, jwt: str) -> None:
    client = BillingClient(
        base_url="https://your-bum-endpoint",
        jwt=jwt,
    )
    try:
        status = await client.check_quota(org_id)
        print(f"Quota OK — remaining: ${status.quota_remaining_usd}")
    except QuotaExhaustedError as e:
        print(f"Quota exhausted or subscription inactive: {e}")
        print(f"Remaining: ${e.quota_remaining_usd}")
        raise
    except AuthError as e:
        print(f"Auth failure: {e}")
        raise

asyncio.run(preflight("org-123", "your.jwt.token"))
```

---

### Retrieve run cost summary (with polling)

BUM writes `run_cost_summary` asynchronously after processing the ledger entry.
Poll with backoff — the result may be `None` immediately after the run completes.

```python
import asyncio
from cc_billing_sdk import BillingClient, RunCostSummary, BUMUnavailableError

async def fetch_run_cost(
    source_request_id: str,
    org_id: str,
    jwt: str,
    max_attempts: int = 10,
    initial_delay: float = 1.0,
) -> RunCostSummary | None:
    client = BillingClient(base_url="https://your-bum-endpoint", jwt=jwt)
    delay = initial_delay

    for attempt in range(max_attempts):
        try:
            result = await client.get_run_cost_summary(source_request_id, org_id)
            if result is not None:
                return result
            print(f"Not yet processed, retrying in {delay}s (attempt {attempt + 1})")
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30.0)  # cap at 30s
        except BUMUnavailableError as e:
            print(f"BUM unavailable: {e}, retrying...")
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30.0)

    return None  # timed out

asyncio.run(fetch_run_cost("req-abc-123", "org-123", "your.jwt.token"))
```

---

### Exception handling

```python
from cc_billing_sdk import (
    BillingClient,
    BUMError,
    QuotaExhaustedError,
    AuthError,
    BUMUnavailableError,
)

async def example(jwt: str) -> None:
    client = BillingClient(base_url="https://your-bum-endpoint", jwt=jwt)

    try:
        status = await client.check_quota("org-123")
    except QuotaExhaustedError as e:
        # Quota <= 0 or subscription paused/canceled
        # e.quota_remaining_usd is always available
        ...
    except AuthError:
        # 401 (invalid/expired JWT) or 403 (insufficient permissions)
        ...
    except BUMUnavailableError:
        # 503 or connection failure — retry with backoff
        ...
    except BUMError:
        # Catch-all for any other BUM SDK error
        ...
```

---

## Models

### `QuotaStatus`

| Field | Type | Description |
|---|---|---|
| `org_id` | `str` | Organisation ID |
| `quota_remaining_usd` | `Decimal` | Credits remaining this period |
| `quota_limit_usd` | `Decimal` | Total credits for the period |
| `subscription_status` | `str` | `active`, `paused`, `canceled`, etc. |
| `is_exhausted` | `bool` | True when quota <= 0 |
| `is_active` | `bool` | False when paused or canceled |

### `RunCostSummary`

| Field | Type | Description |
|---|---|---|
| `source_request_id` | `str` | Run identifier (from Atlas) |
| `org_id` | `str` | Organisation ID |
| `raw_cost_usd` | `Decimal` | Raw LLM cost before markup |
| `customer_price_usd` | `Decimal` | `raw_cost_usd × markup_multiplier` |
| `markup_multiplier` | `Decimal` | Applied markup (from BUM registry) |
| `tokens_in` | `int` | Input tokens consumed |
| `tokens_out` | `int` | Output tokens generated |
| `model` | `str \| None` | Model identifier |
| `processed_at` | `str` | ISO 8601 UTC timestamp |

---

## Development

```bash
pip install -e ".[dev]"
pytest
```
