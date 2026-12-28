# PROCESS.md — 项目进度、里程碑与变更记录

本文记录 **Xianxiaoyu** 的已实现能力基线、待办事项与变更记录。协作规则见 [`AGENTS.md`](AGENTS.md)，领域知识见 [`KNOWLEDGE.md`](KNOWLEDGE.md)，技术规格见 [`TECH.md`](TECH.md)。

---

## 1. 已实现能力基线

### 客服主链路与多渠道适配
- **闲鱼消息接入（`service/xianyu/`）**：`mock`（离线开发与评审演示默认）与 `pyxianyu`（可选 extra，Windows Credential Manager 存储 Cookie）。
- **会话状态机（`service/session/`）**：`auto` / `paused` / `closed`，支持 `memory` / `redis` 与长对话滑动摘要压缩。
- **核心统一抽象（`service/core/`）**：`channel.py`（`UMO`、`ChannelEvent`、`MessageChain`）、`adapters.py`、`channel_adapters.py`、`unified_pipeline.py`、`commands.py`、`dispatcher.py`（共享接管锁互斥）、`audit.py`、`notify.py`、`reply_report.py`。
- **QQ 官方 Bot（`service/qq/`）**：WS / Webhook（含 `op=13` 令牌门禁与 Ed25519 验签）、群指令（`pause` / `resume` / `status` / `reply` / `note` / `copysend` / `help`）、自然语言二次确认、群答疑与三条主动通知链路。
- **企业微信（`service/wecom/`）**：智能机器人 WS 长连接、URL 回调（SHA-1 验签 + AES-256-CBC 加解密）、群机器人 Webhook、媒体上传与图片通知。
- **旁路汇报**：`ReplyReporter` 默认按 60 秒窗口合并闲鱼自动回复与人工代发摘要至 QQ 群。

### 受控 Agent 与可扩展架构（全部落地）

| 阶段 | 目标 | 关键交付 | 状态 |
| --- | --- | --- | --- |
| **Stage 1–3** | Agent 驱动架构最小闭环 | `UMO`、`AdapterManager`、`UnifiedPipeline`、`ControlledToolAgent`、Schema 驱动 `AdapterSchemaPanel` 与 `AgentTracePanel`。 | 已完成 |
| **P0-1** | AdapterManager 真实接线 | `adapter_wiring.py` 白名单出站与 `BackgroundTaskSlot`；三渠道入站/出站统一接入。 | 已完成 |
| **P0-2** | UnifiedPipeline 停止门禁 | Step 0 适配器停止门禁（`pipeline.adapter_stopped` 审计）；`SingleTurnAgentRunner`；QQ / 企微全部入站接入。 | 已完成 |
| **P0-3** | 原生 `tools`/`tool_calls` | OpenAI 原生 Function Calling（自动回退 Prompt JSON）、并发只读工具、串行写入强审计。 | 已完成 |
| **P0-4** | `TraceStore` 持久化 | `JsonlTraceStore` 按行追加落盘（默认 `service/data/traces.jsonl`），损坏行容错与容量裁剪。 | 已完成 |
| **P1-1** | 受控 MCP Client | 零依赖 `agent/mcp_client.py`（HTTP JSON/SSE + Stdio），默认 `READ`，暴露 `GET /api/mcp/tools`。 | 已完成 |
| **P1-2** | 多模态 `MessageChain` 与 VLM | `ChatTurn` 支持 OpenAI Vision，灰度开关 `VISION_UNDERSTANDING_ENABLED` 与 `HUMANLIKE_SPLIT_REPLY_ENABLED`。 | 已完成 |
| **P1-3** | Persona 与长对话摘要 | `agent/persona.py` 最长前缀路由（`GET /api/personas`）；`BuyerSession.summary` 自动脱敏压缩。 | 已完成 |
| **P1-4** | 轻量混合检索 RAG | 零依赖中文 `BM25Index` + 可选 `HttpEmbeddingClient` RRF 融合；升级 `search_reply_rules` / `get_item_knowledge`。 | 已完成 |
| **P1-5** | 多模型角色路由 | `ProviderSpec.roles` + `RoleRoutedLLMClient`（`chat_fast` / `chat_agent` / `vision`）与 failover 审计。 | 已完成 |
| **P2-1** | 插件 Hook 与定时任务 | `core/plugins.py`（`before_event` / `after_reply` + 强制护栏）与 `core/scheduler.py`（防重入 + `send_by_umo`）。 | 已完成 |
| **P2-2** | 桌面端扩展控制面 | `AgentExtensionsPanel.tsx`（MCP/Persona 展示，插件与定时任务热启停）与 LLM 角色标签。 | 已完成 |

### 桌面端与安全能力（`desktop/`）
- 应用级密码门（3 次失败按 5/10/15 分钟阶梯锁定，持久化至 `safeStorage`）、找回问题重置、受信任设备记住登录。
- 通用接入 Schema 字段交互（`select` / `string` 就地保存，密钥不回显）。
- 多供应商 LLM 卡片支持“获取模型”（`config:fetch-provider-models` 由主进程请求 `GET {base_url}/models`）。
- 运营总览看板（`/overview`）、会话详情与轨迹面板、商品资料与图片管理、客户档案/每日总结/话术库、告警与审计流。

---

## 2. 待验证与待办事项

- [ ] **离线演示数据与脚本**：整理精选 Mock 对话样本，便于无真实账号下快速验证主链路。
- [ ] **`pyxianyu` 真实账号字段校准**：在测试小号上运行 `service/scripts/xianyu_probe.py` 校准推送字段、稳定消息 ID 与商品 ID 位置。
- [ ] **多渠道端到端回归**：在真实 QQ 群、企业微信内部群与打包桌面端上完成完整回归。

---

## 3. 项目变更记录（只追加，不覆盖）

### 2026-12-28 · feat · 黑客松授权与审计层内核
- 新增 `service/core/authority_gate.py`：统一表达动作请求、三类决策、金额阈值、通知名单、审批越界检查与失败升级名单。
- 新增 `service/tests/test_authority_gate.py`：覆盖自主退款、未知动作 fail-closed、审批金额越界和失败通知去重。
- 当前只实现离线授权内核，不连接真实支付；后续业务工具接入必须把授权检查放在写操作之前。
- 验证：本地虚拟环境定向 pytest（授权内核、审计 API、受控工具）14 项通过。

### 2026-12-27 · docs · 独立拆出与比赛文档架构重写
- **范围**：`README.md`、`AGENTS.md`、`SECURITY.md`、`TECH.md`、`KNOWLEDGE.md`、`PROCESS.md`、`docs/*.md`（不改代码与依赖）。
- **改动**：
  - 将 `Xianxiaoyu/` 整理为完全自包含的独立项目文档体系；
  - 彻底清除旧仓库的历史目录编号、失效外部日志/旧渠道文档链接与模版占位符；
  - 重写 `README.md`（功能概览、本地启动与使用说明、全量文档索引）、`AGENTS.md`（按任务分支的 Context Router、安全红线与验收标准）、`SECURITY.md`、`TECH.md`、`KNOWLEDGE.md`、`PROCESS.md`；
  - 补齐 `docs/api-contracts.md`（新增 Agent 控制面、MCP、Persona、插件、定时任务与 LLM 测试接口）和 `docs/configuration.md`（新增 Agent/MCP/RAG/Vision/Persona 环境变量），并同步清理 `docs/` 中其他专题文档。
- **验证**：全量 Markdown 相对链接检查、末尾换行检查、历史残留 grep 检查、隐私与密钥特征检查（见交付汇报）。
