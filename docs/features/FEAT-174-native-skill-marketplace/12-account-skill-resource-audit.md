# 个人账号技能资源读取修复与复审

2026-12-06，macOS Apple Silicon 日常账号客户端。

技能目录拒读缺陷已修复。个人账号命令沙箱可以从已启用技能的真实安装目录读取正文和随包资源。新版客户端、Host 和 Runtime 已通过日常入口正常重开。真实 MiniMax-M3 显式点选销售谈判技能和自然语言自动匹配 Etsy 技能均已完成，并从安装目录取得所需随包文件。

## 权限边界

每轮使用 Runtime 针对当前工作区生成的原生技能快照。技能市场内置包和导入包须属于本账号的本地市场、当前活动安装版本，且正文位于该版本的具体技能目录。系统技能按系统包目录核验，账号 Runtime 的用户技能按原生发现根核验。兼容安装另须匹配 Host 登记的具体目录，其安装回执与停用标记保留拒读规则。正文路径还须通过规范路径检查。[Runtime 补丁](../../../../yijie-codex/.yijie/patches/chat-models/0042-account-skill-resource-reads.patch)

本轮权限通过原生命名配置和文件系统沙箱生效。沙箱保留账号应用目录的拒绝规则，仅给符合条件的技能包增加只读例外。工作区写权限、网络策略、审批身份和原生配置约束继续生效。新一轮和会话恢复时重新计算技能目录，受限草案沿用独立的无工具配置。审计范围是新命令取得的权限，已启动的操作沿用原生执行生命周期。[账号策略](../../../../yijie-agent-host/internal/codex/personal_policy.go) · [生命周期回归](../../../../yijie-agent-host/internal/skillmarket/account_resource_policy_test.go)

## 安装路径和业务回归

本机验收使用隔离的测试账号目录，执行原生市场的安装、启用、导入、刷新与卸载流程。每个缓存路径由 `plugin/state/read` 返回。回环模型驱动可重复的工具决策，命令、安装器和 macOS 沙箱均为真实组件。显式点选走 Host 的技能 ID、版本和工作区解析。自动匹配输入只携带自然语言，回环模型根据本轮目录中的描述找到文件位置。[可重复回归](../../../../yijie-agent-host/internal/skillmarket/account_resource_reads_test.go)

| 检查 | 实测结果 |
| --- | --- |
| 修复前对照 | 原版本可以注入销售谈判技能正文，命令读取正文和成交规则均失败。 |
| 全部发行资源 | 正常安装 38 个内置技能，沙箱逐包列目录、读取 258 个清单文件并校验 SHA-256，全部一致。其中 15 个包带正文与版权告知以外的文件。 |
| 显式点选及自动匹配 | 销售谈判、商品描述、Etsy SEO、发票生成及一个正常导入的包装技能，各走两种入口，10 个组合通过。显式注入的正文另与发行摘要核对。 |
| 规则、脚本、模板 | 成交规则和 Etsy 上架清单模板均从安装目录读出。商品描述脚本从安装目录运行，将合成商品文案写入工作区。 |
| 只读权限及账号隔离 | 对合成导入包的资源申请只写打开，内核拒绝，全程没有写入或截断。逐轮核对账号私有目录下全部读写例外，只出现预期技能目录、当前工作区及既有 Runtime 辅助目录。 |
| 启停、版本及恢复 | 在已加载会话验证停用、重新启用和换版，随后正常退出、冷恢复、卸载。六个阶段的实际权限清单均与预期一致，覆盖询问、自动审批和完全访问。 |
| 系统及兼容技能 | 实际读取原生系统技能、账号本地技能和兼容安装包。兼容安装回执、停用标记保留独立拒读项。 |
| 桌面入口 | 18 项技能身份与选用测试、4 项聊天页定向用例通过，含选择器点选和自然语言提交。 |
| 相邻回归 | 当前候选下 6 项权限、恢复、替换及草案测试通过。另 3 项历史技能测试使用其原先固定的 Runtime 通过。 |

定向回归入口是在 Host 仓执行 `bash scripts/test-native-skill-marketplace.sh --account-resource-reads`。文件权限和包清单回归使用 Go race 检查。[发行清单回归](../../../../yijie-agent-host/internal/skillmarket/account_resource_inventory_test.go) · [本机回归记录](../../../../.local/diagnostics/account-skill-reads-20261206/installed-resource-regression.log) · [当前候选相邻回归](../../../../.local/diagnostics/account-skill-reads-20261206/candidate-related-regression.log) · [历史固定版本回归](../../../../.local/diagnostics/account-skill-reads-20261206/retained-related-regression.log)

## 真实模型验收

首轮使用 MiniMax-M3 和合成商品数据，显式点选销售谈判技能后，模型从安装目录读取成交规则，在最终回答中引用了原文小标题 `The Closing Mindset`。销售谈判和 Etsy 共用 8 次供应商请求。原台账显示 8 次已全部转发，各次 HTTP 均为 200，Etsy 线程以 `systemError` 结束。[原台账](../../../../.local/diagnostics/account-skill-reads-20261206/live-model-ledger.json) · [原终态](../../../../.local/diagnostics/account-skill-reads-20261206/live-skill-regression.log)

### 首轮 Etsy 错误归因

最符合记录的原因是共享额度已满，本地计数器拒绝了下一次模型续答。旧计数器只记已转发的请求，达到上限会直接回 HTTP 429。原测试读到线程级 `systemError` 就退出，隔离账号随后按正常流程清理。原记录没有那次拒绝、原生错误码或供应商 SSE 终态，因此无法仅凭原始记录确认历史最后一次请求的原因。[计数器](../../../../yijie-agent-host/scripts/permission-smoke-meter.py) · [原始证据核查](../../../../.local/diagnostics/account-skill-reads-20261206/etsy-followup/original-forensics.json)

用首轮已满台账的逐字节副本、同一 Runtime、正常安装并启用的 Etsy 技能和原提问做单独对照。本地计数器记录 1 次 HTTP 429，新增供应商请求为 0。原生通知给出 `responseTooManyFailedAttempts`、HTTP 429、`willRetry=false`，回合为 `failed`，线程为 `systemError`。这验证了额度耗尽如何投影成旧日志中的状态。[原轮与对照证据](evidence/2026-12-06-etsy-quota.json)

### Etsy 自动匹配复测

追加授权上限 12 次，仅复测 Etsy。使用原自然语言提问、新测试账号、同一 Runtime 和同版发行包。没有技能 ID 随提问提交，实际模型输入也没有显式正文注入。模型根据可见目录选中 `etsy-seo-optimizer`，先定位包内 `SKILL.md`，然后读取 `templates/listing_optimization_checklist.md`。两次工具调用分别按 call ID 关联各自的返回。模板实物与发行清单的 SHA-256 一致。[选包、读模板与完整回答](evidence/2026-12-06-etsy-automatic-match.json)

| Etsy 状态 | 市场记录 | 新会话的模型可见目录 |
| --- | --- | --- |
| 未安装 | `not_installed` | 不可见 |
| 已安装、已停用 | `installed`，有效启用为否 | 不可见 |
| 已安装、已启用 | `installed`，有效启用为是 | 可见 |

三种状态的目录展示另用正常安装器及本地回环供应商逐一核对真实模型请求。真实 MiniMax-M3 复测在最后一种状态下执行。实际转发 **4/12 次**，4 个 HTTP 响应均为 200，均观察到 `response.completed`，本地额度拒绝为 0。回合 `completed`，线程回到 `idle`。最终公开回答逐字给出 `# Etsy Listing Optimization Checklist` 和 `## 📋 Keyword Research`，随后说明先做关键词研究。模型还补充了一段超出“一句建议”的说明，完整原文保存在回执中。[可见性回归](../../../../yijie-agent-host/internal/skillmarket/account_resource_visibility_test.go) · [追加额度台账](../../../../.local/diagnostics/account-skill-reads-20261206/etsy-followup/etsy-additional-12-ledger.json)

## 版本、生效与审计边界

`contract-impact = semantic`。变化是个人账号聊天中已启用技能的只读可达性。固定上游、276 份 app-server schema 和配置 schema 的摘要与上一版一致。46 个构建输入已按不可变源码提交复核。Contracts、Host 和 Desktop 的来源锁一致。Runtime 只创建了本地提交 `e6abeb35e11291cefb018a272e54c892548787b7`。[来源核对](../../../../.local/diagnostics/account-skill-reads-20261206/provenance.json) · [契约来源锁](../../../../yijie-contracts/compatibility/runtime-skill-marketplace/source.lock.json)

旧账号客户端和 Runtime 经应用自身流程退出。通过日常启动器重开后，已核对运行进程、Desktop 与 Host 的严格签名、账号服务就绪响应，以及 Runtime 二进制 SHA-256 `e5380db14235765ed6d9c230baa15f2b3191993d25f5f05d1673d8391572da10`。旧版本制品按原摘要保留。[运行实例回执](../../../../.local/diagnostics/account-skill-reads-20261206/daily-runtime-verification.json)

## Runtime 仓库级检查

18 个受 Git 管理的脚本已补齐执行位，包含 6 个 Shell 入口和 12 个由 `python3` 调用的 Python 工具。逐文件对比确认只有模式从 `100644` 变为 `100755`，原有内容摘要和当前运行制品的来源核对均通过。[模式与内容摘要](../../../../.local/diagnostics/account-skill-reads-20261206/etsy-followup/script-modes.json) · [来源投影复核](../../../../.local/diagnostics/account-skill-reads-20261206/etsy-followup/runtime-source-projection.log)

修复执行位后的第一次 `make test` 完成 11 项契约测试、3 项正常退出安全测试、2 项清单测试、上游源码核对及四补丁重放，随后以退出码 2 停在 FEAT-137 历史静态检查。该检查要求 0004 包含 `app-server/src/lib.rs`，封存的补丁未修改这个文件。FEAT-137 的原裁决是永久终止、未完成验收。Host 拒绝旧激活请求、Desktop 验证退役权威的两项独立检查均通过。[本次完整输出](../../../../.local/diagnostics/account-skill-reads-20261206/etsy-followup/make-test.log) · [永久退役裁决](../../../../yijie-codex/docs/feat137-retirement.md)

按 Owner 本次确认，默认门禁改为验证退役裁决。CrossBSD 工作区的 **`make test` 已完整运行，退出码 0**。它验证封存的四个补丁与原检查器摘要、日常 Runtime 选择的补丁链、Contracts 不可变退役权威，以及 Host 对原激活开关的实际拒绝和 Desktop 入口的停用状态。单仓模式会报告消费者检查未执行，强制要求消费者时缺仓会报错。[最终测试输出](evidence/2026-12-06-fork-management.log) · [退役检查实现](../../../../yijie-codex/scripts/check-feat137-retirement.py)

原严格检查通过独立入口 `make test-feat137-historical-source` 重跑，仍以退出码 2 报告相同的缺失项。FEAT-137 历史功能验收继续保持未通过。执行位及门禁调整只涉及开发检查；本次 Etsy 模型调用在调整执行位之前就已完成，日常账号客户端继续使用同一份已核验的 Runtime。[历史严格检查输出](../../../../.local/diagnostics/account-skill-reads-20261206/etsy-followup/historical-strict.log) · [独立检出范围验证](../../../../.local/diagnostics/account-skill-reads-20261206/etsy-followup/standalone-retirement-check.json)

依照用户安全条款，未执行强杀、权限破坏、恶意归档或攻击注入测试，结论限于正常安装、运行、资源访问与生命周期。未向远端推送。
