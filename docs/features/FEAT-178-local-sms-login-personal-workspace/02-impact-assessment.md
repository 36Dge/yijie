# 代码现状与改动范围

2026-11-30 从 `CrossBSD` 多仓工作区只读核对。基线为起草前的本地 HEAD，所列仓库的工作区当时均干净。远端按[仓库清单](../../../repos.yaml)逐一核对。下游仓仅用于调查。Runtime 仓记录的上游版本为 0.144.6，canonical schema 采用 stdio。此处引用源码基线，未启动或认定某个已安装制品。[Runtime 版本与协议](../../../../yijie-codex/.yijie/schemas/app-server/baseline.json)

| 仓库 | 分支 | 完整 HEAD | 现状与所需工作 |
| --- | --- | --- | --- |
| yijie | chore/retirement-baseline-20260905 | 986a906655b473c454bf41c8acb16b770ebfb18a | 记录本需求、评审决定与验证。 |
| yijie-desktop | feat/feat164-primary-20261028 | 5ba621d4f575a3964b4d55d50e94732bc720eb8b | 两个现有脚本均进入同一 Demo launcher。新 launcher 需要专属 app 标识、数据根和登录门。原生聊天启动目前从环境获取 owner/tenant，必须接入登录后 API 的权威结果。 |
| yijie-api | feat/feat-126-foundation-closure | a683969a2ef04810ee8f3cf22d25e080f3053549 | 已有 users、user_identities、tenants、tenant_memberships 及 RBAC。ResolvePrincipal 对未知身份返回错误。需在开户时一次性发放 30.00，并在新轮次受理时核验该账号余额。 |
| yijie-infra | feat/feat-126-s10e | 1e9a7a91694cedad0031b7fe2842298ea96c15ea | FEAT-125 有固定版本 Keycloak、Caddy、PostgreSQL 和专用合成 realm，注册默认关闭。复用部署方式，新建 FEAT-178 独立项目、realm、数据库、证书绑定和短信适配，号码由新环境的身份服务处理，按用户的发码操作交给阿里云及送达链路。原合成环境及业务库不保存原号。 |
| yijie-contracts | feat/feat164-primary-20261028 | d5985f3abc3e76d0e51a96c0fc2223923a529bae | 权威源包含 me/tenants、me/capabilities、creator-private tasks v2 与本地积分契约。需新增开户、账号积分读取、对话发送受理和受信结算绑定契约。 |
| yijie-agent-host | feat/feat164-primary-20261028 | afe0d9e6310af2dc12aa9efa6d22d0bee41d6e3d | 现有 Recorder 用 Host Home 派生 Demo 积分 scope。待送事件与余额读取依赖同一 recorder。新入口须把每次派发、回执和恢复绑定到原账户。 |
| yijie-codex | chore/retirement-baseline-20260905 | 54bc9de9092a604863abe46aaaea8a4ead436368 | 只读复核。沿用 thread/start、read、resume、执行与审批机制。原生 account/login 面向模型服务账号。易界用户、租户、账本归产品服务管理。无需 Runtime 源码改动。 |

## 三条直接影响方案的调用路径

1. **用户与任务。** 现有 `ResolvePrincipal` 仅通过 `(issuer, subject)` 查已有用户。受保护的 `POST /v2/tasks` 由 API 写入已验证用户和租户，详情 SQL 同时限定任务、租户和创建者。列表来自 Desktop 的本地会话数据。新增开户要在旧身份查询前有独立的已验令牌入口。现有 API 验证结果只包含 issuer 与 subject，当前 Native 传输也只允许有限的固定操作。v2 创建任务的去重窗口为 24 小时，账号发送需另有持久关联。[身份查询](../../../../yijie-api/internal/modules/identity/application/service.go) · [用户、租户与角色表](../../../../yijie-api/internal/platform/migrations/sql/00002_expand_identity_tenancy_rbac.sql) · [任务读写](../../../../yijie-api/internal/modules/tasks/infrastructure/postgres/repository.go) · [现有 Public API](../../../../yijie-contracts/openapi/public/public.yaml)
2. **桌面与会话。** Native ChatScope 和 SQLCipher 查询已按 owner、tenant 筛选，当前初始化仍读取 `YIJIE_CHAT_LOCAL_OWNER_USER_ID` 和 `YIJIE_CHAT_LOCAL_TENANT_ID`。定时任务的授权分支限于 Demo。登录模式须在已验证的身份切换完成后构建新作用域，并让 UI 的真实首页、侧栏、附件和历史复用它。[聊天启动](../../../../yijie-desktop/src-tauri/src/chat/mod.rs) · [本地数据库](../../../../yijie-desktop/src-tauri/src/chat/database.rs) · [定时授权](../../../../yijie-desktop/src-tauri/src/native_auth/runtime.rs) · [首页路由](../../../../yijie-desktop/src/router/index.ts)
3. **积分。** Host 从本地目录派生 `scope`，给 worker 设置 Demo 环境。API 的 `turncredits.New` 用固定 owner、tenant 建账并授予 Demo 初始额。余额、流水、回执表已有按 scope 的主键。账号模式可复用流水唯一键、结算时锁定账户行及按实际消耗扣减余额的逻辑。不同之处在于个人开户赠 30.00，并在每次新轮次派发前由 API 核验已结算余额。既有 Demo worker 把数据库固定到本机日常库。新账号只能复用计量和记账代码，不能绕用该 worker。当前账户浮层直接展示“本地 Demo 用户”，登录态也需接入真实显示数据。[Host Recorder](../../../../yijie-agent-host/internal/turncredits/recorder.go) · [账本开户](../../../../yijie-api/internal/modules/turncredits/ledger.go) · [积分表](../../../../yijie-api/internal/platform/migrations/sql/00010_local_turn_credits.sql) · [现有结算逻辑](../../../../yijie-api/internal/modules/turncredits/policy.go) · [桌面对话发送入口](../../../../yijie-desktop/src/pages/chat/ChatPage.vue) · [现有账户浮层](../../../../yijie-desktop/src/components/yijie/YjCreditPopover.vue)

另核对了目前的分支入口。桌面端首发与续发各自存在普通、多模型、专家及连接器的提交路径。Host 明确记载 client user message ID 仅用于关联，原生 `turn/start` 不提供易界发送的幂等保证。Native 的鉴权状态可能恢复旧 refresh，应用外壳在路由组件外挂载，侧栏会主动加载本地持久状态。这些都是专属登录入口需要处理的位置。[发送分支](../../../../yijie-desktop/src/stores/chat.store.ts) · [Runtime 调用语义](../../../../yijie-agent-host/internal/codex/session_protocol.go) · [认证状态](../../../../yijie-desktop/src-tauri/src/native_auth/runtime.rs) · [应用外壳](../../../../yijie-desktop/src/components/yijie/YjAppShell.vue)

[原生 OIDC 配置](../../../../yijie-desktop/src-tauri/src/native_auth/config.rs) · [本地身份服务配置](../../../../yijie-infra/config/feat-125-local/keycloak/realm.json) · [Runtime 原生方法与测试入口](../../../../yijie-codex/codex-rs/app-server-protocol/src/protocol/common.rs) · [Host 会话协议](../../../../yijie-agent-host/internal/codex/session_protocol.go)
