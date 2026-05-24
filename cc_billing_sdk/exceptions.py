from decimal import Decimal


class BUMError(Exception):
    """Base exception for all BUM SDK errors."""


class QuotaExhaustedError(BUMError):
    """Raised when quota is exhausted or subscription is not active."""

    def __init__(self, message: str, quota_remaining_usd: Decimal = Decimal("0")):
        super().__init__(message)
        self.quota_remaining_usd = quota_remaining_usd


class AuthError(BUMError):
    """Raised on 401/403 responses."""


class BUMUnavailableError(BUMError):
    """Raised on 503 or connection failure."""
