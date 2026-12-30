"""离线议价实验。输入为结构化单件报价，输出仅供店主查看。"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, NonNegativeInt, PositiveInt

from agent.guard import FIXED_PHRASES, check_reply


class Snapshot(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", str_min_length=1)


class Offer(Snapshot):
    item_id: str
    session_id: str
    message_id: str
    offer_fen: PositiveInt | None = None
    shipping_paid_by: Literal["seller", "buyer"] | None = None
    quantity: PositiveInt | None = None
    state: Literal["auto", "paused", "closed"]


class Policy(Snapshot):
    item_id: str
    version: PositiveInt
    mode: Literal["fixed", "review"] = "fixed"
    list_fen: PositiveInt
    min_net_fen: PositiveInt | None = None
    shipping_fen: NonNegativeInt | None = None
    fee_fen: NonNegativeInt | None = None


class Result(Snapshot):
    decision: Literal["allow_decline", "review", "block", "skip"]
    reason: str
    net_fen: int | None = None
    counter_floor_fen: int | None = None
    reply_preview: str | None = None


def decide(event: Offer, policy: Policy) -> Result:
    """仅处理已识别的议价请求。allow_decline 只允许预览固定拒价话术。"""
    if event.state != "auto" or event.item_id != policy.item_id:
        return Result(decision="skip", reason="inactive_or_mismatch")
    if policy.mode == "fixed":
        reply = FIXED_PHRASES[0]
        if check_reply(reply).ok:
            return Result(decision="allow_decline", reason="fixed_price", reply_preview=reply)
        return Result(decision="review", reason="guard_blocked")
    if event.quantity != 1 or event.offer_fen is None or event.shipping_paid_by is None:
        return Result(decision="review", reason="check_terms")
    shipping = 0 if event.shipping_paid_by == "buyer" else policy.shipping_fen
    if shipping is None or policy.fee_fen is None or policy.min_net_fen is None:
        return Result(decision="review", reason="check_costs")
    costs = shipping + policy.fee_fen
    net = event.offer_fen - costs
    floor = policy.min_net_fen + costs
    if floor > policy.list_fen:
        return Result(decision="review", reason="check_list_price", net_fen=net)
    below = net < policy.min_net_fen
    return Result(
        decision="block" if below else "review",
        reason="below_min_net" if below else "owner_confirmation",
        net_fen=net,
        counter_floor_fen=floor,
    )


class ReviewQueue:
    """单进程回放用。每个会话、商品只保留最近一条待确认报价。"""

    def __init__(self) -> None:
        self.seen: set[tuple[str, str, str]] = set()
        self.pending: dict[tuple[str, str], tuple[Offer, Policy, int]] = {}

    def observe(self, event: Offer, policy: Policy, now: int) -> Result:
        key = (event.session_id, event.item_id)
        identity = (*key, event.message_id)
        if identity in self.seen:
            return Result(decision="skip", reason="duplicate")
        self.seen.add(identity)
        self.pending.pop(key, None)
        result = decide(event, policy)
        if result.reason == "owner_confirmation":
            self.pending[key] = (event, policy, now + 300)
        return result

    def confirm(self, current: Offer, policy: Policy, now: int) -> bool:
        """仅确认店主采纳，调用方提供最新快照。不会发消息或修改平台。"""
        key = (current.session_id, current.item_id)
        entry = self.pending.get(key)
        if not entry or entry[0].message_id != current.message_id:
            return False
        del self.pending[key]
        event, original, expires = entry
        return now < expires and event == current and policy == original
