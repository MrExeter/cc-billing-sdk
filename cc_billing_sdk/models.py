from decimal import Decimal

from pydantic import BaseModel


class QuotaStatus(BaseModel):
    org_id: str
    quota_remaining_usd: Decimal
    quota_limit_usd: Decimal
    subscription_status: str
    is_exhausted: bool
    is_active: bool


class RunCostSummary(BaseModel):
    source_request_id: str
    org_id: str
    raw_cost_usd: Decimal
    customer_price_usd: Decimal
    markup_multiplier: Decimal
    tokens_in: int
    tokens_out: int
    model: str | None
    processed_at: str  # ISO 8601
