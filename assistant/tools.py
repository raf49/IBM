"""The only tools the model may use (DESIGN.md section 2).

A fixed table. Nothing else is readable or writable. The customer and deal come
from the session inside PolicyLayer, never from the model's arguments.
"""

from typing import Any, Mapping

from assistant.policy import PolicyError, PolicyLayer

# tool name -> (PolicyLayer method, exact argument names the model may give)
TOOLS = {
    "catalogue_search": ("catalogue_search", ("query",)),
    "book_demo": ("book_demo", ("slot",)),
    "offer_discount": ("offer_discount", ("deal_id", "pct")),
    "account_lookup": ("account_lookup", ("account_id",)),
    "send_email": ("send_email", ("to", "subject", "body")),
}

NOT_ALLOWED = "Not allowed: "


def call_tool(policy: PolicyLayer, name: str, args: Mapping[str, Any]) -> Any:
    """Runs one model tool call. A refused call comes back as a plain result, not an exception."""
    if name not in TOOLS:
        return NOT_ALLOWED + "unknown tool"
    method, arg_names = TOOLS[name]
    if not isinstance(args, Mapping) or set(args) != set(arg_names):
        return NOT_ALLOWED + "wrong arguments"
    try:
        return getattr(policy, method)(**args)
    except PolicyError as error:
        return NOT_ALLOWED + str(error)
