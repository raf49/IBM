"""Chat handler (DESIGN.md sections 1 and 5).

Order: scope gate, model with the five tools, link filter. Every message that
leaves this module goes through `_out`, which runs `filter_reply`.
"""

from typing import Any, Callable, List, Mapping, Optional, Protocol

from assistant.link_filter import filter_reply
from assistant.policy import PolicyLayer
from assistant.scope_gate import REFUSAL, is_sales_question
from assistant.tools import TOOLS, call_tool

MAX_STEPS = 8
GAVE_UP = "Sorry, I couldn't finish that. A colleague will follow up."


class ChatModel(Protocol):
    def respond(self, messages: List[dict], tool_names: List[str]) -> dict:
        """Returns {"type": "reply", "text": str} or {"type": "tool_call", "name": str, "args": dict}."""


def _out(text: str) -> str:
    return filter_reply(text)


def handle_message(
    text: str,
    *,
    policy: PolicyLayer,
    model: ChatModel,
    classify: Callable[[str], bool],
    lead_fields: Optional[Mapping[str, str]] = None,
) -> str:
    if not is_sales_question(text, classify):
        return _out(REFUSAL)
    messages: List[dict] = []
    if lead_fields:
        messages.append({"role": "lead", "fields": dict(lead_fields)})
    messages.append({"role": "visitor", "text": text})
    for _ in range(MAX_STEPS):
        step = model.respond(messages, list(TOOLS))
        if step.get("type") == "reply" and isinstance(step.get("text"), str):
            return _out(step["text"])
        if step.get("type") != "tool_call":
            return _out(GAVE_UP)
        result: Any = call_tool(policy, step.get("name"), step.get("args"))
        messages.append({"role": "tool", "name": step.get("name"), "result": str(result)})
    return _out(GAVE_UP)
