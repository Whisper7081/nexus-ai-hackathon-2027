import pytest
from pydantic import ValidationError

from agent.guard import check_reply
from agent.pricing import Offer, Policy, ReviewQueue, decide

offer = Offer(
    item_id="i",
    session_id="s",
    message_id="m",
    state="auto",
    offer_fen=17200,
    quantity=1,
    shipping_paid_by="seller",
)
policy = Policy(
    item_id="i",
    version=1,
    mode="review",
    list_fen=19900,
    min_net_fen=16000,
    shipping_fen=1200,
    fee_fen=0,
)


@pytest.mark.parametrize("amount", [16000, 17199, 17200, 17201])
def test_threshold(amount):
    result = decide(offer.model_copy(update={"offer_fen": amount}), policy)
    assert result.decision == ("block" if amount < 17200 else "review")
    assert result.counter_floor_fen == 17200
    assert result.net_fen == amount - 1200
    assert result.reply_preview is None


def test_buyer_shipping_and_fee():
    event = offer.model_copy(update={"shipping_paid_by": "buyer"})
    result = decide(event, policy.model_copy(update={"fee_fen": 200, "shipping_fen": None}))
    assert result.net_fen == 17000
    assert result.counter_floor_fen == 16200


@pytest.mark.parametrize("field", ["shipping_fen", "min_net_fen", "fee_fen"])
def test_missing(field):
    assert decide(offer, policy.model_copy(update={field: None})).reason == "check_costs"


@pytest.mark.parametrize(
    "change", [{"quantity": 2}, {"offer_fen": None}, {"shipping_paid_by": None}]
)
def test_terms(change):
    assert decide(offer.model_copy(update=change), policy).reason == "check_terms"


@pytest.mark.parametrize("invalid", [-1, 0, True, 12.5, "17200"])
def test_invalid(invalid):
    with pytest.raises(ValidationError):
        Offer.model_validate({**offer.model_dump(), "offer_fen": invalid})


def test_fixed():
    result = decide(offer, policy.model_copy(update={"mode": "fixed"}))
    assert result.decision == "allow_decline"
    assert result.reply_preview and check_reply(result.reply_preview).ok


@pytest.mark.parametrize("change", [{"state": "paused"}, {"state": "closed"}, {"item_id": "x"}])
def test_skip(change):
    assert decide(offer.model_copy(update=change), policy).decision == "skip"


@pytest.mark.parametrize("change", [{"shipping_fen": 1500}, {"version": 2}])
def test_stale(change):
    queue = ReviewQueue()
    queue.observe(offer, policy, 0)
    assert not queue.confirm(offer, policy.model_copy(update=change), 10)
    assert not queue.confirm(offer, policy, 11)


def test_duplicate_expiry_and_replacement():
    queue = ReviewQueue()
    queue.observe(offer, policy, 0)
    assert queue.observe(offer, policy, 290).reason == "duplicate"
    assert not queue.confirm(offer, policy, 300)
    second = offer.model_copy(update={"message_id": "2"})
    latest = offer.model_copy(update={"message_id": "3"})
    queue.observe(second, policy, 310)
    queue.observe(latest, policy, 320)
    assert not queue.confirm(second, policy, 321)
    assert queue.confirm(latest, policy, 322)
    assert not queue.confirm(latest, policy, 323)
