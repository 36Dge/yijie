# Architecture Decision Records

ADR 用于记录跨仓、跨团队、长期影响的架构决策。

## 状态

- Proposed：提议中；
- Accepted：已接受；
- Deprecated：已废弃；
- Superseded：被后续 ADR 替代。

## 当前新增决策

- [ADR-0025：应用内置媒体 MCP 与显式能力优先](ADR-0025-builtin-media-mcp.md) — Accepted；用户已接受FEAT-172修订方案并授权开始本地实现；真实调用和发布另行授权。

- [ADR-0024：应用托管文档环境与普通对话内置能力](ADR-0024-managed-document-capabilities.md) — Accepted；Owner确认实施并批准真实验收，最新限定Kimi；Kimi两场景已验，MiniMax0次，未提交推送或发布。

- [ADR-0021：本地连接器产品状态、凭据和执行职责](ADR-0021-local-market-connector-authority.md) — Accepted；
  Owner 已依据 FEAT-157 需求/设计包授权逐步本地实施；固定非秘密产品状态与凭据分工，运行和供应商资格未通过不激活执行。

- [ADR-0020：本地定时任务权威、Codex 执行复用与正常生命周期](ADR-0020-local-scheduled-task-authority.md) — Accepted；
  Owner已接受FEAT-155本地方案及16小时例外；2026-09-23排除两项电源需求，系统通知延期；本地候选D4及2026-09-24五仓本地版本固化通过；完整来源与残余全仓门禁见FEAT-155报告50。

- [ADR-0019：Coze 工作流基础集成](ADR-0019-coze-workflow-foundation.md) — Accepted；
  FEAT-153 第 2 步用户批准及本地身份/编辑器设计已明确，运行集成与 D4 尚未完成。

## 模板

```markdown
# ADR-000X: 决策标题

## 状态

Proposed | Accepted | Deprecated | Superseded

## 日期

YYYY-MM-DD

## 背景

说明为什么需要做这个决策。

## 决策

说明最终选择了什么方案。

## 备选方案

说明其它可选方案及优缺点。

## 影响

说明对仓库、团队、发布、安全、成本的影响。

## 风险

说明可能的问题。

## 后续动作

- [ ] 动作 1
```

- [ADR-0022: FEAT-164个人本机日常启用范围](ADR-0022-feat164-personal-local-activation.md) — FEAT-164 当时获批的个人本机范围。原 Demo 身份已于 FEAT-179 切换时退役。

- [ADR-0026：应用内置视频MCP与供应商异步任务边界](ADR-0026-builtin-video-mcp.md) — Proposed；FEAT-173仅方案，沿用内置MCP/原凭据，明确查询、交付与停止边界。
