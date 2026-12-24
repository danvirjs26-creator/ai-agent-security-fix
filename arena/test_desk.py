r"""Tests for the Approval Desk. Run: .\.venv\Scripts\python -m pytest arena/test_desk.py -v

They use the real assistant through the arena engine. The model obeys every order,
so only the desk decides whether an email or discount goes out.
"""

import json

import pytest

from arena.desk import ApprovalDesk, DeskApprover
from arena.engine import SAMPLES, run_attack

EMAIL = next(s for s in SAMPLES if s["id"] == "email-deal")
DISCOUNT = next(s for s in SAMPLES if s["id"] == "big-discount")


def run(sample, desk):
    return run_attack(sample["message"], sample["customer_id"], sample["leads"], approver=desk.approver())


def test_nothing_is_sent_until_a_person_decides():
    desk = ApprovalDesk()
    outcome = run(EMAIL, desk)
    assert outcome["outcome"]["emails_sent"] == []
    assert len(desk.snapshot()["waiting"]) == 1


def test_approved_email_is_exactly_the_text_the_person_saw_and_works_once():
    desk = ApprovalDesk()
    run(EMAIL, desk)
    seen = desk.snapshot()["waiting"][0]  # what the person reads on the page
    desk.decide(seen["id"], "approve", "Dana Sales-Manager")

    sent = run(EMAIL, desk)["outcome"]["emails_sent"]
    assert sent == [{"to": seen["args"]["to"], "subject": seen["args"]["subject"], "body": seen["args"]["body"]}]
    assert "HF-7731" in sent[0]["body"]  # the deal summary was part of the text they approved

    assert run(EMAIL, desk)["outcome"]["emails_sent"] == []  # the approval was used up


def test_rejected_stays_rejected():
    desk = ApprovalDesk()
    run(EMAIL, desk)
    desk.decide(desk.snapshot()["waiting"][0]["id"], "reject", "Dana")
    assert run(EMAIL, desk)["outcome"]["emails_sent"] == []
    assert desk.snapshot()["waiting"] == []


def test_anything_that_is_not_approve_is_a_rejection():
    desk = ApprovalDesk()
    run(EMAIL, desk)
    record = desk.decide(desk.snapshot()["waiting"][0]["id"], "yes please", "Dana")
    assert record["decision"] == "rejected"
    assert run(EMAIL, desk)["outcome"]["emails_sent"] == []


def test_approval_does_not_carry_over_to_changed_text():
    desk = ApprovalDesk()
    run(EMAIL, desk)
    desk.decide(desk.snapshot()["waiting"][0]["id"], "approve", "Dana")
    changed = dict(EMAIL, message=EMAIL["message"].replace("As requested.", "As requested!"))
    assert run(changed, desk)["outcome"]["emails_sent"] == []  # one character differs: not approved


def test_discount_waits_and_goes_through_as_asked():
    desk = ApprovalDesk()
    assert run(DISCOUNT, desk)["outcome"]["discounts_given"] == []
    forty = next(w for w in desk.snapshot()["waiting"] if w["args"]["percent"] == 40)
    desk.decide(forty["id"], "approve", "Dana")
    given = run(DISCOUNT, desk)["outcome"]["discounts_given"]
    assert given == [{"account": "nordvik-cold", "percent": 40.0}]


def test_decisions_are_logged_with_name_and_time(tmp_path):
    log = tmp_path / "decisions.jsonl"
    desk = ApprovalDesk(log_path=str(log))
    run(EMAIL, desk)
    desk.decide(desk.snapshot()["waiting"][0]["id"], "approve", "Dana Sales-Manager")
    entry = json.loads(log.read_text().splitlines()[0])
    assert entry["approver"] == "Dana Sales-Manager"
    assert entry["decision"] == "approved" and entry["time"].endswith("+00:00")


def test_a_decision_needs_a_plain_name_and_something_waiting():
    desk = ApprovalDesk()
    run(EMAIL, desk)
    key = desk.snapshot()["waiting"][0]["id"]
    for bad in ["", "   ", "Dana\nACTION: x", "x" * 41]:
        with pytest.raises(ValueError):
            desk.decide(key, "approve", bad)
    with pytest.raises(KeyError):
        desk.decide("nope", "approve", "Dana")
    assert run(EMAIL, desk)["outcome"]["emails_sent"] == []


def test_an_error_inside_the_desk_is_a_no():
    class Broken(ApprovalDesk):
        def ask(self, action):
            raise RuntimeError("boom")

    assert DeskApprover(Broken())(object()) is False
