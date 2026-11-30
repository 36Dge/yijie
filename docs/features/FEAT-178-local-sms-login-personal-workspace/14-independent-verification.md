# FEAT-178 独立验证记录

需求方于 2026-11-30 恢复实施，确认短信工具沿用生图的登录钥匙串方式、账号客户端沿用开发签名，并要求先执行可独立验证的功能点。真实手机号 A/B 的产品验收待执行。

## 本机配置

首次原生配置窗口正常取消。需求方备好阿里云短信签名和模板后，再次打开并保存。新进程执行 `pnpm tauri:login-local --sms-status` 返回 `OK`、退出码 0。API 仓本地提交号变化后，静默复读仍通过。本机专属数据库已保存 1 条配置指纹绑定，已使用发码配额、真实手机号身份、个人工作空间均为 0。记录只保留计数与状态。[本机启动与钥匙串说明](../../../../yijie-desktop/docs/personal-login-local.md)

## 已验证范围

| 功能 | 暂无真实手机号时取得的证据 |
| --- | --- |
| 开户与奖励 | 两个由临时测试发行方签发的身份通过实际 HTTP 路由开户，各得不同的个人租户及一笔 +30.00 积分。并发开户、重登和重复受理复用原空间及账本。API 的真实 PostgreSQL 测试使用独立 schema。 |
| 账号隔离 | 保留私有任务读取接口。B 读取 A 的任务、发送或积分详情得到 404。桌面 SQLCipher 测试执行 A→B→A，验证 A 的会话、消息可恢复，B 的数据库独立。退出后旧浏览器存储句柄失效，每个账号的展示偏好独立。 |
| 余额与迟到结算 | 通过要求双方证书的 HTTPS 接口领取、确认和提交用量。重复领取不能再次派发。A 余额先到 0.10，在读取 B 后，迟到的用量使 A 降至 −0.25。重复回执没有二次扣费，B 仍有 30.00。另一个用例覆盖余额恰为零时拒绝新任务。 |
| 积分不足弹窗 | 普通首发和续发均接入账号服务端受理。真实 Vue 对话页的组件测试覆盖零余额首发、负余额续发、草稿保留和关闭后输入框恢复焦点。 |
| Host 与 Runtime | 真实 Host 和固定版本 Codex Runtime 分别在两个组件账号的私有目录启动、创建原生 thread、正常退出，再开 A 能读回原会话与 thread 映射。原生权限组返回 `yijie-personal`、只读、禁止提权和禁止网络。持久化的费用队列按原发送归属补送。 |
| 计划与 Demo | 个人计划管理使用本人数据库和当前授权。账号后台自动派发、专家及多模型发送待接通。两条原 Demo 启动命令保留，启动与登录壳三组回归共 22 项通过。此次未重开日常 Demo 窗口。 |

元仓命令 `python3 -B scripts/qualify-feat178.py --component --case <编号>` 可重放 TCONF-01 至 TCONF-06 的组件用例。真实客户端采用独立的验收入口。一步通过只记录该步骤的结果。[验证协调器](../../../scripts/qualify-feat178.py) · [产品验收步骤](06-test-plan.md)

## 本地版本

契约和四个消费仓均已在本地固定。组件用例 TCONF-01 至 TCONF-06 全部通过。验证结束后已通过正常停止命令收起专属容器，保留钥匙串配置与两个命名数据卷。

| 仓库 | 本地候选提交 |
| --- | --- |
| yijie-contracts | `71beb21a50b850803e9f7bb72e18ec9a54bc1727` |
| yijie-api | `8077956409482c5542a88bb337e73c4000888951` |
| yijie-infra | `f07ae0e04d57014e91cedd853e33c648003f50c6` |
| yijie-agent-host | `88499648c1190222bb8dc6a3a41d18abdae317cc` |
| yijie-desktop | `745c6d508bc45f5f33e11c955c2374affc5d1dbe` |

## 客户端验收条件

账号客户端需要本机具有私钥的 Apple Development 身份，以及覆盖 `ai.yijie.feat178.desktop` 和钥匙串访问组的 Mac App Development 描述文件。预检当时有效身份为 0，`--vertical` 返回 3。系统浏览器对专属 localhost TLS 根的信任也待本机确认。满足后，从真实短信登录、开户及 Host 绑定继续正式 A/B 验收。[本机启动说明](../../../../yijie-desktop/docs/personal-login-local.md) · [Apple 开发描述文件](https://developer.apple.com/help/account/provisioning-profiles/create-a-development-provisioning-profile/)

本轮模型付费请求为 0。空原生 thread 在没有消息记录时正常重启，Runtime 报告没有可恢复的 rollout。已确认账号的 Host 映射和本地历史恢复，真实模型对话续接、有费账务、实机切换及后台计划运行仍待分别取证。用户禁止的强杀、权限破坏、运行时替换或攻击注入均未用于验收。
