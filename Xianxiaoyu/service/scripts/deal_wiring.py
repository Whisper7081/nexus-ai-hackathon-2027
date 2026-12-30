"""使用本地伪适配器演示只允许申请、否决采纳，拒绝与接管仍可用。"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.deal_port import Check, Receipt
from deal_routes import lab_router


class ReviewOnly:
    async def check(self, request: Check) -> Receipt:
        return Receipt(
            request=request, verdict="consistent" if request.operation == "review" else "deny"
        )


def main() -> None:
    app = FastAPI()
    app.include_router(lab_router(port=ReviewOnly()))
    path = "/api/pricing/lab"
    with TestClient(app) as client:
        rev = client.get(path).json()["revision"]
        for action in ("message", "review", "approve", "takeover"):
            extra = {"message_id": "local", "text": "186含邮"} if action == "message" else {}
            response = client.post(path, json={"revision": rev, "action": action, **extra})
            state = client.get(path).json()
            print(action, response.status_code, state["status"])
            if action == "approve" and (response.status_code != 403 or state["revision"] != rev):
                raise RuntimeError("unexpected approval")
            rev = state["revision"]


if __name__ == "__main__":
    main()
