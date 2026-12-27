# 安全策略（SECURITY.md）

本文档说明 **Xianxiaoyu** 的安全边界、凭据隔离机制与安全事件/漏洞处置方式。

## 1. 支持范围

当前仅维护独立参赛分支的主线版本（`Xianxiaoyu/`）。

## 2. 凭据与密钥隔离

- **后端（`service/`）**：所有密钥与凭据一律以 `SecretStr` 从环境变量读取（详见 [`docs/configuration.md`](docs/configuration.md)）；严禁写入代码、日志、审计 JSONL、API 状态响应或提交历史。
- **桌面端（`desktop/`）**：
  - LLM API Key、QQ / 企业微信凭据、MCP 鉴权头、应用级管理密码哈希与找回答案哈希均由 Electron 主进程通过 `safeStorage` 加密存储，启动子进程时注入环境变量；
  - 渲染进程保持 `contextIsolation: true`、`nodeIntegration: false`、sandbox 开启，零密钥接触；
  - 闲鱼 Cookie 仅保存于系统钥匙串（Windows Credential Manager，`service/xianyu/credentials.py`），不落 `.env` 或普通配置文件。
- **本地忽略规则**：`.env`、`service/data/`、`*.jsonl`、`desktop/release/` 等已在 `.gitignore` 中排除。

## 3. 本地 HTTP API 与回调安全

- **本地鉴权**：除 `/healthz`、`/docs`、`/openapi.json`、`/redoc` 及平台带自身签名的回调路由（`/api/qq/events`、`/api/wecom/events`）外，所有 `/api/*` 请求默认开启 `LOCAL_API_TOKEN` 鉴权（`X-API-Token` 或 `Authorization: Bearer`）与 `Host` / `Origin` 本机来源校验。
- **QQ Webhook 回调**：校验 `X-Signature-Ed25519` 与时间戳防重放；`op=13` 地址校验要求匹配 `QQ_VALIDATION_TOKEN`，防止签名预言机滥用。
- **企业微信回调**：校验 `msg_signature`（SHA-1）并使用 `EncodingAESKey` 执行 AES-256-CBC 加解密。

## 4. 内容安全与隐私保护

- **输出硬护栏**：所有对外回复（包括经过插件 `after_reply` Hook 后的文本）必须经过 `service/agent/guard.py:check_reply()`，拦截乱报价、交期承诺、绝对化用语、隐私索取与站外引流。
- **本地数据脱敏**：学习流水、客户档案、群答疑上下文及 `scripts/xianyu_probe.py` 输出均对手机号、邮箱与长数字串进行脱敏处理。
- **公开仓库隐私**：禁止在代码、文档、测试、Issue 或 PR 中提交任何真人姓名、邮箱、手机号、微信号或真实买家信息。

## 5. 泄漏处置与问题反馈

- **发现密钥或 Cookie 泄漏**：
  1. 立即到对应平台（LLM 厂商 / QQ 开放平台 / 企业微信管理后台 / 闲鱼官网）吊销或重置凭据；
  2. 闲鱼 Cookie 执行 `cd service && uv run python scripts/xianyu_login.py --clear`；
  3. 更新本地 `safeStorage` 或 `service/.env` 并重启服务。
- **报告安全问题**：请通过仓库私有渠道联系维护者（GitHub handle），切勿在公开 Issue 或 PR 中粘贴有效密钥、真实 Cookie、完整抓包或个人隐私数据。
