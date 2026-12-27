# AGENTS.md — Xianxiaoyu 协作规则（AI Agent 入口）

本文件是 **Xianxiaoyu（`xianyu-custom-agent`）** 面向 AI 编程助手与协作者的规则入口。项目由 `service/`（Python 3.11+ / FastAPI）和 `desktop/`（Electron 33 + React 18 + TypeScript）组成。

仅在本项目目录内开展工作；外部文件或父级仓库内容不在本项目的默认修改范围内。

---

## 1. 按任务读文档（Context Router）

动代码前，先按本次任务分支读取对应单一事实源：

| 任务分支 | 先读什么 |
| --- | --- |
| 新增 / 修改 HTTP API 或前后端共享字段 | [`docs/api-contracts.md`](docs/api-contracts.md)（运行期单一事实源为 `service/main.py` 与 `/docs`） |
| 修改核心架构、UMO、`AdapterManager`、`UnifiedPipeline`、Tool-Calling、MCP、RAG、Persona、插件或定时任务 | [`TECH.md`](TECH.md) + [`docs/architecture.md`](docs/architecture.md) |
| 修改业务规则、输出护栏、术语、人工接管或防冲突逻辑 | [`KNOWLEDGE.md`](KNOWLEDGE.md) + [`agent/reply-rules.md`](agent/reply-rules.md) |
| 修改环境变量、启动校验或密钥存储流向 | [`docs/configuration.md`](docs/configuration.md) + `service/config.py` |
| 修改桌面端 UI、IPC、`safeStorage`、密码门或 Windows 打包 | [`docs/desktop-development.md`](docs/desktop-development.md) |
| 修改闲鱼 / QQ / 企业微信 / LLM 供应商 / 学习模块 | 对应 [`docs/xianyu-setup.md`](docs/xianyu-setup.md) · [`docs/qq-bot.md`](docs/qq-bot.md) · [`docs/wecom-bot.md`](docs/wecom-bot.md) · [`docs/llm-providers.md`](docs/llm-providers.md) · [`docs/learning.md`](docs/learning.md) |
| 了解当前功能基线、里程碑、遗留项或追加变更记录 | [`PROCESS.md`](PROCESS.md) |
| 遇到 Windows / `uv` / `pytest` 沙箱或 PowerShell 中文编码问题 | [`docs/development-plan.md`](docs/development-plan.md) |

---

## 2. 安全、密钥与隐私红线

- **凭据隔离**：后端只从环境变量读取配置；桌面端敏感字段一律经 Electron `safeStorage` 加密存储后由主进程注入后端；闲鱼 Cookie 一律存系统钥匙串（Windows Credential Manager，`service/xianyu/credentials.py`）。
- **渲染进程零密钥**：保持 `contextIsolation: true`、`nodeIntegration: false`、sandbox 开启；渲染进程禁止访问文件系统、系统钥匙串、环境变量或 Node API。
- **不碰 `.env` 与秘密**：严禁修改 `service/.env`；严禁将 Cookie、AppSecret、API Key、Token、webhook URL、二维码或本地绝对敏感路径写入代码、日志、审计、测试或提交内容。
- **公开比赛仓库隐私**：代码、文档、测试、Issue 与 PR 中禁止写真人姓名、个人邮箱、手机号或微信号；联系人统一写 GitHub handle（`@handle`）。
- **不编造业务数据**：商品参数、价格、库存、成色、物流轨迹与官方销售额缺失时明确标示「未提供 / 无法确认」，禁止猜测或伪造。

---

## 3. 架构与消息安全铁律

- **硬依赖边界**：适配层 `service/xianyu/`、`service/qq/`、`service/wecom/` 仅依赖 `service/core/`、`service/session/` 与 `service/config.py`，**严禁直接 import `service/agent/`**。跨层能力一律经 `service/core/` 的 `Protocol` 定义并在 `service/main.py` 运行期依赖注入组装。
- **契约先行顺序**：后端实现并跑通 `pytest` → 更新 [`docs/api-contracts.md`](docs/api-contracts.md) → 同步 `desktop/src/shared/` 类型、前端调用方与 `vitest` 测试。禁止调用或伪造未实现接口。
- **渠道范围**：仅维护 **闲鱼（`xianyu`）+ QQ 官方 Bot（`qq`）+ 企业微信（`wecom`）**；不引入个人微信接入代码、配置或 UI。同时必须完整保留 `agent/guard.py`、`agent/rules.py`、`agent/reply-rules.md` 与 `monitor/anomalies.py` 中拦截「加微信」等站外引流的业务安全护栏。
- **消息安全链（不可绕过）**：
  1. `agent/reply-rules.md` 始终作为 System Prompt 底座（Persona 仅在其后追加）。
  2. 会话处于 `paused` 或 `closed` 时绝不自动回复（`paused` 仅记录入站消息）。
  3. 所有对外回复必须强制经过 `agent/guard.py:check_reply()`（包含 `PluginRegistry` `after_reply` Hook 之后）。
  4. 受控 Tool-Calling Agent 仅允许调用显式注册的白名单工具并受 `AGENT_TOOL_MAX_STEPS` 约束；写入/协作工具必须记录审计；`request_human_takeover(reason)` 必须触发通知并自动 `pause`；超时、异常或超步数一律安全兜底转人工。
  5. 所有写操作记录审计并处理幂等、限流、超时与重试。

---

## 4. 执行流程与验收标准

1. **检查现场**：动手前运行 `git status` 并按第 1 节读取对应文档，保留队友已有未提交改动。
2. **最小改动**：只修改与当前任务直接相关的文件，遵循既有分层与代码风格。
3. **运行对应范围检查并如实汇报输出**：
   - 后端（`cd service`）：`uv run ruff check .`、`uv run mypy .`、`uv run pytest`
   - 桌面端（`cd desktop`）：`pnpm lint`、`pnpm tsc --noEmit`、`pnpm test`（涉及构建/打包时补跑 `pnpm build`）
   - 文档改动：检查全部 Markdown 相对链接可解析、文件末尾带换行、无隐私信息与密钥特征。
4. **同步事实源文档**：变更接口、环境变量、架构或里程碑时，同步更新 [`docs/api-contracts.md`](docs/api-contracts.md)、[`docs/configuration.md`](docs/configuration.md) 或 [`PROCESS.md`](PROCESS.md) 变更记录。

### 需维护者明确授权的操作

未经维护者明确同意，不得执行以下操作：
- 新增或删除依赖（`service/pyproject.toml`、`desktop/package.json` 及锁文件）；
- 修改打包/构建配置（如 `electron-builder.yml`、`electron.vite.config.ts`、`backend.spec`）；
- 修改 `.env`；
- 执行 `git commit`、`git push` 或发起/合并 PR。

### 完成判据（Done When）

- 对应范围的静态检查与测试全部通过，或在回复中如实说明未跑项及原因；
- 受影响的专题文档与 `PROCESS.md` 已同步；
- 无新增密钥、隐私信息、无效链接或范围外文件改动。
