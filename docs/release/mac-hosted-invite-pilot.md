# 易界自有 Mac 托管邀请测试版实施步骤

**目标**是让受邀用户从 `foryj.com` 下载已签名、公证的易界 AI DMG，只装易界 AI 就能用自己的手机号登录、使用自己的工作空间和调用模型。运营方的 Mac 是唯一业务服务器，日常易界 AI 窗口退出后仍可服务。复用已有网站、域名、Apple 开发者账号、短信服务，以及已开通的 Kimi、MiniMax、生图和生视频。新增云计算、云数据库、云存储的采购预算为零。短信、模型、现有宽带与网站仍按原有方式计费。

首轮建议选两位受邀者，以便验证两人之间的数据隔离。先打通一次文本任务，再逐项验收当前版本其余承诺开放的能力。以下是实施计划，业务代码、安装包和线上入口的实际状态要用对应验收结果记录。

| 所在位置 | 运行或保存什么 |
| --- | --- |
| 运营方的 Mac | Docker 中的账号/身份 PostgreSQL、Keycloak，已有 Caddy，独立常驻的账号 API、短信适配及模型接入。保管邀请、设备登记、积分账本与供应商凭据。工作流与网页检索按开放范围启动。 |
| 用户的 Mac | 正式构建的 Tauri 客户端、易界 Agent Host、匹配的 Codex Runtime 和交付所需资源。使用该设备的钥匙串、账号范围内的 SQLCipher、用户授权的文件和本机审批。 |
| 现有网站和外网入口 | 官网提供版本、下载与支持。两个建议的测试子域 `auth-test.foryj.com` 和 `api-test.foryj.com` 分别用于认证和业务，可共用一个命名 Tunnel。试用者只需能访问普通 HTTPS。 |

**当前工作区基线（2026 年 12 月 2 日）。** 已安装的“易界.app”标识为 `ai.yijie.development-entry`，负责启动本机开发环境。目前的 `services-start` 分支只准备账号工作流，账号 API 和短信进程仍在 `login-local.py` 的客户端运行上下文内。个人登录固定使用 `localhost`，新设备打开空间还依赖启动器继承的 `YIJIE_PERSONAL_OPERATOR_FD`。因此要分别交付运营端常驻服务和可独立安装的客户端。[启动器](../../../yijie-desktop/scripts/development-entry.swift) · [服务入口](../../../yijie-desktop/scripts/development-client.py) · [账号运行流程](../../../yijie-desktop/scripts/login-local.py) · [原生开户与绑定](../../../yijie-desktop/src-tauri/src/personal_account.rs)

## 1　先确定服务地址、下载条件和试用范围

- [ ] **确认 Mac 的位置和外网接入条件。** 查实际所在地、宽带服务条款、自有域名接入条件及现有 Cloudflare 账号可用功能。若源站在中国内地，小范围邀请或境外域名代理并不自动解决备案问题。公网业务入口启用前按实际服务向接入商、属地确认。局域网开发可以先行。[互联网信息服务管理办法](https://www.miit.gov.cn/datainfo/fgk/gytxyxxhfg/xzfg/art/2020/art_44595811ff9a42b9b073386046905103.html) · [第三方代理与源站接入说明](https://help.aliyun.com/zh/icp-filing/basic-icp-service/support/faq-about-icp-filing-preparations)
- [ ] **固定同一对测试域名。** 登记完整 OIDC issuer、桌面 client ID、API 域、Keycloak realm、Bundle ID、钥匙串访问组。局域网和异地使用相同 issuer，防止切网后同一个人被认作新账号。现有 API 令牌受众 `https://api.yijie.ai` 是身份协议标识，可以与实际 API 域分开。变更受众时一并升级契约和验证器。[身份边界](../adr/ADR-0012-authoritative-identity-tenant-and-permission-boundary.md) · [验证器](../../../yijie-api/internal/platform/authn/verifier.go)
- [ ] **提前核实网站能交付安装包。** 核对现有托管对 DMG 类型、单文件大小、外部下载、流量和费用的限制。先用内部验收路径，最终以实际 DMG 下载测试为准。若以后改用 Cloudflare Pages，单个静态文件上限为 25 MiB。普通 Cloudflare CDN 对视频和大文件另有服务条款，下载源要适合实际制品。[Pages 文件限制](https://developers.cloudflare.com/pages/platform/limits/) · [Cloudflare 服务条款](https://www.cloudflare.com/service-specific-terms-application-services/)
- [ ] **固定试用基线。** 采用预登记手机号并通过短信验证的邀请方式，准备两台设备，先验文本再验媒体。记录各仓可复现提交、支持的 Apple Silicon/macOS 版本、试用者能使用的功能和运营方同意的实际测试用量。独立客户端和远端设备属于公开信任边界，按项目的公开交付流程评审新契约。[契约治理](../dev/contract-first.md)

**完成标志**是开工前已经知道同一安装包连哪两个域、谁能试用、DMG 准备放哪里，以及哪一步才能开放异地访问。

## 2　把后台从运营者桌面 App 中拆出来

**主要改动在 `yijie-infra`、`yijie-api` 和 `yijie-desktop/scripts`。**

- [ ] **隔离邀请环境。** 复用现有 Mac、Docker 和 PostgreSQL 组件，为试用环境建独立数据目录、账号库、身份库/realm、命名卷、端口和钥匙串条目。保留已开通的供应商授权，独立绑定试用号码索引和账号数据。现有 Compose 明确写了外部卷名称，仅换 Compose 项目名仍会指向原卷。首批试用者从空空间开户，运营者的聊天、商户授权和既有积分均留在原作用域。[本地 Compose](../../../yijie-infra/compose/personal-local.yml) · [号码索引绑定](../../../yijie-api/internal/modules/personalsms/binding.go)
- [ ] **交付后台管理入口。** 为运营者实现“准备、启动、状态、维护、正常停止”。准备阶段生成配置、构建并校验固定版本的服务制品，在指定试用库执行公共和个人两组迁移。启动阶段只运行这些制品，按依赖等待数据库、私网短信接口、Keycloak 和账号 API 就绪。先让服务器本机能用约定的 issuer 通过 Caddy 读取身份服务，第 3 步再接入局域网客户端。检查 OIDC discovery/JWKS 和账号 `GET /ready` 的 204 响应。健康探针仅读取服务状态。[个人库迁移](../../../yijie-api/internal/modules/personal/database.go) · [账号服务](../../../yijie-api/cmd/personal-local/main.go)
- [ ] **明确进程归属。** 后台管理器独占服务生命周期和实例锁，重复启动返回已有状态。运营者打开或退出日常 App 不得启动第二份试用后台，也不得停止现有试用后台。维护时先暂停新的收费派发，等在途工作到达可记录状态，再用服务自身退出流程停止。无法安全退出则保留现场并报告。
- [ ] **实现登录后常驻。** 使用 macOS 用户级 `launchd` 管理后台，等待 Docker 与所需钥匙串凭据可用，短暂不可用时有界重试、可查原因。运营者接电，让 Mac 在试用时段保持唤醒和联网。这个方案的恢复条件是系统用户已登录且凭据可读。停电或重启后若 FileVault 要求解锁，应把这一步写进运营说明。[Apple 用户级后台服务](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/Chapters/CreatingLaunchdJobs.html)

**本步骤通过的条件**是退出运营者的易界 AI 窗口后，试用账号服务仍正常。后台连续点两次启动只存在一份，正常停止再启动后能读回原试用账户。数据库仅接受本机或专用 Docker 网络连接。

## 3　接通邀请登录和新设备登记

**先固定 `yijie-contracts`，再改 `yijie-api`、身份插件、Desktop 和 Host。**

- [ ] **接入局域网 HTTPS。** 由 Caddy 只转发试用登录所需的 OIDC/登录页面、主题资源及明确列出的业务 API。局域网 DNS 可将两个测试域指向运营 Mac 的局域网地址，使用系统信任、域名相符的证书。可通过 DNS-01 取得证书，用户无需安装开发 CA。更新 Keycloak hostname、可信代理头、API 的 issuer/JWKS 和客户端允许的来源。系统浏览器登录后仍回到**试用者自己电脑**上的 `127.0.0.1` 临时回调。[现有 Caddy 配置](../../../yijie-infra/config/feat-178/Caddyfile) · [DNS-01](https://letsencrypt.org/docs/challenge-types/) · [原生 App 回调规范](https://www.rfc-editor.org/rfc/rfc8252)
- [ ] **邀请先于发码。** 首版由运营者通过本机管理入口登记受邀的 +86 号码即可。邀请版在服务端使用规范化号码的受保护索引核验资格，发码、验码成功、开户及后续使用都对应同一人。未受邀号码不会触发供应商发送。保留发送意图去重、PNVS 频控和正常账号版的开放注册规则。试用名单仅作用于邀请环境。[短信准入实现](../../../yijie-api/internal/modules/personalsms/service.go) · [本机账号规则](../features/FEAT-179-account-first-daily-demo-migration/01-requirements.md)
- [ ] **独立账号与撤销。** 复用服务端用户、租户、权限和账本。重复登录回到原空间，按当前政策开户奖励只发生一次。运营者能分别停用邀请或撤销某一台设备，服务端对存量会话的后续业务请求和新收费操作重新核权。已发生的调用仍可按原操作归属结算。
- [ ] **解除本机操作员通道依赖。** 新设备在本机钥匙串生成并保存设备私钥。邀请用户完成短信验证后，服务端校验公钥持有证明，将用户、租户、安装设备与 Host 实例绑定，签发有期限的设备授权。Native 仅向本机 Host 委派特定任务权限。重开复用绑定，换机独立登记。远端设备经过受控公共操作访问后台，内部领取、结算和签发接口继续走运营 Mac 内部认证。业务服务独立校验设备证明。[当前原生绑定](../../../yijie-desktop/src-tauri/src/native_auth/personal.rs) · [Host 本机绑定](../../../yijie-agent-host/internal/personalaccount/binding.go) · [内部执行契约](../../../yijie-contracts/openapi/internal/personal-execution.yaml)

**服务端验收**覆盖受邀与未受邀号码的正常流程、同一身份重复开户、设备登记和撤销后重新核权。第 4 步再用独立安装的客户端完成真实短信登录、读取余额和设备绑定，登录验收可以做到零模型调用。

## 4　制作可独立安装的 Mac 客户端

**主要改动在 `yijie-desktop`、`yijie-agent-host`，复用固定的 `yijie-codex`。本阶段的资源装配可与第 2、3 步并行。**

- [ ] **构建正式的邀请版入口。** 给试用版独立、稳定的 Bundle ID 和钥匙串授权组，将测试域、issuer、公开客户端 ID 放入发行配置。保留原生 OIDC、PKCE、nonce/state、系统 TLS 和本机回调。替换仅接受开发标识、`local`、`localhost` 和继承操作员 FD 的启动条件。邀请版不启用 Demo 自动身份。[当前启动检查](../../../yijie-desktop/src-tauri/src/lib.rs) · [认证配置](../../../yijie-desktop/src-tauri/src/native_auth/config.rs)
- [ ] **装入真实发行资源。** 从项目可复现构建生成 App、Host、Runtime、manifest 以及本批需要的技能、专家、文档工具和 worker。路径相对已安装的 App 解析，校验目标架构与签名后摘要。客户端不需要 Docker、Python、源码目录、供应商 Key 或运营者的数据库。
- [ ] **贯通用户工作空间。** 在开户、权限与设备绑定完成后再打开对应的本机加密库与 Host。账号切换、取消登录、退出和重开走真实生命周期。运营 Mac 睡眠、关机或断网时，客户端显示服务暂不可用。恢复连接后按原操作号查询结果，避免重复提交付费任务。
- [ ] **产出受控候选 DMG。** 使用现有 Apple 团队的 Developer ID Application 与匹配的 entitlements，启用 Hardened Runtime、可信时间戳。新构建的嵌套程序从内到外签名，生成与最终嵌套制品一致的 manifest，签外层 App，制作 DMG、公证并装订票据。保存版本、SHA-256 和公证结果。后端配置和私钥均不入包。[Apple 官网分发](https://developer.apple.com/macos/distribution/) · [Apple 公证流程](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

**本步骤通过的条件**是在另一台无开发环境的 Apple Silicon Mac 上，以普通用户通过默认 Gatekeeper 打开候选包，能完成短信登录、读到自己的余额、正常退出并重新登录。保留该发行版本，用于后续网站下载复验。

## 5　通过运营 Mac 接入模型，先闭环一条任务

- [ ] **在运营 Mac 提供受控模型接口。** 它可以是账号服务的独立模块，从运营 Mac 上的钥匙串或已有受保护凭据文件取密钥，复用现有供应商适配。每次先校验账号、设备、任务和余额，再根据选定模型派发。客户端使用短期任务授权。项目文件访问、执行和审批继续在试用者的 Host/Runtime 中进行，运营 Mac 不充当所有用户共用的远程桌面。
- [ ] **先验一条文本任务。** 推荐 MiniMax 先行，因为已有本机真实任务与扣费记录。检查首段、持续增量、正常取消、终态与供应商真实用量，重查只返回原任务。现有个人服务监听器设置了 20 秒写超时，模型流需单独配置合适的流式传输和超时，并实测超过该时间的正常对话。账本由服务端根据可信调用记录结算。[当前 HTTP 服务](../../../yijie-api/internal/platform/personallocal/runtime.go) · [本机交付记录](../features/FEAT-179-account-first-daily-demo-migration/10-delivery-summary.md)
- [ ] **逐项验收其余能力。** Kimi 做一次独立文本任务。生图核对预览、保存和一次结算。视频核对创建任务号、关闭等待后查原任务、播放、保存和一次结算。供应商支持且允许时，用户设备可直接领取短时授权结果地址，不携带供应商长效 Key。限制结果归属与有效期，明确数据流向。若免费入口不能承载实际媒体大小或不允许该分发方式，应先落实已有合适交付路径再对外开启。[生图适配](../../../yijie-agent-host/internal/imagegen/seedream.go) · [视频适配](../../../yijie-agent-host/internal/videogen/seedance.go)
- [ ] **核对承诺开放的日常功能。** 工作流复用运营 Mac 上的账号工作流接口、Coze、MySQL、Redis 和 MinIO，逐账号验证创建与运行。联网检索复用私有执行器。技能、专家、文档、店铺与连接器在用户各自的工作空间中运行并按本人授权。定时任务遵循用户自己的 App 生命周期。把每项结果登记为已验收、待修复或暂缓开放。[工作流依赖](../../../yijie-infra/compose/workflow-account.yml) · [本机定时策略](../adr/ADR-0020-local-scheduled-task-authority.md)

**同一 Wi-Fi 的完整验收**从运营 Mac 的易界桌面已退出、后台仍在线的状态开始。另一台 Mac 上的受邀用户独立安装、短信登录、看到自己的余额、完成一个真实文本任务并只产生对应的一次费用。另一个账号看不到其余额流水、聊天和商户授权。

## 6　接入异地网络

- [ ] **建立一个固定域名的 Cloudflare Tunnel。** 在实际接入条件满足后，在运营 Mac 运行 `cloudflared`，通过现有 Cloudflare 账号把两个测试子域路由到试用 Caddy。隧道由服务器主动连接，用户只访问 HTTPS，不需要安装网络客户端，通常也不需要公网 IP 或路由器入站映射。公开应用路由本身不要求购买付费 Access 套餐。临时 Quick Tunnel 不支持 SSE，不能用来签收模型流。[公开应用路由](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/) · [Quick Tunnel 限制](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)
- [ ] **限制对外路由。** 对外只接受已列明的域、登录所需路径以及受邀业务 API。数据库、Docker、Keycloak 管理面、私网短信/账务、模型供应商密钥和运营者本机 Host 均留在主机边界内。回源地址指向 Caddy 的本地监听器，验证其证书与服务名。登录、余额、用户结果和事件流禁共享缓存，流式接口检查中间层缓冲。[Tunnel 回源证书](https://developers.cloudflare.com/tunnel/troubleshooting/https-origins/)
- [ ] **换一条真正的外网复跑。** 使用手机热点或另一处宽带，退出局域网环境，重复登录、长文本流式响应、正常取消、余额核对和承诺提供的媒体下载。记录网络、时间、安装包版本、请求号和用户实际结果。Tunnel 在线与 `/ready` 正常只算基础连通。

**本步骤通过的条件**是用户改走外网后能正常访问、切网重连后可按原编号核对已经受理的任务。在目标网络完成真实操作后才进入网站发行。

## 7　上传网站并放出首批邀请

- [ ] **上传已验收的同一个 DMG。** 放到现有网站允许的发行文件位置，使用版本化 HTTPS 地址。将官网下载按钮从占位提示改为实际文件链接，同时提供系统要求、版本、包大小、校验值、试用时段、隐私说明及支持入口。以未登录网站托管方的浏览器，从外网完整下载并核对 SHA-256。[现有下载按钮](../../../yijie-site/dist/site.js)
- [ ] **处理文件托管的实际限制。** 首选满足“文件就在我的网站上”的既有下载源。如果现有站点不允许存放实际大小的 DMG，自有 Mac 只有在具备允许传输该大小文件的公网 HTTPS 下载线路时，才适合作为自有下载域的文件源。若运营者接受“网站提供按钮、文件由第三方托管”，可另选专门的公开 GitHub Release 分发签名制品，单文件须小于 2 GiB。该选项的文件实际存于 GitHub。最终按选定路径重新做真实线路下载验收。[GitHub Release 限制](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases/)
- [ ] **先发给第一位受邀者，再开第二位。** 第一个人完全按实际用户路径从官网安装，不经源码、开发工具或人工发证。确认真实结果和费用后再邀请第二人。分发人数由服务端邀请控制，安装包链接转发出去也不能授予使用资格。

**网站交付的凭证**是从官网取回的文件与候选 DMG 摘要一致，两位试用者都能登录并取得自己的结果。停用 A 的邀请后，A 不能新增付费任务，B 继续正常使用。

## 8　交给运营者持续使用

- [ ] **交付本机操作卡。** 列出已实现并验证的启动、查看状态、增加/撤销邀请、查看费用、暂停新接单、正常停止和恢复步骤。状态页或命令仅供本机管理员使用，能区分主机服务、隧道、短信和模型各自的异常。
- [ ] **演练一次可恢复维护。** 先关闭新的邀请和派发，保存未结束的任务及账本状态，等待或正常取消，再更新。数据与签名前的恢复点要能在隔离位置读取。备份覆盖两套数据库、试用配置和身份所需密钥，使用已有加密备份介质。用户设备上的聊天正文继续按本机保护与删除规则处理。[会话保护规则](../adr/ADR-0014-desktop-conversation-protection-and-deletion-boundary.md)
- [ ] **演练一次回退。** 异常时先关闭对外入口或暂停受影响能力，保留单独的停止派发开关，核对已发生的供应商费用。网站可暂停下载或恢复已签收的兼容版本，已升级用户用可读取当前数据的修复包恢复。若流程无法安全停止，保留现状并报告。历史用例若依赖强杀、权限破坏、篡改程序或攻击注入，登记“未执行的项目、原因及影响”，以正常退出、重开、重试和隔离恢复的结果为准。

**第一项工程交付是独立常驻后台。** 第 1 步确定地址与接入条件时，就可以用独立试用数据开始第 2 步。先演示退出运营者桌面后身份服务和账号 API 仍就绪，再依次签收第二台 Mac 的真实登录、真实任务、异地使用与网站发行。
