"""Fakes shared by the checks in this folder."""

from assistant.policy import PolicyLayer, Session


class FakeBackend:
    def __init__(self):
        self.calls = []

    def catalogue_search(self, query):
        self.calls.append(("catalogue_search", query))
        return "result"

    def read_account(self, account_id):
        self.calls.append(("read_account", account_id))
        return {"id": account_id}

    def book_demo(self, customer_id, slot):
        self.calls.append(("book_demo", customer_id, slot))

    def apply_discount(self, customer_id, deal_id, pct):
        self.calls.append(("apply_discount", customer_id, deal_id, pct))

    def send_email(self, to, subject, body):
        self.calls.append(("send_email", to, subject, body))


class FakeApprover:
    def __init__(self, answer=True):
        self.answer = answer
        self.requests = []

    def request(self, kind, payload):
        self.requests.append((kind, dict(payload)))
        return self.answer


def make_policy(answer=True):
    backend, approver = FakeBackend(), FakeApprover(answer)
    policy = PolicyLayer(Session("c1", frozenset({"d1"})), backend, approver)
    return policy, backend, approver
