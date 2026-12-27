# 开发原则与环境踩坑笔记

> 本文沉淀项目开发排序原则及 Windows / 沙箱常见环境问题与规避方案。
> 当前已实现能力、黑客松里程碑与变更记录请查看 [`../PROCESS.md`](../PROCESS.md)。

## 1. 开发与演进排序原则

1. **先验证不可控的外部依赖**：闲鱼侧依赖社区逆向的 `pyxianyu`（账号风控 + 登录态），QQ 官方 Bot 主动消息有条数额度；必须最早拿到真实结论，同时用 `mock` 通道保证离线开发与演示可随时复现。
2. **先立护栏，再接真实通道**：规则加载、审计日志、会话状态机、回复前校验属于“防事故基础设施”，一条发出去的错话收不回来。
3. **核心链路与可选增强解耦**：看板抓取（`@experimental`）只读、不驱动任何自动决策，绝不阻塞主链路；MCP / Vision / 分段发送等高阶能力均通过默认关闭或安全回退机制保持主链路稳定。
4. **每层可独立离线验收**：`pytest` 与 `vitest` 全部离线运行（本地假网关 / `MockTransport`），无需真实账号与公网即可完成回归。

## 2. 环境踩坑记录（可复用）

1. **Windows 沙箱下 `uv` 缓存路径受限**：若默认缓存目录报 `os error 5`，将缓存与受管解释器重定向到项目内目录（已在 `.gitignore` 忽略）：
   ```powershell
   $env:UV_CACHE_DIR = "$PWD\.uv-cache"
   $env:UV_PYTHON_INSTALL_DIR = "$PWD\.uv-python"
   $env:UV_LINK_MODE = "copy"
   ```
2. **Windows Git 后端 TLS 问题**：在受限环境下若 `git` 默认 `schannel` 后端报 `SEC_E_NO_CREDENTIALS`，可在仓库本地执行 `git config http.sslBackend openssl`。
3. **Windows 避免误用 msys2 Python**：部分终端里 `uv` 不识别 msys2 的 Python 环境；可使用 `uv python install 3.11` 安装受管解释器（`pyproject.toml` 已设 `python-preference = "managed"`）。
4. **依赖隔离策略**：`pyxianyu` 与 `playwright` 作为可选 extra 隔离（`uv sync --extra xianyu` / `uv sync --extra dashboard`），默认安装不拉取这两个重依赖/易变依赖。
5. **沙箱下 `pytest` 的 `0o700` 目录权限坑（已内置规避）**：`service/tests/conftest.py` 已在测试进程内将 Windows 沙箱下导致 `WinError 5` 的 `0o700` 放宽为 `0o777`，并在系统 temp 不可用时重定向 `tempfile.tempdir` 到 `.pytest-tmproot/`。
6. **PowerShell 中文 JSON 编码坑**：PowerShell 的 `Invoke-RestMethod` 发送中文 JSON 容易把中文变成 `??`（FastAPI 服务端 UTF-8 本身正常）。本地联调发送中文请求体请优先使用 Swagger `/docs`、Node `fetch`，或显式传入 UTF-8 字节体。
7. **electron-builder 中文路径问题**：打 Windows NSIS 安装包时，若工程路径含中文导致卸载器生成以 exit code 2 失败，请将输出目录指向纯 ASCII 路径再拷回 `desktop/release/`（详见 [desktop-development.md](desktop-development.md)）。

## 3. 真实通道验证风险提示

- `pyxianyu` 依赖社区逆向私信协议，存在账号风控与字段升级风险；联调时**务必先用测试小号**跑 `service/scripts/xianyu_login.py` 与 `service/scripts/xianyu_probe.py`，并保持桌面端一键暂停随时可用。
- QQ 官方 Bot 与企业微信智能机器人的接入清单与限制分别见 [`qq-bot.md`](qq-bot.md) 和 [`wecom-bot.md`](wecom-bot.md)。
