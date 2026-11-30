# 契约变更与兼容

拟按 **additive** 交付。现有 Demo 入口、本地积分 v1、GET me 查询和安全任务 v2 继续按原约定服务旧客户端。新增的操作仅由选用手机号登录的客户端调用。下表均为候选，名称和响应尚未发布。

| 边界 | 提供方 → 消费方 | 拟定行为与失败语义 |
| --- | --- | --- |
| 认证回调 | 专属 Keycloak → Desktop Native / API | 固定 issuer、client 和 API audience。Native 核对 state、nonce、PKCE、本次登录代及 ID token 的认证时间和短信级别。API 只接受已验签的 API access token，额外校验约定的 `azp` 与 `acr`。令牌不带手机号、验证码或 AccessKey。 |
| 个人开户 | API → Desktop Native | 候选 `POST /v1/me/personal-workspace`。仅携带已验证的 bearer。owner、tenant、手机号、初始额度均不由调用方提交。新用户、个人账本与唯一的 +30.00 奖励流水同事务提交。首次 201、重试 200，返回同一 `user_id` 与 `tenant_id`，响应 no-store。401 表示无有效认证，403 表示主体或已有关系被停用，503 可重试。 |
| 权限、任务 | API → Native | 开户定位个人租户，`GET /v1/me/tenants` 和 `GET /v1/me/capabilities` 决定活动成员与权限。账号首发复用 v2 创建者私有的任务写入/审计语义，详情沿用 `GET /v2/tasks/{task_id}`。旧 `POST /v2/tasks` 的调用约定照常，单独取得任务元数据不能触发账号模式的执行。其他人的资源与缺失资源共用原 404 语义。 |
| 登录账号的对话发送受理 | API → Native / 受信 Host | 候选 `POST /v1/me/conversation-sends`。输入为 `Idempotency-Key`、经校验的租户选择、首发的不透明本地引用或续发的任务定位、意图版本。先验证成员、能力与目标归属，再按账号和发送键处理。新键、正余额才在同一事务内写入首发私有任务或续发的既有目标绑定，并登记受理结果。成功返回稳定的发送 ID、任务 ID 和受理状态。重试返回该操作最新已知状态，同键异意图返回 `idempotency_conflict`。余额等于或低于 0 返回业务错误 `insufficient_credits`（候选 HTTP 409）及本账号余额和版本。鉴权拒绝不带余额。503 表示暂不可核对。 |
| 余额和本轮扣分 | API → Native → 当前窗口 | 候选 `GET /v1/me/credits` 从已验证成员和选中个人租户确定账本。按轮可选无正文发送 ID，服务端再核验任务归属。他人或未知轮次统一返回不可用且不含余额。沿用积分契约中 JS 安全整数范围的百分位及 revision，`null` 是尚无确认扣分，0 是已确认的零。余额可为负。只用当前账号、当前代且版本未倒退的结果更新界面。 |
| 计费绑定和入账 | API ↔ 受信 Host | 新版本区分受理、领取、已尝试派发、原生确认与结果未知。用同一发送 ID 关联账号、任务、Host 和之后取得的原生轮次。受信服务只可提交已绑定操作的回执。相同事实幂等、新证据只记差额、冲突归属隔离。领取绑定限定账号、租户、实例、操作与有效期。补账只认既有绑定和受管服务身份。同一原始操作可在账号退出后对账。 |
| 原生登录及账号资源 | Native → Vue | 请求仅包含操作、非秘密的本次上下文标识和资源定位符。Native 从自己的已验证会话派生授权。过期代、退出后的旧引用与迟到事件均失效。 |
| 短信适配 | Keycloak 认证流程 / 专属服务端适配 → 阿里云 | 固定服务与方案，由服务器构造签名请求。发码需通过频控和预算，核验结果须为业务 PASS。OutId 用于关联，调用成功不能代替验证成功。 |

开户、余额、发送结果及错误均返回 `Cache-Control: no-store`。余额不足和同键冲突使用不同错误码。权限失败、账本不可用和待结算状态分别映射，503 不触发积分不足弹窗。Native 为上述操作分别增加固定 HTTPS 方法、路径、类型化输入与响应校验，WebView 只收到当前代的显示投影。服务端不接收正文、附件、草稿文本摘要或自由指定的 owner/scope。填写新契约时分别验证旧客户端只使用旧环境、新客户端连旧服务时关闭新功能、新服务可读取上一版本的受理/待结算记录。既有 v2 请求和错误模型保持原语义是 additive 分级的前提。[Native 现有传输操作](../../../../yijie-desktop/src-tauri/src/native_auth/transport.rs)

开放 API 以 [Public OpenAPI](../../../../yijie-contracts/openapi/public/public.yaml) 为源。现有积分以[积分契约](../../../../yijie-contracts/openapi/turn-credits/turn-credits.yaml)为基线。新增的账号积分协议独立版本化，API/Host/Desktop 按同一来源生成或对照验证。数据库约束由 API、Desktop 的私有 migration 管理。验证码使用[发码规范](https://help.aliyun.com/zh/pnvs/developer-reference/api-dypnsapi-2017-05-25-sendsmsverifycode)和[验码规范](https://help.aliyun.com/zh/pnvs/developer-reference/api-dypnsapi-2017-05-25-checksmsverifycode)。

先审权威源与兼容窗口，再接提供方、消费者和 opt-in 启动器。旧消费者使用原地址、原语义。新客户端遇到旧服务显示“登录服务待升级”，业务入口保持关闭。若实施需改变现有公共操作的权限、返回值或旧客户端解释，应先重新分级并完成相应版本迁移。基线提交见[影响评估](02-impact-assessment.md)，本轮未产生新契约提交、SDK 或发布标签。
