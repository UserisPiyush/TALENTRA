"""Provider interfaces. Real providers are injected through configuration; never store card data."""
from dataclasses import dataclass
from typing import Protocol

@dataclass
class CheckoutResult:
    provider_order_ref: str
    checkout_url: str | None = None

class PaymentGateway(Protocol):
    def create_order(self, *, amount_minor: int, currency: str, idempotency_key: str) -> CheckoutResult: ...
    def verify_webhook(self, *, raw_body: bytes, signature: str) -> bool: ...

class MockPaymentGateway:
    """Local-only adapter. It cannot charge a real payment method."""
    def create_order(self, *, amount_minor: int, currency: str, idempotency_key: str) -> CheckoutResult:
        return CheckoutResult(provider_order_ref=f"mock_{idempotency_key}")
    def verify_webhook(self, *, raw_body: bytes, signature: str) -> bool:
        return signature == "local-development-only"

class NotificationProvider(Protocol):
    def send(self, *, recipient: str, subject: str, body: str) -> str: ...

class GigFulfilmentProvider(Protocol):
    def handoff(self, *, assignment_reference: str, payload: dict) -> str: ...
