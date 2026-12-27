# API 契约

运行期契约以 FastAPI 应用实际暴露的 `/docs` 和 `/openapi.json` 为准。本页登记当前**已实现**的全部接口；新增或变更接口时，先完成后端实现与 `pytest`，再更新本页，随后同步 `desktop/src/shared/` 类型及前端测试。

**鉴权约定**：除 `/healthz`、`/docs`、`/openapi.json`、`/redoc` 与平台带自身签名的回调（`/api/qq/events`、`/api/wecom/events`）外，所有 `/api/*` 请求必须携带 `X-API-Token` 或 `Authorization: Bearer`，并满足本机 `Host` / `Origin` 约束；桌面端由主进程自动注入。详见[配置与密钥](configuration.md#本地-http-api-鉴权)。

## 1. 健康检查与 LLM

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/healthz` | 健康检查：规则 SHA、会话后端、闲鱼通道、激活供应商、`qq_configured`、`wecom_configured`、`learning_enabled` |
| GET | `/api/llm/providers` | 各供应商状态（`name` / `model` / `active` / `failures` / `last_error` / `roles`） |
| POST | `/api/llm/switch` | 运行时切换当前激活供应商；未知名称返回 404 |
| POST | `/api/llm/test` | 探测指定供应商连通性与延迟；未知名称返回 404 |

## 2. 渠道接入与登录态（闲鱼 / QQ / 企业微信）

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/xianyu/status` | 闲鱼通道状态与登录态（`cookie_configured`、`unb_masked`、`auth_detail`、`saved_at`、`expires_at`） |
| POST | `/api/xianyu/login` | 提交浏览器 Cookie：校验并验证后写入系统钥匙串；真实通道尝试重连 |
| POST | `/api/xianyu/logout` | 删除系统钥匙串中的闲鱼 Cookie 与元数据；真实通道断开连接 |
| GET | `/api/qq/status` | QQ 配置、白名单、WebSocket 状态（`ws_connected`、`last_ws_event_at`、`last_ws_error`） |
| POST | `/api/qq/events` | QQ webhook 事件入口；支持 `op=13` Ed25519 回调校验（需 `QQ_VALIDATION_TOKEN`）与事件验签，验签失败返回 401 |
| GET | `/api/wecom/status` | 企业微信配置、白名单、长连接/回调与传输状态；不返回 Secret、Token、AES Key 或 webhook URL |
| GET | `/api/wecom/events` | 企业微信 URL 回调校验（Token 签名 + AES-256-CBC 解密 `echostr`）；未配置返回 409，验签/解密失败返回 401 |
| POST | `/api/wecom/events` | 企业微信 URL 回调事件入口（Token 签名 + AES-256-CBC 加解密），复用共享指令派发并返回加密 `stream` 回复 |

## 3. Agent 控制面与扩展能力

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/adapters/schemas` | 返回全部适配器声明的配置 Schema（供桌面端动态渲染表单） |
| GET | `/api/adapters` | 平台实例列表与健康状态（`instance_id`、`channel`、`running`、`healthy`、`detail`） |
| POST | `/api/adapters/{instance_id}/toggle` | 启停指定适配器实例（`enabled: bool`）；未找到 404，未配置 409 |
| GET | `/api/sessions/{umo}/traces` | 按会话 `umo` 查询 Agent 运行轨迹（支持 `limit`） |
| GET | `/api/agent/traces` | 全局最近 Agent Trace 查询（可选 `umo` 过滤与 `limit`） |
| GET | `/api/mcp/tools` | 脱敏只读查询已挂载 MCP Server 状态与白名单工具清单 |
| GET | `/api/personas` | 只读查询已注册的 UMO 场景人设（`persona_id`、`name`、`umo_prefixes`、`has_appendix`） |
| GET | `/api/plugins` | 查询插件列表与启停状态 |
| POST | `/api/plugins/{plugin_id}/toggle` | 热启停指定插件（`enabled: bool`）；未找到返回 404 |
| GET | `/api/scheduler/jobs` | 查询 UMO 定时任务列表与最近运行状态 |
| POST | `/api/scheduler/jobs/{job_id}/toggle` | 热启停指定定时任务（`enabled: bool`）；未找到返回 404 |

## 4. 商品知识库与回复规则

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/items` | 本地商品资料清单 |
| GET | `/api/items/{item_id}` | 商品详情只读；404 表示通道拿不到，命中时自动登记本地商品资料 |
| POST | `/api/items/{item_id}/sync` | 从闲鱼通道拉取商品快照并更新本地资料，保留已有补充文字与图片 |
| GET / PUT | `/api/items/{item_id}/knowledge` | 读取或保存商品补充文字资料与防串货识别别名 |
| POST / GET / DELETE | `/api/items/{item_id}/images[/{image_id}]` | 上传商品图片与发送说明（base64）、预览、删除 |
| POST | `/api/rules/reload` | 重新加载 `agent/reply-rules.md`，返回 `sha256`、`loaded_at` 与 `path` |

## 5. 会话、审计、告警与监控

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/sessions?state=&q=&limit=` | 会话列表；支持状态过滤、关键词搜索与最近消息摘要 |
| GET | `/api/sessions/{buyer_id}` | 单会话详情：状态、暂停原因、昵称、关联商品、最近消息及 `rich_messages` |
| POST | `/api/sessions/{buyer_id}/pause` | 暂停自动回复；409 表示状态冲突 |
| POST | `/api/sessions/{buyer_id}/resume` | 恢复自动回复并返回最近历史；409 表示非 `paused` |
| GET | `/api/audit?limit=&event=&buyer_id=` | 审计查询，按时间倒序；`event` 精确匹配，`buyer_id` 匹配目标或操作者 |
| GET | `/api/alerts?limit=&kind=&include_system=` | 从审计派生捞人、定制、告警与系统记录；默认不含 `system` |
| GET | `/api/monitor/overview?days=` | 运营总览只读聚合：会话分布、趋势、护栏原因、QQ/企微通道指标与冲突拦截、热门商品、客户/话术汇总 |
| GET | `/api/monitor/questions?days=&limit=&item_id=` | 从本地互动流水只读聚合高频问题，并检查规则或商品资料覆盖缺口 |
| GET | `/api/monitor/dashboard` | 看板只读抓取（`@experimental`）；未启用或失败时返回 `ok=false` 与可读原因 |

## 6. 学习、每日总结与客户档案

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/learning/profiles?q=` | 客户档案列表，支持搜索及收货、可删除状态 |
| GET | `/api/learning/profiles/{buyer_id}/record` | 单个客户完整记录：档案、聊天记录、关联商品、订单与图片 |
| POST | `/api/learning/profiles/{buyer_id}/received` | 人工标记「已确认收货」 |
| DELETE | `/api/learning/profiles/{buyer_id}` | 删除客户档案；仅由人工选择触发 |
| GET | `/api/learning/summaries` | 历史每日总结 |
| POST | `/api/learning/summarize` | 立即执行一次每日总结；`day` 仅接受合法 `YYYY-MM-DD`，否则 422 |
| GET | `/api/learning/playbook` | 当前话术库 |

## 7. 开发联调（仅 `mock` 通道）

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| POST | `/api/simulate/inbound` | 直接同步处理一条模拟买家消息；仅 `XIANYU_BACKEND=mock` 时可用（否则 409） |
| POST | `/api/simulate/push` | 将模拟消息入队并走后台 worker；仅 `mock` 通道可用（否则 409） |

## 契约规则

- `/api/simulate/*` 仅用于开发联调与离线演示，生产 UI 不得依赖。
- 接口新增或变更顺序：后端实现与 `pytest` → 更新本页 → 同步 `desktop/src/shared/` 类型与 `vitest`。
- 错误码约定：`409` 状态冲突、`404` 未知资源或供应商、`401`/`403` 鉴权失败、`422` 参数校验失败；前端统一映射层转换为可读文案。
- 前端类型与运行中 `/docs` 不一致时，以 `/docs` 与 `service/main.py` 为准。
