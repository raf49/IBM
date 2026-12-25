"""Scope gate for the chat (DESIGN.md section 1).

The visitor's text is untrusted. The gate has no tools. It lets a sales question
through and turns away everything else with a fixed message the model doesn't write.
"""

from typing import Callable

REFUSAL = "I can only help with questions about buying IBM products, so I can't help with that."


def is_sales_question(text: str, classify: Callable[[str], bool]) -> bool:
    """`classify` is the tool-less classifier. Anything but a clear True counts as not sales."""
    try:
        return classify(text) is True
    except Exception:
        return False
