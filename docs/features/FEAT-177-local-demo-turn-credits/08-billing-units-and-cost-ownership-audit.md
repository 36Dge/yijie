# FEAT-177 计量单位与费用承担方审计

本页保留当时的审计结论和实测数据。当前待结算条件、积分金额及历史恢复方式见[五类结算规则](10-settlement-exceptions.md)。


2026-11-29，本地 Demo。现有方案和代码已按 Token、次、张分别计价，并对同轮同价项统一上浮 50%。连接器、技能和专家入口均无独立收费项。审计复现了一种会阻塞结算的纯本地命令，也核实了显式专家使用内置媒体的限制。

后续实现已修复本页复现的本地脚本用例，并结清历史未派发轮次。最新结果见[本地脚本与零费用回执验收](09-local-script-and-zero-settlement.md)。

## 本次确认的两条规则

1. 易界出资开通的服务才进入计费范围。用户自己登录、授权或充值的第三方账户，其服务费用计 0 易界积分。连接器、技能、专家本身免费。它们调用易界自付的模型或内置工具时，只对实际发生的底层服务计费。
2. 对纳入范围的服务，“成本价”取适用的**官方人民币单价 × 实际计费用量**。即使易界享有单独的合同折扣，用户计价仍使用官方价。官方价 0.30 元、合同价 0.24 元的小档图，实收一次时买单价为 0.450 元，对应 **4.50 积分**。

需求稿已经给出按报价单位换算的公式和混合算例，并明确连接器排除规则；它对技能和专家自身免收、底层易界服务照计的表述分散在产品稿和工程覆盖表。本次确认明确了这两层的关系。[需求稿](00-feature-brief.md#哪些消耗归这一轮) · [工程覆盖表](01-delivery-log.md#采集覆盖和现有缺口)

## 单位与计算

| 易界承担的服务 | 方案与实际代码 | 裁定 |
| --- | --- | --- |
| Kimi、MiniMax 文本模型 | 每次请求使用供应商回执中的实际输入、输出及适用缓存分类；按模型、计费项和档位取价。托管搜索有自己按次计算的收费项。 | 已实现。 |
| 内置 Kimi Basic、Pro、Fetch | 确认供应商满足计费条件后登记 1 次。搜索要有结果，抓取要有非空白正文；预检、读取已有结果不另收。此前真实 Fetch 的工具费是 0.15 积分。 | 已实现按次。 |
| 内置 Seedream 5.0 Pro | 当前单图入口按实际生成的一张及其像素档入账。小档官方价 0.30 元，大档 0.60 元，对应 4.50、9.00 积分。该入口最多一张参考图，落在官方首张输入免费的范围内。 | 已实现按张和像素档。 |
| 内置 Seedance 2.5 | 当前支持文字或图片输入，按成功任务返回的 `usage.completion_tokens` 和实际分辨率取价。方舟公布的“折合元/秒”用于估算。720p、4,000 Token 的本地回执按 70 元/百万 Token 得 **4.20 积分**。 | 计量与该服务匹配。本次仅验证本地回执。 |
| 后续按秒、按字符等收费的服务 | 账本接收计费项标识和整数数量，价格按每个最小计量单位折算。新服务要接入实际计费用量、官方价、计价档及供应商的时长进位等规则。小数时长可选适当的整数最小单位。当前没有启用按秒计费的服务或相应费率。 | 可以扩展，尚无按秒服务的端到端实现。 |

账本对同一轮、同一版本和同一计费项先汇总成本，乘 1.5 后四舍五入到人民币三位，再按每元 10 积分换算。整数纳元单价配合 PostgreSQL 的精确数值运算，等价于逐项得出百分之一积分再相加。以 Pro 为例，0.015 元 × 1.5 = 0.0225 元，舍入后为 0.023 元，即 0.23 积分。费率表按派发时的版本取价，新增单价需要登记。[计费契约](../../../../yijie-contracts/openapi/turn-credits/turn-credits.yaml#L87) · [费率表](../../../../yijie-api/internal/modules/turncredits/tariff.go#L13) · [结算 SQL](../../../../yijie-api/internal/modules/turncredits/ledger.go#L203)

单价和计费条件分别与供应商文档核对过。MiniMax 的其他视频产品提供按秒报价，易界当前启用的视频服务为方舟 Seedance 2.5。已有的 MiniMax M3 长输入精确分档疑点仍按前次审计保留。[Kimi 网页计费](https://platform.kimi.com/docs/pricing/websearch) · [方舟模型价格](https://console.volcengine.com/ark/region%3Acn-beijing/docs/model-pricing) · [MiniMax 定价](https://platform.minimax.cn/docs/pricing/overview) · [前次启用清单](06-enabled-billing-audit.md#当前模型和工具)

## 谁承担费用

| 入口 | 经核对的实际行为 |
| --- | --- |
| 所有连接器 | 市场审批、派发和原生 MCP 包装都没有连接器计费项。此前对注册表 61 个 ID 加一个目录外名称回放，连接器明细为 0。用户用自己的 LinkFox 账号生图，易界生图费为 0；同轮易界模型的实际用量仍独立计费。[原生工具分类](../../../../yijie-agent-host/internal/turncredits/native.go#L127) · [目录回放记录](evidence/resumed-reconciliation.json) |
| 技能 | 选择技能会将已安装版本解析成原生输入。选择、加载及重放均没有独立积分单价。若同轮另有易界模型或内置收费服务，由相应适配器记账。[技能解析](../../../../yijie-agent-host/internal/session/selected_skills.go#L39) · [技能进入原生请求](../../../../yijie-agent-host/internal/session/multimodal.go#L208) |
| 专家 | 选择专家会绑定角色、资源和工具策略，入口没有独立收费项。实际模型请求仍走受管模型计量；专家策略允许的内置检索仍从内置网页入口记账。当前显式选择专家后，图像和视频入口在供应商派发前拒绝内置方舟调用。已配置的 LinkFox 生图走用户授权连接器。因此“专家里实际调用易界小档图扣 4.50”是计费口径，当前显式专家的内置方舟生图路径尚不可达。[专家绑定](../../../../yijie-agent-host/internal/session/experts.go#L65) · [网页准入](../../../../yijie-agent-host/internal/session/builtin_web.go#L121) · [图片准入](../../../../yijie-agent-host/internal/session/media_generation.go#L46) · [视频准入](../../../../yijie-agent-host/internal/session/video_generation.go#L65) |

**已复现的结算缺口。** 隔离 PostgreSQL 账本中，一张已确认的小档图片结算 **4.50**。另一轮使用相同的图片回执数量、独立的操作标识，再回放一条只打印 `hello` 的 Python 命令的开始和完成事件。原生分类为 `unknown`，Host 为命令留下未确认操作，整轮变为 **待结算**。命令没有产生收费明细，但已确认的图片费用也等不到入账。技能或专家用本地脚本处理数据时可能遇到相同情况。这是原生命令分类和积分归属之间的缺口。[Runtime 的同类正常样例](../../../../yijie-codex/codex-rs/shell-command/src/parse_command.rs#L730) · [Host 对命令的处理](../../../../yijie-agent-host/internal/turncredits/native.go#L136) · [本地数据分析技能](../../../../yijie-skills/plugins/yijie-desktop-skills/experts/data-analyst-pro/versions/0.1.2/data-workbench/SKILL.md)

**扩展边界。** 现有工程通过实际调用入口和受管凭据区分资金来源，账本没有独立的付款方字段。未来新工具如只接入 MCP 而没有易界付费适配器，包装本身不会产生费用记录；若适配器已经登记操作，但上报的计费项未登记价格，该轮会待结算。在隔离账本回放一个没有费率的五秒服务，结果即为待结算。若同一接口以后同时支持易界凭据与用户凭据，需在实际派发处区分二者。[模型与媒体凭据接入](../../../../yijie-agent-host/cmd/desktop-host/main.go#L83) · [网页供应商凭据](../../../../yijie-connectors/internal/webexecutor/worker.go#L46) · [价格查找](../../../../yijie-api/internal/modules/turncredits/tariff.go#L40)

本次重跑了现有的账本混合单位、按次搜索、媒体回执、连接器免计、技能重放和显式专家媒体准入测试，均通过。上述 Python 命令与未登记秒数采用隔离账本回执回放。本次无真实供应商调用。日常 Demo 在审计前后均为 **9,999,993.09** 积分、版本 **5**、一轮待结算。此前暂停的零费用补账仍保留在[原交接记录](07-zero-receipt-handoff.md)。
