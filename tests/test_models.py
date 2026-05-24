from decimal import Decimal

import pytest
from pydantic import ValidationError

from cc_billing_sdk.models import QuotaStatus, RunCostSummary


class TestQuotaStatus:
    def test_valid(self):
        qs = QuotaStatus(
            org_id="org-123",
            quota_remaining_usd=Decimal("150.00000"),
            quota_limit_usd=Decimal("2000.00000"),
            subscription_status="active",
            is_exhausted=False,
            is_active=True,
        )
        assert qs.quota_remaining_usd == Decimal("150.00000")
        assert qs.is_active is True

    def test_decimal_from_string(self):
        qs = QuotaStatus.model_validate({
            "org_id": "org-123",
            "quota_remaining_usd": "99.50000",
            "quota_limit_usd": "2000.00000",
            "subscription_status": "active",
            "is_exhausted": False,
            "is_active": True,
        })
        assert isinstance(qs.quota_remaining_usd, Decimal)

    def test_missing_required_field(self):
        with pytest.raises(ValidationError):
            QuotaStatus.model_validate({
                "quota_remaining_usd": "99.50000",
                "quota_limit_usd": "2000.00000",
                "subscription_status": "active",
                "is_exhausted": False,
                "is_active": True,
            })

    def test_exhausted_state(self):
        qs = QuotaStatus(
            org_id="org-456",
            quota_remaining_usd=Decimal("0"),
            quota_limit_usd=Decimal("2000.00000"),
            subscription_status="active",
            is_exhausted=True,
            is_active=True,
        )
        assert qs.is_exhausted is True
        assert qs.quota_remaining_usd == Decimal("0")


class TestRunCostSummary:
    def test_valid(self):
        rcs = RunCostSummary(
            source_request_id="req-abc",
            org_id="org-123",
            raw_cost_usd=Decimal("0.01234"),
            customer_price_usd=Decimal("0.06170"),
            markup_multiplier=Decimal("5.0"),
            tokens_in=1000,
            tokens_out=500,
            model="claude-sonnet-4-6",
            processed_at="2026-05-23T12:00:00Z",
        )
        assert rcs.markup_multiplier == Decimal("5.0")
        assert rcs.model == "claude-sonnet-4-6"

    def test_model_none(self):
        rcs = RunCostSummary.model_validate({
            "source_request_id": "req-abc",
            "org_id": "org-123",
            "raw_cost_usd": "0.01234",
            "customer_price_usd": "0.06170",
            "markup_multiplier": "5.0",
            "tokens_in": 1000,
            "tokens_out": 500,
            "model": None,
            "processed_at": "2026-05-23T12:00:00Z",
        })
        assert rcs.model is None

    def test_decimal_fields_not_float(self):
        rcs = RunCostSummary.model_validate({
            "source_request_id": "req-abc",
            "org_id": "org-123",
            "raw_cost_usd": "0.01234",
            "customer_price_usd": "0.06170",
            "markup_multiplier": "5.0",
            "tokens_in": 100,
            "tokens_out": 50,
            "model": None,
            "processed_at": "2026-05-23T12:00:00Z",
        })
        assert isinstance(rcs.raw_cost_usd, Decimal)
        assert isinstance(rcs.customer_price_usd, Decimal)
        assert isinstance(rcs.markup_multiplier, Decimal)

    def test_missing_required_field(self):
        with pytest.raises(ValidationError):
            RunCostSummary.model_validate({
                "source_request_id": "req-abc",
                "org_id": "org-123",
            })
