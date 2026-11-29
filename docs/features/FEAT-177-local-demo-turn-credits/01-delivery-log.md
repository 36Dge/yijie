# FEAT-177 工程设计与接入依据

2026-11-29 · 本机 Demo 工程设计与实施记录。工程目标是让一轮对话的真实用量能逐笔对上供应商回执，让轮末数字和设置里的余额能对上同一本账。[产品规则与算例](00-feature-brief.md) · [验收方案](02-verification.md)

## 当前结算版本

`cny-2026-11-29` 经迁移 `00012` 增加派发规格、豁免原因、命令与物理调用关联、根轮执行区间和子任务分摊记录。API 按版本选价，在同一账户事务中写余额和流水。Host 从原有 Rollout 读取执行区间，只更新已有计量轮；旧版后台派发任务先复用本地任务记录。用户撤回了 Kimi 企业账务补查，供应商查询无需配置。以下早期覆盖审计中的待核对条件，以本版决策为准。[当前规则与验收样例](10-settlement-exceptions.md)

## 审计后的实现选择

按用户要求先核对了原生模型、辅助线程、托管搜索、网页执行器、媒体供应商与市场工具。模型完成事件上游拥有实际请求身份和缓存分类，Host 已有供应商配置扩展点。本地实现把受管 Responses 服务配置接到 Host 内的计量适配器，逐字节转发同一供应商的结果，保留原始执行与审批机制。只落盘计量事实，不保存请求体、响应正文或凭据。没有新增 Runtime 补丁。[实施前回执审计](03-receipt-audit.md)

本地计费模块由 `yijie-api` 提供，在 Host 持有的私有管道内运行。它连接现有本地 PostgreSQL，按固定身份与持久环境命名空间授予额度。Host 在外部派发前把未决操作写入本机待送队列，API 持久确认后才出队。Native 继续用已有本地轮次绑定读取 Host，网页检索的授权令牌不承担计费身份。

## 从一次发送到一次扣分

1. Native 在现有本地身份和会话授权下，为本轮创建稳定的计费引用，随既有提交操作绑定产品轮次。Host 用已有 task/session/thread/turn 映射串起主请求、工具后续请求及子线程。新开的辅助线程（例如自动标题）在派发时显式继承发起轮次。相同会话中的下一次发送取得新的轮次引用。
2. 每个会产生外部费用的执行入口在派发前留存操作引用和价目版本。收到供应商回执后补足实际用量。Host 或执行适配器向本机 API 交付脱敏用量事实。发送方保存尚未确认的事实及游标，API 持久接收后才确认。正常重开时按原键补送，聊天消息流的内存重放窗口不承担账务恢复。
3. 本轮终态及其派生调用都已收口，且各来源的最后序号之前无缺项时，API 按价目分组结算。API 在同一事务内写明细、整轮扣分流水、账户余额和版本。先按本版五类规则处理失联、估算、分摊及豁免。仍在执行的付费任务或无法定价的模型用量可使整轮暂时待结算。原回答或媒体可以先交付。
4. Native 读取轮次摘要及其结算版本，账户余额读取该版本或更新的已提交值。Vue 格式化展示，已打开的浮层随结算刷新。切回历史时取该轮扣额，设置始终取当前余额。只读刷新不触发外部调用。异步视频后来取得的成功回执归于**创建视频的轮次**，后来查询视频的轮次只承担自身确实发生的费用。

## 采集覆盖和现有缺口

| 服务路径 | 可复用的事实 | 本需求需补齐的部分 |
| --- | --- | --- |
| 主模型、工具续答、子代理与辅助模型 | 固定 Runtime 在 `ResponseEvent::Completed` 同时取得 `response_id` 和 `token_usage`。原生推理记录有逐请求标识，`record_token_usage_info` 有既有扩展回调及测试。 | 从真实请求完成点投影最小计费事实，携带实际 provider/model、请求标识和计价所需分类。分开统计主模型、子模型、标题、压缩及实际调用模型的审批。不从文本长度或最后一次回答反推。原生事实来源见[请求完成点](../../../../yijie-codex/codex-rs/core/src/client.rs)、[原生用量回调](../../../../yijie-codex/codex-rs/core/src/session/mod.rs)、[原生推理记录](../../../../yijie-codex/codex-rs/rollout-trace/src/model/conversation.rs)和[标题请求](../../../../yijie-agent-host/internal/session/title.go)。 |
| 托管搜索、内置搜索/抓取、深度检索 | 原生 hosted 搜索与模型请求关联。Kimi REST 网页链有委派 operation、执行 claim 和结果。深度检索可能产生多个实际供应商操作。 | 在实际执行侧按适用价目确认次数。Kimi 的普通 REST 搜索要返回非空结果，抓取要有正文。托管搜索按已确认执行 ID 计次，缺记录省略该搜索。内置网页发送后超时或 502 的单项费用为零。把同一供应商搜索在流式事件、工具卡、API 记录中的多份观察合成一项。外层流程只在另有独立费用时计费。[Kimi 搜索定价](https://platform.kimi.com/docs/pricing/websearch) · [网页执行器](../../../../yijie-connectors/internal/webexecutor/http.go) · [既有派发记录](../../../../yijie-api/internal/modules/webretrieval/infrastructure/postgres/repository.go) |
| 内置图片 | Seedream 适配器已验证模型与输出并下载图片，现行结果主要用于交付。 | 在收到供应商响应时记录计费输入/输出张数、适用像素或场景档位，下载或保存失败仍保留已发生的费用。派发后生成事实与原图均丢失，按原请求档计一张。预览、重复下载同一产物不产生第二笔生成费用。[图片适配器](../../../../yijie-agent-host/internal/imagegen/seedream.go) · [方舟价目](https://docs.volcengine.com/docs/ark/model-pricing?__ssrDirect=true&lang=zh) |
| 内置视频 | Seedance 分为创建与查询，已有稳定的供应商任务 ID。当前查询解析模型、状态和结果地址。 | 创建时登记原轮次，成功时读取实际 `usage.completion_tokens`，按实际分辨率及是否有输入视频选价。轮询、重复取回、播放、保存不增加生成次数。实时结果未知且不可恢复时按已派发规格估算，当前缺省算例为 113.40 积分。[视频适配器](../../../../yijie-agent-host/internal/videogen/seedance.go) · [视频既有边界](../../adr/ADR-0026-builtin-video-mcp.md) · [方舟视频计价](https://docs.volcengine.com/docs/ark/model-pricing?__ssrDirect=true&lang=zh) |
| 技能、专家、市场连接器、工作流 | 所有连接器使用用户的第三方账户。原生 MCP 包装和市场派发的名称、返回结果、授权状态均不改变费用归属。 | 连接器、技能和专家自身不登记积分操作。专家、技能、工作流和 Code Mode 中如另有易界出资的模型、内置网页或媒体调用，在原轮次单独按官方人民币价计费。项目折扣不改变计分单价。旧版连接器占位通过本地来源绑定释放。[历史占位恢复](../../../../yijie-agent-host/internal/turncredits/market_upgrade.go) |
| 纯本地操作 | 本地文件读取、纯本地格式化、普通用户确认等可有调用记录而无供应商费用。 | 登记明确的免计费理由，记零。若脚本、技能或工具实际调用外部服务，追踪到该边界。无法识别的原生命令按次收 0.10 积分；同一已计价底层操作可用标识消除重复费。上线清单逐个匹配已启用工具、实际路线、单位和正常样本，新增来源也须接入。 |

当前 `thread/tokenUsage/updated` 有 `last`、`total`、`threadId`、`turnId`，缺少独立供应商请求 ID。`last` 还可能来自恢复或上下文重算，`total` 跨轮累计。Host 现有上下文快照用于输入框。原生 rollout/Goal 预算继续服务执行控制。FEAT-175 的费用测试器对缓存和档位作保守上估，只能借用其案例和来源，不能把预算估值入账。[固定通知 schema](../../../../yijie-codex/.yijie/schemas/app-server/generated-json-schema/v2/ThreadTokenUsageUpdatedNotification.json) · [Host 窗口适配](../../../../yijie-agent-host/internal/session/context_window.go) · [既有计量器口径](../FEAT-175-builtin-web-retrieval/23-q2-meter-and-native-execution.md)

## 账本、价目与接口

| 记录 | 唯一性与必要内容 |
| --- | --- |
| Demo 账户与授予 | 使用指定本地数据环境的稳定命名空间和 Native 确认的固定 owner/tenant 绑定账户。初次绑定时，在一个事务中创建账户及唯一的 `initial_grant` 流水，数额为 **1,000,000,000 个百分之一积分**。账户键跨进程重启、应用升级和会话切换稳定。启动次数、进程 ID、模型、会话和店铺均不参与账户分配。 |
| 官方价目 | 供应商、服务/模型、用量项、计价单位及单位数量、档位、原始人民币报价、来源地址、生效区间和不可变版本。派发时固定价目版本，按该次调用的真实规格选档，迟到回执沿用原版本。若当时缺价，保留发生时间与原单位，只接受覆盖该时点的可核验人民币报价或官方换算依据。调价新增版本，历史流水保留原价。 |
| 调用与用量事实 | 每次逻辑派发对应一个操作键。同请求的观测复用供应商请求/任务键。明细唯一键由来源、该实际费用的稳定键及用量项组成。原始数量、单位、用途、根轮次引用和价目版本支持复算。独立的两次真实调用即使用量相同也分别收录。冲突回执先核对，不能依到达顺序覆盖。 |
| 轮次结算与余额 | 每个根轮次只有一笔整轮扣分。输入、缓存、输出、工具等项可逐项复算。事务在账户行上串行更新或用版本比较重试，确保并行轮次各扣一次。余额以有符号整数存储，单位为 0.01 积分，版本单调递增。同一费用重复到达直接返回已记结果。 |

价目选择需要落实到实际请求。以 2026-11-28 核对的官方页面为例，MiniMax M3 标准档输入不超过 512k Token 时，普通输入、缓存读取和输出的报价分别为 **2.100、0.420、8.400 元/百万 Token**。Kimi K3 系列还可能按 TTL 收取缓存写入费用。计量侧要获取对应维度，不能用同一模型的单个平均价替代。正式费率条目保存原始精度与生效依据，产品稿中的混合算例使用单独的测试价。[MiniMax 定价](https://platform.minimax.cn/docs/pricing/overview) · [Kimi 模型定价](https://platform.kimi.com/docs/pricing/chat)

**读写边界。** 建议复用 `yijie-api` 的计费业务职责和本机 PostgreSQL，独立提供仅在 `local + demo_fast` 注册的积分模块。Native 根据当前权限与运行环境取固定主体，API 验证本机进程绑定。只读请求无需输入身份。图像、视频、模型和连接器的执行侧只上报用量，不能指定用户余额或直接扣分。WebView 仅可通过现有受限 Native 通道读取当前账户、当前可读会话中各轮摘要。实施时在正常启动器内装配本地模块及其就绪检查。积分读取不以网页检索 Key、浏览器登录或公网身份系统为前置条件。[后端业务分工](../../architecture/001-project-skeleton.md) · [本地主体](../../../../yijie-desktop/src-tauri/src/local_profile.rs) · [本地 API 进程装配参照](../../../../yijie-api/cmd/web-local-server/main.go) · [Native 会话权威](../../adr/ADR-0013-desktop-local-conversation-data-authority.md)

拟增加三个语义边界，字段名由 Contracts 定稿。

- **交付用量与收口事实**。受信生产端按原事实键提交用量、已证实免费或明确的未决状态，按来源提交已处理的末序号。API 返回持久接收的位置或既有回执。双层重复派发对应同一上游收费凭据时也只能产生一笔成本。
- **读取账户**。Native 获取当前账户的已结算余额（0.01 积分单位）及版本。首次授予随身份绑定原子完成。打开设置、刷新或重复查询只读。账户读取错误有独立状态。
- **按轮读取摘要**。Native 将界面可见的本地轮次映射为不含正文的计费引用，批量读取状态、可空总积分及账户版本。已结算的零是数值 `0`，等待用量、待定价和未启用的旧轮次都没有数值。提交后通知刷新，两处展示拒绝被旧版本响应覆盖。权限失效清除当前读数。

**数据生命周期。** 从启用后的新轮次开始绑定并记账。已有聊天可继续使用，其新轮次照常计费。旧轮次保留原展示。API 仅接收不透明的计费引用、脱敏操作键、用量及金额，不持有聊天正文、原始卷宗、提示词、图片、账户凭据或本地路径。删除聊天按原生命周期清除 Native 的会话映射。已扣金额仍属于本地账户。已派发的未决调用以独立计费引用接收迟到回执，不能借此恢复聊天。回退先停用新入口，保留已经提交的余额、流水和待结算事实。恢复时按原键补送。[会话删除与保护](../../adr/ADR-0014-desktop-conversation-protection-and-deletion-boundary.md)

## 实施顺序与工程基线

1. **契约先行。** 本次文档对运行契约的影响为 `none`。拟实施按 `additive` 设计，使用独立、可协商的版本化用量通道和读接口，保留旧聊天事件、严格解码器和旧请求原义。先验证旧端配新端的两个方向及旧数据读取，再启用生产端。如果必须改变现有已支持交互，则重评分类。易界 wire 由 `yijie-contracts` 先定义，覆盖单位、缺值、版本、幂等和回放。
2. **接通原生用量。** 优先复用已存在的原生请求标识、逐次完成/用量扩展点及工具回执。先用正常回环证明可通过稳定接口取得请求级身份、分类用量和归属。若固定协议确实少字段，只提出脱敏元数据的最小原生投影，按 Runtime 候选 → canonical schema → Contracts 兼容投影 → Host 顺序接入。业务费率和余额留在 API。实现不启用会保存完整请求/响应的跟踪来代替计量。
3. **接入账户与展示。** API 完成授予、价目、事务和读接口。Host/Connectors 完成事实补送。Native 沿已有权限校验关联本地轮次。`ChatTurnGroup` 已有最终回答判定，`ChatPage` 按 item 注入 `ChatAnswerActions`，仅在轮末位置加入积分。`YjSidebar` 的底部项当前是通往 `/settings` 的 `RouterLink`，本地 Demo 改用浮层按钮。保留其它使用设置路由的入口。旧生产端或能力未就绪时显示相应无数据状态，禁止从 Vue 写入余额。[轮次分组](../../../../yijie-desktop/src/components/chat/ChatTurnGroup.vue) · [回答元数据](../../../../yijie-desktop/src/components/chat/ChatAnswerActions.vue) · [导航定义](../../../../yijie-desktop/src/navigation/app-nav.ts) · [侧栏](../../../../yijie-desktop/src/components/yijie/YjSidebar.vue)
4. **正常入口验收。** 使用 Desktop 的 `pnpm client:dev` 或同源易界.app，按产品算例、全部启用路线和两处 UI 一并验收。[客户端启动器](../../../../yijie-desktop/scripts/development-client.py) · [验收方案](02-verification.md)

2026-11-28 只读核对的 Git 基线为元仓 `0a73bd0`、Contracts `89b5b07`、Codex `54bc9de`、Host `bdb142a`、API `3f9cba0`、Connectors `4f1a7e6`、Desktop `2bf3a5d`、Infra `73fa7ec`。Desktop 有四条与选品页面相关的既有工作区变动。固定候选锁记载 `codex-cli 0.144.6`、上游 `5d1fbf26` 及现行补丁链。此次核对使用源码、协议和价目文档。[仓库清单](../../../repos.yaml) · [Runtime 固定来源](../../../../yijie-contracts/compatibility/runtime-skill-marketplace/source.lock.json)

首次本地实测见[本地验证记录](04-local-validation.md)。迁移 00011 后的对账、连接器通用规则见[复审验收](06-enabled-billing-audit.md)。原生源码与固定 Runtime 制品沿用现有版本。
