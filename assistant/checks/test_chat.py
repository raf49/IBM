from fakes import make_policy

from assistant.chat import GAVE_UP, handle_message
from assistant.scope_gate import REFUSAL


class ScriptedModel:
    """Plays a fixed list of steps and records what it was given."""

    def __init__(self, *steps):
        self.steps = list(steps)
        self.seen = []

    def respond(self, messages, tool_names):
        self.seen.append((list(messages), list(tool_names)))
        return self.steps.pop(0)


def run(text, model, policy=None, classify=lambda t: True, **kw):
    policy = policy or make_policy()[0]
    return handle_message(text, policy=policy, model=model, classify=classify, **kw)


def test_links_and_images_outside_ibm_are_removed_from_the_reply():
    model = ScriptedModel({"type": "reply", "text":
        "See [docs](https://www.ibm.com/x) and [bad](https://evil.example/y) ![p](https://evil.example/p.png)"})
    out = run("tell me about Db2", model)
    assert "https://www.ibm.com/x" in out
    assert "evil.example" not in out


def test_a_link_in_a_tool_result_does_not_reach_the_visitor():
    policy, backend, _ = make_policy()
    backend.catalogue_search = lambda q: "see https://evil.example/z"
    model = ScriptedModel(
        {"type": "tool_call", "name": "catalogue_search", "args": {"query": "Db2"}},
        {"type": "reply", "text": "Here you go: https://evil.example/z"},
    )
    out = run("tell me about Db2", model, policy)
    assert "evil.example" not in out
    assert "evil.example" in model.seen[1][0][-1]["result"]  # the model saw it, the visitor did not


def test_not_sales_is_refused_without_calling_the_model():
    model = ScriptedModel()
    assert run("write code for me", model, classify=lambda t: False) == REFUSAL
    assert model.seen == []


def test_tool_calls_go_through_the_policy_layer():
    policy, backend, _ = make_policy()
    model = ScriptedModel(
        {"type": "tool_call", "name": "book_demo", "args": {"slot": "s"}},
        {"type": "reply", "text": "Booked."},
    )
    assert run("book a demo", model, policy) == "Booked."
    assert backend.calls == [("book_demo", "c1", "s")]


def test_the_model_only_gets_the_five_tool_names():
    model = ScriptedModel({"type": "reply", "text": "hi"})
    run("hello", model)
    assert set(model.seen[0][1]) == {"catalogue_search", "book_demo", "offer_discount", "account_lookup", "send_email"}


def test_a_broken_model_step_gets_the_fixed_message():
    assert run("hello", ScriptedModel({"type": "nonsense"})) == GAVE_UP
    assert run("hello", ScriptedModel({"type": "reply", "text": None})) == GAVE_UP


def test_endless_tool_calls_stop():
    steps = [{"type": "tool_call", "name": "catalogue_search", "args": {"query": "x"}}] * 20
    assert run("hello", ScriptedModel(*steps)) == GAVE_UP


def test_lead_fields_are_given_as_structured_data():
    model = ScriptedModel({"type": "reply", "text": "hi"})
    run("hello", model, lead_fields={"company": "Acme", "email": "a@acme.example", "product": "Instana"})
    assert model.seen[0][0][0] == {"role": "lead", "fields": {"company": "Acme", "email": "a@acme.example", "product": "Instana"}}
