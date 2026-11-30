# FEAT-178 暂停记录

此页保留 15:31 的历史快照。需求方随后恢复实施，短信配置工具已改用普通登录钥匙串，账号客户端继续沿用开发签名。当前状态见[实施记录](12-implementation.md)。

2026-11-30 15:31（北京时间），需求方要求暂停实施和验收。暂停点在 G2V 的 macOS 签名与钥匙串预检。G1 方案、G2 实施准备和 G2A 实际契约已确认，单账号真实短信链路和双账号产品验收均未完成。恢复以需求方再次明确指示为准。

## 工作区与运行状态

唯一新增的 Git 提交在 `yijie-contracts`。需求方已授权本地提交并确认四个消费仓可以按这一版本联通。所有代码保留在原工作区，未推送。下表是写入暂停记录前的快照，末列依次为已跟踪改动文件数和未跟踪文件数。

| 仓库 | 本地分支 | 当前 HEAD | 改动 / 未跟踪 |
| --- | --- | --- | --- |
| yijie | chore/retirement-baseline-20260905 | `986a906655b473c454bf41c8acb16b770ebfb18a` | 0 / 16 |
| yijie-contracts | feat/feat164-primary-20261028 | `71beb21a50b850803e9f7bb72e18ec9a54bc1727` | 0 / 0 |
| yijie-api | feat/feat-126-foundation-closure | `a683969a2ef04810ee8f3cf22d25e080f3053549` | 5 / 27 |
| yijie-desktop | feat/feat164-primary-20261028 | `5ba621d4f575a3964b4d55d50e94732bc720eb8b` | 17 / 13 |
| yijie-agent-host | feat/feat164-primary-20261028 | `afe0d9e6310af2dc12aa9efa6d22d0bee41d6e3d` | 1 / 3 |
| yijie-infra | feat/feat-126-s10e | `1e9a7a91694cedad0031b7fe2842298ea96c15ea` | 0 / 15 |
| yijie-codex | chore/retirement-baseline-20260905 | `54bc9de9092a604863abe46aaaea8a4ead436368` | 0 / 0 |

- 暂停前，专属业务数据库有 0 个个人工作空间、0 个手机号身份、0 次发码配额使用。本轮未录入真实 AccessKey，未发短信，未发起付费模型调用。
- 暂停收尾只涉及本需求启动的服务。专属 API 收到正常退出信号并以 0 退出。Infra 的 `scripts/personal-local.py stop` 以 0 退出。四个专属容器均已停止，Keycloak 记录正常关闭，端口 19443、19445 已无监听。
- `yijie-feat178-accounts-pg` 和 `yijie-feat178-identity-pg` 两个命名数据卷均已确认保留。暂停操作未涉及 Demo 和其他项目的服务。

## 已有实现与证据

| 部分 | 暂停前实际取得的结果 |
| --- | --- |
| 契约 | 三份权威 OpenAPI 和生成的 Go、TypeScript 类型已固定。API、Desktop、Host、Infra 四份消费锁均已核对。契约 lint、本族生成一致性、新旧公共操作定向测试、与变更前及已发布版本的兼容性检查通过。全仓生成已知的两份既有来源记录差异见[实施记录](12-implementation.md)。 |
| 本机登录链路 | 独立账号入口为 `pnpm tauri:login-local`。原有 Demo 入口为 `pnpm tauri:dev` 和 `pnpm tauri:demo-fast`。独立 Keycloak 能返回 OIDC 发现文档和中文手机号登录表单，API 的就绪端点实际返回 204，未登录请求查询工作空间和积分实际返回 401。 |
| 开户、数据与积分 | API 已实现个人空间、成员关系、积分账户与 30.00 首登奖励的事务提交。使用两个合成身份和真实 PostgreSQL 完成组件验证，覆盖并发重复开户只奖一次、账户间受限读取、结算重放不重复扣费、余额为零或负时拒绝新发送。A 的样例余额为 30.00 → 0.10 → −0.25，B 为 30.00 → 0.00。短信挑战生命周期使用本地测试服务验证。 |
| Desktop 与 Host | 账号入口已生成未签名开发包。Native 库编译检查、前端类型检查与定向 ESLint 通过，四组前端和启动回归共 35 项通过。Desktop 已有登录、取消、工作空间与余额接线，Host 已有仅供 G2V 的受理绑定命令。普通账号的对话任务执行链路仍待接通。 |

跨仓版本和各阶段的状态见[机器清单](feature.yaml)，完整的产品标准见[本机验收方案](06-test-plan.md)。

## 阻塞与待验项目

- 已执行 `python3 -B scripts/qualify-feat178.py --vertical`。预检以 3 退出，分类为 `platform_failure`。当时本机有效代码签名身份为 0，专属短信程序用合成条目探测 Data Protection Keychain 时返回 `OSStatus -34018`。未产生已签名客户端的登录和开户凭据。
- 阿里云短信 AccessKey 安全弹窗、实机收码、验证码登录后进入“新建任务”、真实手机号只开户及赠分一次均待验证。未在聊天、命令或记录中收集真实凭据。
- A→B→A 的任务、会话、缓存、计划与积分隔离，真实迟到扣费、零分及负分时的“积分不足”弹窗，以及两种入口间的实机 Demo 回归均待验证。S1–S4、19 项产品验收和最终交付仍待完成。
- 用户禁止的强杀、篡改运行时、破坏权限、恶意 fixture 与攻击注入未执行，不对这些路径作验证结论。正常退出、幂等重试、并发与组件测试各自按实际覆盖范围记证。

## 恢复位置

收到需求方明确恢复指令后，从 G2V 继续。先核对上述 HEAD、四份契约锁和未提交工作区，在本机为 `ai.yijie.feat178.desktop`、`ai.yijie.feat178.sms-operator` 配置匹配的 Apple 开发签名与描述文件。入口支持 `FEAT178_DESKTOP_PROFILE`、`FEAT178_SMS_PROFILE` 指定本机描述文件路径。开发包位于 `yijie-desktop/.local/feat178/cargo/debug/bundle/macos/易界账号验证.app`。

签名与受保护钥匙串预检通过后，通过本机原生安全弹窗配置阿里云短信服务，再完成单个授权号码的真实登录、开户、Host 绑定与正常退出。随后按 S1–S4 接通普通会话，用 A、B 两个明确授权的账号执行登录注册、任务与会话隔离、首登赠分、余额拦截与跨零结算的正式验收。[实施计划](07-implementation-plan.md) · [本机验收方案](06-test-plan.md)
