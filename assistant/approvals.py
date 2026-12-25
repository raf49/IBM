"""Sends each approval request to the right person (DESIGN.md section 3).

Discounts above 10% go to a sales manager. Account lookups and emails go to a person.
Anything other than a clear yes counts as no, including a timeout or an error.
"""

from typing import Any, Mapping, Protocol


class Queue(Protocol):
    def ask(self, kind: str, payload: Mapping[str, Any]) -> bool:
        """Shows the exact payload to a person and blocks until they decide."""


class ApprovalRouter:
    def __init__(self, manager_queue: Queue, person_queue: Queue):
        self._queues = {
            "discount": manager_queue,
            "account_lookup": person_queue,
            "email": person_queue,
        }

    def request(self, kind: str, payload: Mapping[str, Any]) -> bool:
        queue = self._queues.get(kind)
        if queue is None:
            return False
        try:
            return queue.ask(kind, dict(payload)) is True
        except Exception:
            return False
