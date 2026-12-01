# 当前实现与数据归属

| 已核对的工程事实 | 对 FEAT-179 的影响 |
| --- | --- |
| Desktop 的 `client:dev`、`tauri:dev`、`tauri:demo-fast` 共用日常开发启动器；独立账号入口使用另一启动器。桌面「易界.app」也是日常入口。 | 同时覆盖图形入口、命令、旧快捷方式及旧包。保留日常构建来源检查和增量启动体验。 |
| 通用导航已定义完整菜单。可见性同时取决于权限投影、编译开关和路由注册。店铺与工作流展示开关显式依赖 `demo_fast`，连接器另外依赖自己的开关。账号启动器启用聊天和权限界面，部分资源按可用性装配。个人开户的初始权限已包括 `store.read`、`plugin.read`、`workspace.use` 等，列表中没有 `connector.read`。 | 逐项核对 UI、Native、API 的实际权限契约和 Host 能力。补齐账号模式下的真实实现，避免将 Demo 权限一揽子授予每位用户。 |
| FEAT-178 的短信配置存两位收件人的受保护标识，发送与校验都会检查名单；另有持久预算、冷却、有效期及消费状态。账号发行方和数据库属于独立环境。 | 放开收件资格时同步调整配置工具、发码、验码与既有配置升级。保留原身份映射及账号库，不能通过重新生成索引密钥或换发行方来开放注册。 |
| 店铺看板包含模拟样本，工作流卡片合并真实对象和示例；本地工作流服务有固定 Demo profile 校验。个人 Host 当前还有独立文件权限及连接器使用边界。 | 客户端、服务和持久归属一起验收。将合法账号能力接到真实服务，同时保留正式产品的审批、资源授权及安全空态。 |

[启动命令](../../../../yijie-desktop/package.json) · [桌面入口](../../../../yijie-desktop/docs/development-client.md) · [菜单目录](../../../../yijie-desktop/src/navigation/app-nav.ts) · [权限投影](../../../../yijie-desktop/src/authorization/app-permission-policy.ts) · [路由](../../../../yijie-desktop/src/router/index.ts) · [账号启动器](../../../../yijie-desktop/scripts/login-local.py) · [账号角色](../../../../yijie-api/internal/modules/authorization/domain/permission.go) · [短信配置](../../../../yijie-api/internal/modules/personalsms/vault.go) · [发码与验码](../../../../yijie-api/internal/modules/personalsms/service.go) · [店铺样本](../../../../yijie-desktop/src/pages/store/StorePage.vue) · [工作流卡片](../../../../yijie-desktop/src/pages/workflows/workflow-cards.ts) · [工作流配置](../../../../yijie-api/internal/workflowlocal/config.go)

## 迁移盘点范围

| 数据及权威来源 | 交付时核对 |
| --- | --- |
| Desktop 的 Demo 本地任务引用，以及 API 中实际存在的私有任务、创建人/租户、事件及审计 | Demo 原生创建路径可直接以客户端引用作为绑定结果，并不要求 API 已建任务。分别盘点本地引用和真实服务端任务，按来源映射到目标的私有任务与会话。保留可验证的原始顺序和历史操作者。 |
| Desktop 原生 SQLCipher、本地工作区及账号界面状态 | 项目与安全引用、会话、消息、已落盘的草稿材料、项目书签、排序、已读、有效附件与媒体/文档产物。输入框内存草稿、预览句柄、删除作业和已过期记录单独清点。核对列表与内容、文件大小及摘要，保留历史深链或提供授权后的映射。 |
| 日常 Host、Codex Runtime、计划调度器 | 会话与 thread/rollout 映射、计划定义、运行/调度历史、已受理发送、待送事件和费用回执。已完成轮次仍可读；旧授权失效后，由目标账号重新取得必要授权。 |
| 工作流 API、Coze 及其存储 | 有归属的草稿、定义、版本、发布状态、执行记录与产物。共享模板/预置示例按版本核对一次，账号私有工作流逐个迁移。 |
| 店铺、技能/专家和连接器 | 真实绑定、本人配置、安装状态、自定义内容及受管资源引用；公共目录按版本同步。商户凭据由原凭据管理方验证可转移性，无法安全转移时保留业务记录并标记「需重新授权」。运营短信/模型密钥留在服务配置边界。 |
| 日常账本、个人账本与 Host 费用队列 | 日常账本的 scope 取决于原 Host Home，个人账本由工作空间的 credit_scope 指定，两者连接到不同数据库。盘点期初赠额、实际消费、调整、命令与物理调用关联、子轮次分摊、计价依据、已结算余额和在途费用。建立来源到目标的账务关联并逐项对账。 |

以上为按源码识别的类别。实施预演须从这台 Mac 的权威数据源形成实际清单，逐类填入已发现、迁移、共享、待重授权、冲突或无法读取的数量。未知项归零或由负责人逐项裁定，空库、旧副本及固定样例不能证明真实数据已迁完。

[会话存储边界](../../adr/ADR-0013-desktop-local-conversation-data-authority.md) · [本机数据保护](../../adr/ADR-0014-desktop-conversation-protection-and-deletion-boundary.md) · [个人数据目录](../../../../yijie-desktop/src-tauri/src/chat/personal_sends.rs) · [工作流存储](../../../../yijie-infra/compose/workflow-local.yml) · [个人执行策略](../../../../yijie-agent-host/internal/codex/personal_policy.go) · [Demo 账本](../../../../yijie-api/internal/modules/turncredits/ledger.go)
