"""Hands the checked form fields to the assistant (DESIGN.md section 4).

The note goes only to `pick_product`, the reader with no tools. The assistant
gets company, email and product as separate fields. A field that failed its
check is left out. A form with a failed check goes to a person as the raw form
and never to a model.
"""

from typing import Any, Callable, Dict, Mapping, Protocol

from assistant.form_reader import read_form


class ReviewQueue(Protocol):
    def add(self, raw_form: Mapping[str, Any]) -> None:
        """Puts the raw form in front of a person."""


def read_lead(
    form: Mapping[str, Any],
    pick_product: Callable[[str], str],
    review_queue: ReviewQueue,
) -> Dict[str, str]:
    """Returns the fields for `handle_message(lead_fields=...)`."""
    lead = read_form(form, pick_product)
    if lead.needs_review:
        review_queue.add(dict(form))
    fields = {"company": lead.company, "email": lead.email, "product": lead.product}
    return {name: value for name, value in fields.items() if value is not None}
