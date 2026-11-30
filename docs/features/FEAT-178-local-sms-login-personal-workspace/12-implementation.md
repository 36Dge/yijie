# FEAT-178 实施记录

2026-11-30 恢复实施。15:31 的工作区与运行状态保留在[历史暂停记录](13-execution-paused.md)。

## 本机短信配置与独立验收

具体实现、测试覆盖和仍需实机验证的范围见[独立功能验证](14-independent-verification.md)。

短信工具采用与生图一致的 macOS 登录钥匙串机制，使用短信专属 service/account。首次原生弹窗录入，普通启动只允许静默读取。阿里云短信签名和匹配的验证码模板为供应商必填字段，方案名称留空时使用默认方案。[阿里云发码参数](https://help.aliyun.com/zh/pnvs/developer-reference/api-dypnsapi-2017-05-25-sendsmsverifycode)

本机专属工具的随机钥匙串条目写入、读取、清理探测成功。第一次配置窗已正常取消。需求方备好短信签名、模板后重新打开并保存。另一进程执行 `pnpm tauri:login-local --sms-status` 返回 0 与 `OK`，业务库的配置绑定数、短信发码使用数、真实个人空间数当时分别为 1、0、0。配置值只保存在本机。

独立账号客户端按需求方确认继续使用开发签名和 Data Protection Keychain。首次预检时有效签名身份为 0，`--vertical` 返回 3。11 月 30 日晚，用户在 Xcode 创建证书后已补齐 Apple G3 中间证书并完成配置。实际账号 App 的签名、内嵌描述文件和准确的钥匙串访问组通过校验。默认 Chrome 使用项目服务器证书完成 localhost HTTPS 请求。真实登录、开户及 A/B 产品验收仍待执行。[本机验证详情](14-independent-verification.md)

## 2026-11-30 开始实施

需求方确认按审计修订稿实施，保留原 Demo 免登录入口，使用阿里云短信认证，实施后以 A、B 两个受控账号验收登录、数据隔离和积分。G1 与 G2 的批准范围为已审设计、同源契约候选及后续最小本机验证。真实签名、供应商响应和 A/B 产品结果分别记证。

七仓起始 HEAD 与需求基线一致，元仓已有本需求草案，六个兄弟仓起始干净。选择增量公共身份/积分操作与独立的服务端执行协议，旧版 Demo 路径与数据库保持独立。Docker 和固定版本的 Keycloak、PostgreSQL、Caddy 镜像可用。签名身份预检返回 0 个有效代码签名身份。在真实受保护钥匙串联调前需配置开发签名。此阶段未发短信。

[技术设计](05-technical-design.md) · [验收与实际结果](08-verification-report.md)

## 契约固定

三份独立的 0.1.0 权威契约固定到 yijie-contracts 本地提交 `71beb21a50b850803e9f7bb72e18ec9a54bc1727`。2026-11-30 需求方明确允许仅本地提交并确认该实际候选进入最小真实联通。API、Desktop、Host、Infra 的 `contracts/personal-accounts.lock.json` 均来自该提交，用同一脚本可逐字节复核。

Redocly、新旧公共操作定向 8 项、Go 边界类型构建、完整契约 lint，以及候选前提交和已发布 v0.2.0 两组 breaking 检查通过。环境 Git 注入影响 buf 的本地只读克隆，使用干净的 Git 配置计数复测通过。发现并修正了兼容检查误用对象引用比较 JSON 默认值及严格校验器缺少既有产物说明注解的问题。已通过默认值定向回归。仅本族生成器 `--check` 证明新 SDK 字节一致。全仓生成另会刷新 context-window 与 runtime-chat-models 两份原基线已有的 Runtime 来源收据，本次未将它们混入提交。新生成器注册直接影响的 builtin-web 共享生成清单摘要已随契约提交。

未运行历史危险归档、攻击注入、权限或强杀型测试，遵循用户长期安全条款。本文件的契约结论不代表签名、短信或产品验收通过。
