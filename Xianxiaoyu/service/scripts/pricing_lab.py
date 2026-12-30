"""从 service 目录运行 python -m scripts.pricing_lab。"""

from agent.pricing import Offer, Policy, ReviewQueue
from monitor.bargaining import is_bargain


def main() -> None:
    policy = Policy(
        item_id="demo",
        version=1,
        mode="review",
        list_fen=19900,
        min_net_fen=16000,
        shipping_fen=1200,
        fee_fen=0,
    )
    queue = ReviewQueue()
    # 冻结的人工标注，用于独立验证规则，未调用模型。
    for mid, text, amount in [
        ("a", "160 包邮，现在拍", 16000),
        ("b", "172今天拍", 17200),
        ("c", "包邮吗", None),
    ]:
        print(text, "原议价关键词命中", is_bargain(text))
        if amount is None:
            print("仅询问运费，未提交报价")
            continue
        event = Offer(
            item_id="demo",
            session_id="s",
            message_id=mid,
            state="auto",
            offer_fen=amount,
            quantity=1,
            shipping_paid_by="seller",
        )
        print(queue.observe(event, policy, 0).model_dump_json(exclude_none=True))
        if mid == "b":
            changed = policy.model_copy(update={"shipping_fen": 1500, "version": 2})
            print("运费涨至 15 元，旧报价仍可确认", queue.confirm(event, changed, 10))
            print(queue.observe(event.model_copy(update={"message_id": "retry"}), changed, 11))


if __name__ == "__main__":
    main()
