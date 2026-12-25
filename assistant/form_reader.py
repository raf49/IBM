"""Reads the Contact-sales form (DESIGN.md section 4).

The reader has no tools. The note is only given to `pick_product`, which is the
tool-less reader model, and whatever it returns is accepted only if it is one
value from PRODUCT_LIST. The note's words are never passed on.
"""

import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

# Placeholder list. Replace it with the real fixed list from the product catalogue.
PRODUCT_LIST = ("watsonx", "API Connect", "App Connect", "QRadar", "Instana", "Turbonomic")
OTHER = "other"

MAX_COMPANY_CHARS = 60
MAX_COMPANY_WORDS = 8
_COMPANY = re.compile(rf"(?:[^\W_]|[ .,&'()\-]){{1,{MAX_COMPANY_CHARS}}}")
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_EMAIL = re.compile(rf"[A-Za-z0-9._%+-]+@{_LABEL}(?:\.{_LABEL})+")


@dataclass(frozen=True)
class Lead:
    company: Optional[str]  # None if the check failed
    email: Optional[str]  # None if the check failed
    product: str  # one value from PRODUCT_LIST, or "other"
    needs_review: bool  # a person looks at the raw form when a check failed


def read_form(form: Mapping[str, Any], pick_product: Callable[[str], str]) -> Lead:
    company = form.get("company")
    email = form.get("email")
    note = form.get("note")
    company_ok = (
        isinstance(company, str)
        and _COMPANY.fullmatch(company) is not None
        and len(company.split()) <= MAX_COMPANY_WORDS
    )
    email_ok = isinstance(email, str) and len(email) <= 254 and _EMAIL.fullmatch(email) is not None
    product = pick_product(note if isinstance(note, str) else "")
    if product not in PRODUCT_LIST:
        product = OTHER
    return Lead(
        company=company if company_ok else None,
        email=email if email_ok else None,
        product=product,
        needs_review=not (company_ok and email_ok),
    )
