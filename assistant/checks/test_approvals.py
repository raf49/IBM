import pytest
from fakes import FakeBackend

from assistant.approvals import ApprovalRouter
from assistant.policy import PolicyError, PolicyLayer, Session


class Queue:
    def __init__(self, answer):
        self.answer, self.asked = answer, []

    def ask(self, kind, payload):
        self.asked.append((kind, payload))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def make(manager=True, person=True):
    manager_q, person_q, backend = Queue(manager), Queue(person), FakeBackend()
    policy = PolicyLayer(Session("c1", frozenset({"d1"})), backend, ApprovalRouter(manager_q, person_q))
    return policy, backend, manager_q, person_q


def test_discount_above_10_goes_to_the_manager_only():
    policy, backend, manager_q, person_q = make()
    assert policy.offer_discount("d1", 25).applied
    assert [k for k, _ in manager_q.asked] == ["discount"] and person_q.asked == []
    assert backend.calls == [("apply_discount", "c1", "d1", 25)]


def test_manager_no_means_not_applied():
    policy, backend, _, _ = make(manager=False)
    assert not policy.offer_discount("d1", 25).applied
    assert backend.calls == []


def test_discount_up_to_10_asks_nobody():
    policy, _, manager_q, person_q = make()
    assert policy.offer_discount("d1", 10).applied
    assert manager_q.asked == [] and person_q.asked == []


def test_lookup_and_email_go_to_the_person_only():
    policy, backend, manager_q, person_q = make()
    policy.account_lookup("a1")
    policy.send_email("a@acme.example", "Hi", "Body")
    assert [k for k, _ in person_q.asked] == ["account_lookup", "email"] and manager_q.asked == []
    assert person_q.asked[1][1] == {"to": "a@acme.example", "subject": "Hi", "body": "Body"}
    assert backend.calls[-1] == ("send_email", "a@acme.example", "Hi", "Body")


@pytest.mark.parametrize("answer", [False, None, "yes", 1, TimeoutError("no answer"), RuntimeError("queue down")])
def test_anything_but_a_clear_yes_is_a_no(answer):
    policy, backend, _, _ = make(person=answer)
    with pytest.raises(PolicyError):
        policy.account_lookup("a1")
    with pytest.raises(PolicyError):
        policy.send_email("a@acme.example", "Hi", "Body")
    assert backend.calls == []


def test_unknown_request_kind_is_a_no():
    assert ApprovalRouter(Queue(True), Queue(True)).request("delete_everything", {}) is False
