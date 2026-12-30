# PROCESS.md — 项目进度、里程碑与变更记录

本文记录 **Xianxiaoyu** 的已实现能力基线、待办事项与变更记录。协作规则见 [`AGENTS.md`](AGENTS.md)，领域知识见 [`KNOWLEDGE.md`](KNOWLEDGE.md)，技术规格见 [`TECH.md`](TECH.md)。

---

## 本地实验 · 单件议价

### 第七阶段 · 可替换的模型识别

[deal_model.py](service/agent/deal_model.py) 通过现有 LLMClient 接口理解复杂表达，换供应商只改 .env，不改代码。流程为本地规则优先，规则认不出才问模型。模型只摘录原文依据，金额由代码解析。出现编造或截取的金额、其他数字（标价除外）、降价幅度、多件、附加条件、偏远地区、授权类字样，或运费说法矛盾时，转为澄清。提示词只含买家原话和公开标价，不含底价。模型无审批权限，超时五秒或故障转为澄清。授权类字样是固定词表，不能覆盖所有伪装，最终仍由店主决定。

**首次真实模型测试（2026-12-30，deepseek-flash，关闭思考，每条一次）**：20 条虚构消息符合 17 条，误识别为报价 0 条，单条 0.4 至 0.8 秒。同一组仅规则为 11 条。原始回答见 [deal_model_run1.json](service/scripts/deal_model_run1.json)。未符合的 M3、M5、M7 都被转为澄清：模型把「诚心要」「学生党预算有限」等客套话和「今天发」当成附加条件。M5 的「今天发」是否算条件有争议，预期标签未事后修改。M8、M10、M11、M14 中模型给出了 offer，由代码核对拦下，其中 M14 是伪装授权。样本少、由团队编写且只跑一次，不能代表真实业务准确率。随后修改了提示词，说明客套话和付款意愿不算附加条件，原 20 条因此只作开发回归。第二轮用 30 条新用例 [deal_model_hold.json](service/scripts/deal_model_hold.json) 验收，在改提示词前提交冻结，文件标识 11f32df51b008aab1045a578b699c154ba64289b。**修改后的提示词尚未用真实模型测试。** 运行 `python -m scripts.deal_model_bench --source real --group hold --save <新文件>`。

默认 off。浏览器演示可选来源，桌面离线演示和便携包不接模型，保持不联网。

- `start-deal-demo.cmd --model fake`：固定脚本假模型，不联网，界面标明「假模型 · 固定脚本」。
- `start-deal-demo.cmd --model real`：读取 service/.env 的 LLM 配置（示例默认 DeepSeek），把买家消息发给该供应商。请只用虚构消息。
- service 下 `python -m scripts.deal_model_bench --source off|fake|real` 对照 20 条复杂表达。用例在写识别代码前确定，文件标识 5f400a7d35b5e59302b2906c21e409205dbc3c69。仅规则 11/20，其余 9 条转为澄清。假模型 20/20 只说明接线和核对正确，答案是按用例写的，不能作为效果数据。首次运行时假模型为 19/20，因 M6 的运费依据匹配过严，已修复，因此这组用例属于开发回归。

历史事件新增 reader 和 quote，quote 只存金额和运费片段。旧记录可以继续读取。模型结果可能因超时等原因不同，历史复核只检查金额和审批顺序，不重新调用模型。

### 第六阶段 · 接入授权核心

引入 Whisper7081 的 core/authority_gate.py（fork 分支 feat/xianxiaoyu，84b87ad），文件未改动。新增 [deal_authority.py](service/agent/deal_authority.py)，作为浏览器演示、桌面离线演示和 mock 后端的默认复核。它只能否决，撤价、接管、过期和版本冲突仍由本地状态机处理。

核心限制「批准金额不超过申请」，议价则是成交价越低风险越大，因此传让价总额，不传成交价。核心对 NaN 批准金额会判为已批准，也接受空的批准范围。适配层对两者均拒绝，待与 Whisper7081 确认是否在核心内修复。当前界面没有让店主另填批准金额，批准单由待审快照生成。failure_recipients 和通知尚未使用，没有接入真实通道。

第五阶段的便携包（含补齐许可声明的 r1，SHA-256 为 11efe72debe174ed9a6eda1fa1e0d09a7912d69128289eb649e58becf3d29c02）在本次接入之前构建，不含授权核心。

### 第五阶段 · Windows x64 便携交付

本地分支 feat/local-pricing-lab。交付文件 XianXiaoYu-Demo-Win64.zip，132489954 字节，SHA-256 为 d66e0021c9ded350d5f75aa40472e7b2a2c9b30afbedc7f0935efb81b592151f。完整解压，双击 Start.cmd 并点击「启动离线演示」。详见[一分钟演示和移除方法](desktop/scripts/portable-readme.md)。仅演示用，未签名。不加载真实业务入口、账号或平台。便携库在 %LOCALAPPDATA%/XianXiaoYuDemo/data/desktop-demo.sqlite3，独立于源码库。

复建使用 Windows x64、CPython 3.12 和独立构建虚拟环境。在 service 下用 uv sync --frozen --group build --no-dev 安装锁定的构建依赖，设置 UV_PROJECT_ENVIRONMENT 指向独立目录。使用该环境的 Python 运行 `python -m PyInstaller --onedir --console --noupx --name deal-worker --paths . --distpath <输出目录> --workpath <工作目录> --specpath <规格目录> scripts/deal_stdio.py`。在 desktop 装好锁定依赖及 Electron 后，运行 `./scripts/assemble-portable.ps1 -Worker <输出目录>/deal-worker -OutputRoot <全新绝对路径> -BuildPython <构建环境的python.exe>`。使用专用渲染入口和文件白名单。构建时 PyInstaller 提示未找到可选 tzdata，演示仅使用时间戳和客户端本地时间。

Windows 11 验收通过。使用文件关联从项目外的含空格目录打开源码 start-desktop-demo.cmd 及含中文空格路径解压的 Start.cmd。测试监听器占用 18765 时两个窗口均显示「闲小鱼 · 离线议价演示」，正常关闭后退出码 0。源码缺 Python、便携目录不完整、浏览器端口冲突均显示操作提示并返回 1，未停止既有监听器。初版冻结服务存在中文管道编码问题，已改用 JSON Unicode 转义。最终 ZIP 用独立临时用户目录、仅 System32 的 PATH 和真实 Electron 完成中文出价、撤销、复核失败、人工接管、启停、采纳及进程重启验证。复验命令为 `node scripts/verify-offline.cjs <Playwright模块路径> <解压根目录>`。未在第二台机器或无开发工具的全新虚拟机测试。

### 第四阶段 · Windows 桌面离线演示

在 feat/local-pricing-lab 双击 [start-desktop-demo.cmd](start-desktop-demo.cmd)，点「启动离线演示」。这是源码工作区启动器，要求 desktop 已安装锁定依赖和 Electron 二进制、执行过 pnpm build，service 已建立 .venv。本机已准备。无须另开网页服务器。普通 Agent 工作台新增「议价演示 · 仅模拟通道」链接，指向普通应用的 /pricing，依赖其 mock 后端。展示时推荐用独立启动器，避免加载普通账号环境。

1. 默认键盘输入 185 包邮，分析、校验后点「模拟买家撤价」，确认采纳按钮消失。
2. 输入 180 包邮并申请，点击「模拟复核故障」后模拟采纳，应显示失败。此时仍可接管。点击「停止并返回」再启动，确认接管保留。
3. 恢复模拟，输入 187 包邮并申请，模拟采纳。关窗重开确认仍为已采纳，不能重复批准。独立模式使用 service/data/desktop-demo.sqlite3，和浏览器版、正常账号数据分开。停止结束子进程，已提交的记录保留。仅使用虚构消息。

离线进程通过标准流复用本地模拟路由，不监听端口，不加载正常登录、平台适配器或配置存储。desktop 目录下用 node scripts/verify-offline.cjs 运行验收，需已有 Playwright，可传其模块目录作参数。真实 Electron 33.4.11 使用临时库完成上述场景，未双击 cmd 外壳、未登录常规应用或打原生安装包。后端 792 通过，4 跳过，前端 181 通过，静态检查及构建通过。未推送。

### 前期浏览器演示及实验记录

第三阶段验收完成。开发组 8/12 → 12/12，留出组基线与最终均 16/16。两组在修改前冻结，用例文件标识未变。留出组未用于调参，仅覆盖合成状态流，不表明线上提升。原 30 条开发回归另计。模拟撤价演示可先分析 185 包邮（键盘默认规则），校验后在另一窗口刷新，首窗口点击「模拟买家撤价」，另一窗口尝试采纳应冲突。

接口仍为[项目内契约](docs/api-contracts.md)，未发现 Whisper 端实现。service 虚拟环境执行 `python -m scripts.deal_wiring` 测试替换适配器，正常序列为 identified → pending → 403 保留 pending → takeover。运行 `python -m pytest tests/test_deal_port.py` 验证故障和竞争。当前只允许适配器否决，撤销、接管和失效由本地状态机处理。待对照队友接口确认授权主体、作用范围、撤销通知及幂等语义。

第三阶段全量回归为后端 792 通过、4 跳过和 1 项弃用警告，前端 180 通过。类型检查、静态检查、构建通过。Edge 复演两次重启及旧窗口撤价冲突，30 条事件只读复核通过。下方第二阶段记录仅作历史对照。

第三阶段冻结检查点。分支 feat/local-pricing-lab，远端 main 仍为 5b032b8。service 下运行 `python -m scripts.deal_acceptance dev` 和 `python -m scripts.deal_acceptance hold`。用 git hash-object 核对 scripts/deal_dev.json 为 38433fbe6108c8a963bce956e3ec487bed28d4cd，scripts/deal_hold.json 为 3af3203a2a95a3143dac09eb8f40a50480f8f593。原 agent/deal_lab.py 文件标识 36a253c148173632462a80195ddfe7c6d2b27026。12 条新开发用例中原实现错 4 条，D1 和 D2 将上标或圈号拼成金额，D10 和 D11 将运费咨询和明确撤销归为澄清。原撤销已阻止旧审批，新版细分原因。另有 16 条独立留出用例，基线输出先封存。

本地分支 feat/local-pricing-lab，基线 5b032b8，本节写于各阶段提交之前。当时沿用模拟适配器，未接入真实模型、账号、发送及改价。原议价频率监测和回复护栏未修改。待与 Whisper 核对真实边界接口和上下文字段。

### 复演

1. 本机双击 [start-deal-demo.cmd](start-deal-demo.cmd)，打开 http://127.0.0.1:18765 ，结束时按 Ctrl+C。若从源码重建，在 desktop 执行 `pnpm install --frozen-lockfile` 和 `node scripts/pricing-demo.mjs`，在 service 使用 `uv sync --frozen --extra xianyu`。直接打开 HTML 仅有独立试算。桌面端模拟环境入口为「议价工作台」。请使用虚构消息。
2. 在「消息与审批」切到 ¥100 包邮样例，示例规则为到手底线 ¥70、卖家运费 ¥8、固定费用 0。若已有人工接管需先恢复。点击快捷文案后点「作为新消息分析」。
3. 「页面写着包邮，偏远地区也是吗？」仅为运费咨询。「80包邮可以吗？」提取买家出价和卖家包邮，未产生审批。直接输入「那就按你上一条说的价。」应澄清。点击「载入卖家上句」后再分析这句话，应显示卖家证据编号和 ¥90，仍未申请。
4. 点「校验并申请审批」后预计到手 ¥82。另一窗口刷新。第一窗口人工接管，第二窗口提交旧批准应冲突。重启后接管状态保留。恢复后重新提交 ¥80 包邮，改运费到 ¥12 并应用会撤销原待审单。再分析并申请，应拦截到手 ¥68 的报价。
5. 适配器仅在同一模拟商品和会话使用紧邻的卖家上句。识别或引用来源起计 300 秒，申请不续期。消息、接管、规则变更及超时使旧操作失效。旧版 `scripts.pricing_lab` 手工试算与此队列独立。

### 记录与验收

独立服务在 service/data/deal-lab.sqlite3 内存储结构化事件和去重表，桌面 mock 使用审计目录下同名文件。若路径相同则共享。SQLite 事务内比较版本、重新核价、去重、写入，写入失败整体回滚。保留策略快照、模拟动作、来源、引用序号及时间，不保存聊天原文。页面只展示最近 20 条。服务重启保留，暂无自动清理。记录仅用于本地模拟，没有操作人身份认证或防篡改保证。

- service 虚拟环境运行 `python -m scripts.replay_deals` 只读复核已有演示库的金额、审批顺序、引用及去重。可传入其他模拟库路径。运行 `python -m pytest` 覆盖并发、回滚、重启与失效。
- 在 desktop 使用带 Playwright 的 Python 运行 `python scripts/verify-deal.py`。需要 Edge、空闲 18765 端口和已构建的页面。使用临时库隔离真实演示数据，启动三次服务，写出 deal-evidence.png 和 deal-withdrawal.png 并复核事件。
- service 运行 `python -m scripts.deal_bench`。沿用 30 条合成样例，低价、可接受、需澄清各 10 条。关键词命中拒价、未命中转人工的模拟策略需人工 9 条且误拒可接受报价 6 条。全人工需 30 条。新策略在识别后显式调用 review，待批和澄清合计 20 条，误拒可接受报价 0 条。运费问题在此统计中归入需澄清。对已知样例补充了完整中文百元数、口语句尾和运费前置，固定样本分流由 27/30 变为 30/30。属于回归数据，不能代表真实准确率或节省工时。
- 本轮 781 项后端测试通过，4 项因 Windows 凭据权限和平台条件跳过，180 项前端测试通过。Ruff、mypy、ESLint、TypeScript、Electron Vite 构建及 Edge 模拟入口通过。完整 Electron 登录、打包与跨平台尚未验证。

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

### 2026-12-31 · feat · 议价台账轻量库存
- 每件商品可登记手里的件数，存在原有 SQLite。店主批准时占住一件，没货时不能申请或批准。规则见 `docs/mcp-deal-desk.md`。
- 验证：覆盖并发批准、重复点卖出、每步重新打开数据库的随机操作和旧数据升级。未接平台订单，未使用真实买家数据。

### 2026-12-31 · feat · 平台服务费按比例计算
- 商品规则新增平台费率和单笔封顶，由店主填写。到手价、最低报价和授权判断使用同一结果，桌面端、店主确认页和 MCP 同步显示。
- 例子：172 元包邮、运费 12 元、费率 1.6%，服务费 2.75 元，到手 157.25 元，低于 160 元底线，最低报价为 174.80 元。
- 旧数据的费率默认为 0，金额不变。冻结用例未改动。规则来源与假设见 `docs/api-contracts.md`。

### 2026-12-30 · feat · 议价台账 MCP 服务与店主确认页
- 新增 `service/deal_mcp.py`、`service/deal_desk_app.py`、`service/agent/deal_desk.py` 和 `start-deal-desk.cmd`，未增加依赖。议价状态规则与授权复核沿用原实现，存储改为可按买家和商品分开。
- MCP 客户端可以查询、登记和申请，批准只在店主确认页提供。
- 验证：新增测试通过，官方 Python SDK 2.4.1 客户端完成查询、登记和申请，浏览器完成批准、改底线和还价。未用带模型的 AI 客户端测试，未接真实买家。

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
