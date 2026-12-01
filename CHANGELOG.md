# Changelog

本项目的所有重要变更都会记录在此文件中。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [1.2.1](https://github.com/citrusjunoss/anyrouter-check-in/compare/v1.2.0...v1.2.1) (2026-12-01)


### 文档更新

* add supported platforms and referral links table to README ([c64853c](https://github.com/citrusjunoss/anyrouter-check-in/commit/c64853c2edf610aacdca9075ceae331f23f30b8d))
* readme.md 增加公益站推荐 ([9aca13e](https://github.com/citrusjunoss/anyrouter-check-in/commit/9aca13ef5f040024a8f03c07f5a5bad5a3b24499))

## [1.2.0] - 2026-12-01 - AnyRouter / NewAPI v1 改版适配

### Added

- 适配 AnyRouter / NewAPI v1 新版前端（React + Tailwind / shadcn Base UI）与标准手动签到接口 `POST /api/user/checkin`。
- 浏览器登录验证自动捕获 `/api/user/login`、`/api/user/auth/refresh` 与 `/api/user/self` 中的 `Authorization: Bearer` 访问令牌，并透传至后续签到与用户信息请求。
- `AccountConfig` 新增可选 `access_token` 字段，支持直接使用系统访问令牌（Bearer Token）执行签到。
- `ProviderConfig` 新增 `console_path` 配置项（默认 `/console`，内置 `anyrouter` 为 `/profile`），支持自定义登录后验证路径。
- 补充 NewAPI v1 Provider 默认值、Bearer Token 捕获、`/api/user/checkin` 响应处理及 `access_token` 配置的单元测试。

### Changed

- 更新内置 `anyrouter` 默认配置：`login_path` 改为 `/sign-in`，`console_path` 改为 `/profile`，`sign_in_path` 改为 `/api/user/checkin`。
- 优化 `execute_check_in` 响应解析：签到成功时支持输出 `data.quota_awarded` 奖励金额，非 200 响应时提取后端错误 `message` 便于排错。
- 扩展浏览器登录选择器、弹窗自动关闭（`utils/popups.py`）与会话检测，兼容 shadcn/Base UI（`data-slot`）、`/sign-in`、`/profile`、`/dashboard` 及 `new_api_has_session` Cookie，同时保持对旧版 Semi Design 站点（如 `agentrouter`）的向后兼容。
- 更新 `README.md` 认证方式说明、配置示例、自定义 Provider 字段与调试排障文档。

## [2026-06-09] - 浏览器登录、代理订阅与调试体系

### Added

- 迁移至 Linux + CloakBrowser 运行环境，新增邮箱/密码浏览器自动登录（使用邮箱密码登录时可省略 `api_user`）。
- 支持按 Provider 配置浏览器 Profile 持久化（`persist_profile`）与代理开关（`use_proxy`）。
- 新增 GitHub Actions Mihomo 代理订阅脚本（`PROXY_SUBSCRIPTION_URL`）与自动化生命周期管理，修复并完善 `agentrouter` 支持。
- 新增 `DEBUG_MODE` 调试模式：支持详细日志输出，并在 GitHub Actions 中自动上传 `checkin_screenshots/` 调试截图 artifact。

### Changed

- 模块化浏览器登录工具（`utils/browser.py`、`utils/popups.py`、`utils/proxy.py`、`utils/debug.py`），支持自动关闭公告弹窗、中英文登录表单适配与 `/api/user/self` 会话验证。
- 启用无缓冲 stdout/stderr 日志与 GitHub Actions 浏览器 Profile 缓存，提升 CI 运行可观测性与稳定性。

## [2026-02-23] - 代码质量体系与通知增强

### Added

- 引入完整 PR 质量检查体系：Ruff（Lint & Format）、MyPy、Bandit、Pytest、Codecov 与 pre-commit 钩子。
- 新增 Bark 推送通知渠道与邮件通知自定义发件人（`EMAIL_SENDER`）。
- 新增签到前后余额对比与收益计算展示，并补充在线 Secrets 配置生成器链接。

### Fixed

- 将“今日已签到”等重复签到响应视为成功状态而非失败。
- 修复手动签到判断逻辑与 Bark 环境变量读取问题。

## [v1.1.0] - 2025-07-14

### Added

- 新增 WAF Cookie 绕过能力，解决站点防爬拦截导致的签到失败问题。

## [v1.0.0] - 2025-07-13

### Added

- 初始版本发布：支持 AnyRouter 多账号定时自动签到、余额变化检测与多渠道消息通知。
