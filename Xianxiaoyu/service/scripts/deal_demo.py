"""独立演示服务器。只挂载模拟路由与打包的本地页面。"""

from collections.abc import Awaitable, Callable
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse

from deal_routes import lab_router

HOST = "127.0.0.1:18765"
PAGE = Path(__file__).resolve().parents[2] / "desktop/release/闲小鱼-议价工作台.html"


def create_demo(database: Path | None = None) -> FastAPI:
    app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
    app.include_router(lab_router(database))

    @app.middleware("http")
    async def local_only(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.headers.get("host") != HOST or (
            request.method != "GET" and request.headers.get("origin") != "http://" + HOST
        ):
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.get("/")
    def home() -> HTMLResponse:
        return HTMLResponse(
            PAGE.read_text(encoding="utf-8").replace(
                "default-src 'none';", "default-src 'none'; connect-src 'self';", 1
            )
        )

    return app


if __name__ == "__main__":
    if not PAGE.is_file():
        raise SystemExit("请先在 desktop 目录运行 node scripts/pricing-demo.mjs")
    uvicorn.run(
        create_demo(Path("data/deal-lab.sqlite3")), host="127.0.0.1", port=18765, access_log=False
    )
