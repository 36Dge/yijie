# FEAT-178 方案审计与修正记录

**2026-11-30 · 方案已修订，实施尚未开始。** 审阅了需求包的 12 份原有 Markdown 和机器清单，对照七仓本地源码基线、已接受的身份/存储/计划决策及阿里云公开规范。下表中的“修正”指已经写回主方案和验收定义，产品用例均未执行。[需求](01-requirements.md) · [契约](04-contract-change-plan.md) · [技术设计](05-technical-design.md) · [验收步骤](06-test-plan.md)

| 编号 | 原方案的问题与实际影响 | 已写回的修正 | 验收 |
| --- | --- | --- | --- |
| R01 | 原文允许为新服务选空闲端口。端口属于 issuer，变动或身份卷重建会改变外部身份键，同一号码可能得到新空间和第二份奖励。 | 首次配置后固定 issuer、端口、realm、client 与数据卷。索引密钥换代双读并原子关联原 subject。环境不完整时进入恢复。 | AC-04、AC-11、AC-14、AC-16 |
| R02 | Native 有效旧 refresh 可返回 SignedIn，路由和应用外壳会提前初始化。API 验证结果只含 issuer/subject，无法单凭该结果证明本次为短信交互。 | 独立登录壳和登录代。Native 验本次 ID token，API 验专属 access token 的客户端和短信声明。重开、取消、回调过期均作废旧尝试。 | AC-01、AC-08、AC-14 |
| R03 | 短信有效期与原生 300 秒回调从不同时点开始。发码超时可能已经产生费用，OutId 只透传。原方案未规定预算何时占用。 | 用最早截止提示重开。发码前持久占用预算/冷却，未知结果不自动补发，验码按当前代单次消费。配置工具才能访问密钥。 | AC-03、AC-09、AC-14、AC-15 |
| R04 | 开户契约只返回 ID，技术文档却说重试返回余额。也没有区分开户已提交后关窗和开户失败，或个人空间定位与多租户授权。 | 单事务建个人空间、成员、唯一奖励和账本。201/200 返回同一组 ID，余额单独鉴权查询。明确提交前后取消、零/多成员、已停用或缺失映射的处理。 | AC-02、AC-04、AC-08、AC-11、AC-16 |
| R05 | 新目录不足以覆盖现有通用钥匙串项、WebView 的已读/排序及原生工具权限。Full 会映射成无限制文件模式。 | 独立钥匙串与数据根，作用域覆盖缓存、预览、通知、Host 与 Runtime。按已验证的原生有效文件策略开放工具，明确外部共享项目与个人库的边界。 | AC-05、AC-06、AC-18 |
| R06 | 原方案先受理再另建 v2 任务，中间失败会留半成品。v2 创建幂等仅 24 小时，多模型/专家/连接器也有各自的提交路径。 | 账号首发在同一 API 事务写任务、发送绑定及受理结果，续发核验原任务。保留独立的持久去重身份，各启用入口共用。 | AC-12、AC-13、AC-17 |
| R07 | API 收到请求与 Runtime 已执行之间无法做单一事务。Host 源码明确 client user message ID 只是关联标识，不能保证自动重试只执行一次。 | 草稿、受理、Host 派发与原生结果分别记证。可能已发出时只查回原状态，不自动重发。确认未派发后才能按原操作恢复。 | AC-08、AC-13、AC-17 |
| R08 | 现有 worker 只连 Demo 库，不能直接用于个人账本。已有计量允许迟到分摊修正已结算总额，一概按“只有一笔扣费”会漏扣或重扣。 | 账号 API 独立解析账本和服务身份。重复事实零增量，新增有效事实仅记差额。区分余额 0、负数、待结算、503 和旧版本响应。 | AC-07、AC-12、AC-13、AC-19 |
| R09 | 现有 revoke 调用忽略网络返回。界面退出、本机凭据删除、远端撤销、Host 正常结束原来没有独立判据。 | 先锁本机、作废原代并保管 A 的待送事实。仅可撤销的旧项不得恢复登录。确认本机隔离后 B 才能激活，远端未确认单列，无法安全停止使用 STOP_PENDING。 | AC-07、AC-10、AC-18 |
| R10 | 原机器清单在 S1 前的 G2V 要求完整 A/B 和积分用尽，实际依赖 S3/S4。双账号实测与公开、生产或付费授权也需要分开取证。 | G2A 和工具资格检查后只做单账号最小联通。完整 A/B、用尽、回执及退出留在切片/最终实测。机器清单补上未来的逐用例执行入口，实际结果仍为 NOT RUN。保留 G1 及后续审批状态，单列真实短信/预算及本机激活条件。 | S1–S4、G2V、最终验收 |

### 主要源码与外部依据

- R01–R04 对照精确 issuer 配置、外部身份映射、Native 恢复逻辑、API 验证声明和供应商业务结果。[Native 配置](../../../../yijie-desktop/src-tauri/src/native_auth/config.rs) · [回调时限](../../../../yijie-desktop/src-tauri/src/native_auth/loopback.rs) · [已验声明](../../../../yijie-api/internal/platform/authn/verifier.go) · [身份表与唯一约束](../../../../yijie-api/internal/platform/migrations/sql/00002_expand_identity_tenancy_rbac.sql) · [OIDC 认证请求](https://openid.net/specs/openid-connect-core-1_0.html#AuthRequest) · [阿里云发码](https://help.aliyun.com/zh/pnvs/developer-reference/api-dypnsapi-2017-05-25-sendsmsverifycode) · [阿里云验码](https://help.aliyun.com/zh/pnvs/developer-reference/api-dypnsapi-2017-05-25-checksmsverifycode)
- R05–R07 对照界面存储、文件策略、发送分支、24 小时去重和 Runtime 操作事实。[组件启动读缓存](../../../../yijie-desktop/src/components/yijie/YjAppShell.vue) · [本机密钥](../../../../yijie-desktop/src-tauri/src/chat/keychain.rs) · [执行权限映射](../../../../yijie-agent-host/internal/codex/runtime_permissions.go) · [发送分支](../../../../yijie-desktop/src/stores/chat.store.ts) · [任务去重与事务](../../../../yijie-api/internal/modules/tasks/infrastructure/postgres/repository.go) · [Host 原生请求](../../../../yijie-agent-host/internal/codex/session_protocol.go) · [计划恢复与未知派发](../../adr/ADR-0020-local-scheduled-task-authority.md)
- R08–R10 对照 Demo worker、差额入账、撤销实现及本机交付规范。[worker 的数据库边界](../../../../yijie-api/cmd/turn-credits/main.go) · [账本调整](../../../../yijie-api/internal/modules/turncredits/policy.go) · [撤销调用](../../../../yijie-desktop/src-tauri/src/native_auth/oidc.rs) · [Native 登录/退出](../../../../yijie-desktop/src-tauri/src/native_auth/runtime.rs) · [阶段条件](../../dev/codex-feature-delivery/QUALITY_GATES.md)

### 仍需实证或评审的事项

系统浏览器承载表单及账号入口的文件访问范围仍是产品评审项。阿里云账号的签名/模板和受控号码、两端证书信任、目标 Mac 的钥匙串及 Runtime 有效策略需实机确认。API/Host 需以最终契约验证兼容、晚到差额和可能已派发的恢复路径。需求方要求的 +30.00、余额零或负时禁止新发送并弹窗、已受理任务可按实际费用扣为负数，均已保留。本次审计不代表 G1 批准或实机验收通过。[验证记录](08-verification-report.md)
