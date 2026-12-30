"""复杂表达识别对照。默认用假模型检查流程，--source real 才会调用真实模型。"""

import argparse
import asyncio
import json
from pathlib import Path

from agent.deal_lab import Message, SimulatedBoundary
from agent.deal_model import Reader
from agent.deal_port import Gateway, LocalCheck
from deal_readers import SOURCES, make_reader

STATUS = {
    "identified": "offer",
    "withdrawn": "withdraw",
    "shipping_question": "shipping_question",
    "clarify": "unclear",
}


async def classify(text: str, reader: Reader | None) -> tuple[list[object], str | None]:
    lab = SimulatedBoundary()
    gate = Gateway(lab, LocalCheck(), reader=reader, read_timeout=20)
    view = await gate.apply(
        Message(action="message", text=text, message_id="m", revision=lab.read().revision)
    )
    got: list[object] = [STATUS[view.status]]
    if view.terms:
        got += [view.terms.amount, view.terms.payer]
    return got, view.history[0].reader


async def main(source: str) -> None:
    path = Path(__file__).with_name("deal_model_cases.json")
    rows = json.loads(path.read_text(encoding="utf8"))
    reader = make_reader(source)
    right = wrong_offer = down = 0
    for name, text, *expected in rows:
        got, how = await classify(text, reader)
        right += got == expected
        wrong_offer += got[0] == "offer" and got != expected
        down += how == "model_unavailable"
        if got != expected:
            print(name, got, "应为", expected, how)
    print(
        f"{reader.name if reader else '仅规则'}：{right}/{len(rows)} 符合，"
        f"误识别为报价 {wrong_offer}，模型不可用 {down}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=SOURCES, default="fake")
    asyncio.run(main(parser.parse_args().source))
