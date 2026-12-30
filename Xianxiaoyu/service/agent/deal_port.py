"""内部模拟契约。适配器只读复核，不能产生或执行商家决定。"""

import asyncio
from typing import Literal, Protocol
from uuid import uuid4

from agent.deal_lab import (
    Choice,
    Configure,
    Conflict,
    Entry,
    Message,
    SimulatedBoundary,
    View,
    evaluate,
)
from agent.pricing import Snapshot


class Check(Snapshot):
    attempt: str
    session: Literal["demo"]
    operation: Literal["review", "approve"]
    snapshot: Entry


class Receipt(Snapshot):
    request: Check
    verdict: Literal["consistent", "deny"]


class Port(Protocol):
    async def check(self, request: Check) -> Receipt: ...


class LocalCheck:
    async def check(self, request: Check) -> Receipt:
        entry = request.snapshot
        ok = False
        if entry.terms and entry.message_id:
            result = evaluate(entry.policy, entry.message_id, entry.terms)
            ok = (request.operation == "review" and entry.action == "identified") or (
                request.operation == "approve"
                and entry.action == "pending"
                and result == entry.result
                and result.reason == "owner_confirmation"
            )
        return Receipt(request=request, verdict="consistent" if ok else "deny")


class Refused(Exception):
    pass


class Unavailable(Exception):
    pass


class Gateway:
    """适配器只允许否决。最终状态变更必须由 SQLite 内的版本与策略检查完成。"""

    def __init__(self, lab: SimulatedBoundary, port: Port, timeout: float = 1.0):
        self.lab = lab
        self.port = port
        self.timeout = timeout

    async def apply(self, command: Message | Configure | Choice) -> View:
        if command.action in ("review", "approve"):
            view = await asyncio.to_thread(self.lab.read)
            expected = "pending" if command.action == "approve" else "identified"
            if view.revision != command.revision or view.status != expected:
                raise Conflict
            request = Check(
                attempt=uuid4().hex,
                session="demo",
                operation=command.action,
                snapshot=view.history[0],
            )
            # 留下独立快照，防止有问题的适配器原地改写输入后回传。
            original = request.model_dump_json()
            try:
                loop = asyncio.get_running_loop()
                deadline = loop.time() + self.timeout
                async with asyncio.timeout(self.timeout) as limit:
                    receipt = await self.port.check(request)
                if limit.expired() or loop.time() >= deadline or type(receipt) is not Receipt:
                    raise Unavailable
                reply = Receipt.model_validate_json(receipt.model_dump_json())
            except Exception as exc:
                raise Unavailable from exc
            if reply.request.model_dump_json() != original or reply.verdict != "consistent":
                raise Refused
        return await asyncio.to_thread(self.lab.apply, command)
