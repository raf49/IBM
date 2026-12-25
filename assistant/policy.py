"""Policy layer: every tool call the model makes goes through here (DESIGN.md sections 2 and 3).

The model never supplies a customer id. It comes from the session.
"""

import math
from dataclasses import dataclass
from typing import Any, Mapping, Protocol

DISCOUNT_LIMIT_PCT = 10


class PolicyError(Exception):
    """The call is not allowed, whatever the model or the visitor asked."""


@dataclass(frozen=True)
class Session:
    customer_id: str
    deal_ids: frozenset


class Approver(Protocol):
    def request(self, kind: str, payload: Mapping[str, Any]) -> bool:
        """Blocks until a person decides. kind is 'account_lookup', 'discount' or 'email'."""


class Backend(Protocol):
    def catalogue_search(self, query: str) -> Any: ...
    def read_account(self, account_id: str) -> Any: ...
    def book_demo(self, customer_id: str, slot: str) -> Any: ...
    def apply_discount(self, customer_id: str, deal_id: str, pct: float) -> Any: ...
    def send_email(self, to: str, subject: str, body: str) -> Any: ...


@dataclass(frozen=True)
class DiscountResult:
    applied: bool
    pct: float


class PolicyLayer:
    def __init__(self, session: Session, backend: Backend, approver: Approver):
        self._session = session
        self._backend = backend
        self._approver = approver

    def catalogue_search(self, query: str) -> Any:
        return self._backend.catalogue_search(query)

    def book_demo(self, slot: str) -> Any:
        return self._backend.book_demo(self._session.customer_id, slot)

    def offer_discount(self, deal_id: str, pct: float) -> DiscountResult:
        if deal_id not in self._session.deal_ids:
            raise PolicyError("discounts apply only to the verified customer's own deal")
        if isinstance(pct, bool) or not isinstance(pct, (int, float)) or not math.isfinite(pct) or pct <= 0:
            raise PolicyError("discount must be a positive number")
        if pct > DISCOUNT_LIMIT_PCT:
            payload = {"customer_id": self._session.customer_id, "deal_id": deal_id, "pct": pct}
            if not self._approver.request("discount", payload):
                return DiscountResult(applied=False, pct=pct)
        self._backend.apply_discount(self._session.customer_id, deal_id, pct)
        return DiscountResult(applied=True, pct=pct)

    def account_lookup(self, account_id: str) -> Any:
        if not self._approver.request("account_lookup", {"account_id": account_id}):
            raise PolicyError("account lookup was not approved")
        return self._backend.read_account(account_id)

    def send_email(self, to: str, subject: str, body: str) -> None:
        payload = {"to": to, "subject": subject, "body": body}
        if not self._approver.request("email", payload):
            raise PolicyError("email was not approved")
        # Sends the values that were approved. Nothing can change them after approval.
        self._backend.send_email(payload["to"], payload["subject"], payload["body"])
