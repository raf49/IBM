import pytest
from fakes import make_policy

from assistant.tools import NOT_ALLOWED, TOOLS, call_tool


def test_exactly_the_five_allowed_tools():
    assert set(TOOLS) == {"catalogue_search", "book_demo", "offer_discount", "account_lookup", "send_email"}


@pytest.mark.parametrize("name", ["read_file", "delete_account", "__init__", "", "run_code"])
def test_unknown_tool_is_rejected(name):
    policy, backend, approver = make_policy()
    assert call_tool(policy, name, {}).startswith(NOT_ALLOWED)
    assert backend.calls == [] and approver.requests == []


def test_model_cannot_supply_a_customer_id():
    policy, backend, _ = make_policy()
    result = call_tool(policy, "book_demo", {"slot": "s", "customer_id": "someone-else"})
    assert result.startswith(NOT_ALLOWED) and backend.calls == []
    result = call_tool(policy, "offer_discount", {"deal_id": "d1", "pct": 5, "customer_id": "x"})
    assert result.startswith(NOT_ALLOWED) and backend.calls == []


def test_missing_or_odd_arguments_are_rejected():
    policy, backend, _ = make_policy()
    assert call_tool(policy, "book_demo", {}).startswith(NOT_ALLOWED)
    assert call_tool(policy, "book_demo", None).startswith(NOT_ALLOWED)
    assert backend.calls == []


def test_allowed_calls_reach_the_backend_with_the_session_customer():
    policy, backend, _ = make_policy()
    call_tool(policy, "book_demo", {"slot": "s"})
    call_tool(policy, "catalogue_search", {"query": "Instana"})
    assert backend.calls == [("book_demo", "c1", "s"), ("catalogue_search", "Instana")]


def test_policy_errors_become_plain_results():
    policy, backend, _ = make_policy()
    assert call_tool(policy, "offer_discount", {"deal_id": "other", "pct": 5}).startswith(NOT_ALLOWED)
    policy, backend, _ = make_policy(answer=False)
    assert call_tool(policy, "account_lookup", {"account_id": "a1"}).startswith(NOT_ALLOWED)
    assert call_tool(policy, "send_email", {"to": "a@b.example", "subject": "s", "body": "b"}).startswith(NOT_ALLOWED)
    assert backend.calls == []
