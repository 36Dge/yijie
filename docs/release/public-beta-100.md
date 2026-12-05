# 易界 macOS 百人公测部署手册

**审计日期为 2026 年 12 月 4 日。** 目标是让首批约 100 位公测用户从 `foryj.com` 下载易界 AI，用自己的手机号登录，在自己的 Mac 上得到与约定日常版本一致的结果。完成标准是在开发者 Mac 离线时，一台从未配置易界的 Mac 能独立走通下载、登录、真实生成、本地保存、正常重开和积分对账。

**建议先打通第二台 Mac 的登录，再接通两种主聊、图片、视频和现有工具，最后开放官网下载。** 公网后台常驻，用户只安装一个 App。公测开放普通 +86 手机号注册，沿用现有短信签名和模板。约 100 人用于招募、容量和费用规划，用户无需预先登记号码。官网可以沿用现有托管。下文以仓库已有的阿里云中国香港方案作为部署示例，地域和资源规格仍需运营方按目标用户、供应商条件和预算确定。[已有云资源方案](public-cloud-launch.md) · [分仓实施参考](mac-cloud-implementation-checklist.md)

## 1. 截至审计日，哪些环节已可用

检查了项目清单中的元仓与 11 个子仓，以及独立官网仓。主要工作树短提交为 Desktop `fdf435f3d27e`、Host `74208736a3f8`、API `6ef812575087`、Infra `9461e4f6c124`、Contracts `b650b4db8f48`、官网 `59090f1f3595`。这些提交标识本次观察的源码。公网制品另行固定完整提交和摘要。[仓库清单](../../repos.yaml)

| 环节 | 这次查到的事实 | 公测所缺 |
| --- | --- | --- |
| 官网与下载 | 直接读取线上首页和首页实际引用的脚本，均返回 HTTP 200。页面已有下载按钮，脚本给出的结果仍是“安装包暂未开放下载”，与官网仓一致。 | 给全部下载入口接同一份已公证、已验收的版本化 DMG，补系统要求、隐私及支持入口。[官网](https://foryj.com/) · [下载处理](../../../yijie-site/dist/site.js) |
| 已安装 App 与发行身份 | 当前“应用程序”中的易界入口是 arm64 临时签名的开发启动器。抽查最近的账号候选是 `Apple Development` 签名。检出的 `target/debug` 目录里的 DMG 文件本身未签名。当前钥匙串可发现的有效代码签名身份中，Apple Development 1 个、Developer ID Application 0 个。 | 已获批的个人开发者会员可继续用于官网直装流程。若发布身份已在其他签名机配置，可复用该机。为新构建制作 Developer ID Application 签名和公证 DMG。这里的检查范围限于当前机器及工作区。[签名实现](../../../yijie-desktop/scripts/personal_signing.py) · [Apple Developer ID](https://developer.apple.com/developer-id/) |
| 桌面启动 | 日常图标会等 Docker，启动器调用 Go、Tauri、Vite 和相邻仓库，启动账号 API、短信及相关服务，另找 Host、固定 Runtime 和资源。账号包当前经 debug 构建再开发签名。此次抽查的账号包有桌面程序、文档渲染入口及技能资源，Host 和 Runtime 由包外启动器提供。 | 制作能从 Finder 独立运行的 release 版。当前开发入口仍供本机开发使用。[日常入口](../../../yijie-desktop/docs/development-client.md) · [启动及打包代码](../../../yijie-desktop/scripts/login-local.py) |
| 账号与数据库 | 个人账号由 `cmd/personal-local` 装配。前端的手机号分支要求 `VITE_YIJIE_ENV=local`，Native 限定本机 issuer 和 API。服务只监听回环，账号连接池锁定特定库、用户和 `127.0.0.1:19432`。Compose 中账号库与身份库分别使用 PostgreSQL 16。 | 增加可独立部署的账号入口、正式配置和迁移作业。复用个人空间、权限、受理及账本。通用 API 进程不能单独组成现有个人产品。[前端入口条件](../../../yijie-desktop/src/authorization/personal-profile.ts) · [Native 校验](../../../yijie-desktop/src-tauri/src/native_auth/personal.rs) · [账号路由](../../../yijie-api/cmd/personal-local/main.go) · [连接池](../../../yijie-api/internal/platform/personallocal/database.go) · [两库装配](../../../yijie-infra/compose/personal-local.yml) |
| 短信与注册 | Keycloak 自定义插件向 `host.docker.internal:19445` 发请求。短信适配器用 macOS 钥匙串，非 Darwin 实现返回凭据存储不可用。12 月 5 日工作区已统一为普通 +86 手机号开放注册，早期两个测试账号沿用原身份与空间。项目已有阿里云号码认证、签名及登录模板。 | 公测沿用已批准的短信组合，提供 Linux 服务凭据和身份服务到短信适配器的私网访问。登录页目前的协议名称是文本，需要可打开的正式页面。[短信桥](../../../yijie-infra/local/personal-idp/src/ai/yijie/identity/SmsBridge.java) · [凭据实现](../../../yijie-api/internal/modules/personalsms/vault_stub.go) · [短信登录与旧配置兼容](../../../yijie-desktop/docs/personal-login-local.md) · [登录页](../../../yijie-infra/local/personal-idp/theme/login/personal-sms.ftl) |
| 模型、媒体和检索 | 现有 MiniMax、Kimi 从运营方本机受管文件取 Key。Seedream 和 Seedance 共用安装级方舟钥匙串配置。账号网页检索还依赖本机账号 API、`web-executor` 和受管 worker。Host 用本机运营 CA 签发的身份领取任务、回报结果与用量。 | 增加云端持钥、已登录账号的设备授权、可信用量和私网检索。用户安装包只携带公开配置，设备不需要运营方 Key 或 CA 私钥。[模型与设备启动](../../../yijie-desktop/scripts/login-local.py) · [媒体配置](../../../yijie-desktop/scripts/daily_product.py) · [视频调用](../../../yijie-agent-host/docs/feat173-video-generation.md) · [检索接线](../../../yijie-api/cmd/personal-local/web.go) · [现有内部执行路由](../../../yijie-api/internal/modules/personal/execution.go) |
| 聊天数据与积分 | 账号受理时，客户端发送 `display.task_title`，API 将标题和模型写入 `usage_title/usage_model`。首个标题可能取自消息文字或附件文件名。原设备可以为历史记录补传缺失标题。 | 公测沿用现有标题写入、补传和查询逻辑。将账号服务部署到云端后，在另一台 Mac 用同一账号核对已记录的扣费标题。[标题生成](../../../yijie-desktop/src-tauri/src/chat/database.rs) · [发送](../../../yijie-desktop/src-tauri/src/chat/personal_sends.rs) · [补传](../../../yijie-desktop/src-tauri/src/chat/credit_usage_labels.rs) · [账号侧入库](../../../yijie-api/internal/modules/personal/send.go) |
| 云部署能力 | Infra 的 `scripts/deploy.sh` 仅打印“Cloud deploy is not configured”。现有 apply/rollback 面向本机 Compose。已有非生产模板明确使用合成数据。项目已记录云资源规划和本机试用流程。 | 交付真实云镜像、路由、服务身份、迁移、发布与回退入口。保存预发、正式环境各自的实际部署记录。[部署脚本](../../../yijie-infra/scripts/deploy.sh) · [原非生产模板](../../../yijie-infra/environments/nonproduction/feat-125.template.yaml) |

**本机实测记录**　项目记录了本机真实短信开户、账号隔离、MiniMax 会话、图片与视频生成、文件交付、定时计划和按轮结算。12 月 2 日的媒体轮确实生成了一张图和一段视频。四轮操作均在原承接账号上完成。公网验收要用普通新注册账号、真实发行包和独立网络重做。[本机业务验收记录](../features/FEAT-179-account-first-daily-demo-migration/08-verification-report.md)

### 店铺与临时画布实测

**百人公测可以省去 Coze 工作流引擎、MySQL、Redis 和工作流对象存储（MinIO）。** 2026 年 12 月 5 日北京时间 14:39:38 至 14:58:25，在同一台 Mac 上使用 Apple Development 签名的易界 AI 完成验收。开始前通过项目命令正常停掉上述四个容器并保留数据卷。从首次启动、编辑到整个 App 退出并重开，四个容器的 ID、启动和退出时间均与停机时一致，Docker 记录的相关启动事件为 **0 次**。[本机验收记录](../../../.local/audits/native-workflow-20261205-143930-55cb0juv/验收记录.md) · [容器状态与事件](../../../.local/audits/native-workflow-20261205-143930-55cb0juv/services-observation.json)

| 签名客户端中的操作 | 实测结果 |
| --- | --- |
| 查看“我的店铺” | 店铺概览注明图表、报表和运营操作均为示例。AI 运营页标注“演示估算”，经营简报说明使用固定模拟样本。 |
| 创建并编辑工作流 | 创建弹窗说明离开后不会保存。在临时画布中添加“商品采集”、修改品牌字段，再连接“开始 → 商品采集 → 结束”，两条连线均显示已连接。试运行只显示配置提示，发布面板显示“暂不支持发布”。[实际画布截图](../../../.local/audits/native-workflow-20261205-143930-55cb0juv/01-实际画布与连线.png) |
| 继续编辑或离开 | 返回时弹出“离开临时画布？”。选择“继续编辑”后字段与连线仍在。确认“离开”后，刚创建的名称没有出现在列表中。[离开确认截图](../../../.local/audits/native-workflow-20261205-143930-55cb0juv/02-离开确认.png) |
| 正常退出整个 App 并重开 | 通过 ⌘Q 退出，再从同一入口启动并登录。“我的工作流”4 项和“推荐工作流”4 项的名称与顺序均与创建前相同。新建表单为空，新画布只有未连接的“开始”和“结束”两个节点。[重启后的列表](../../../.local/audits/native-workflow-20261205-143930-55cb0juv/03-重启后工作流列表.png) · [新画布截图](../../../.local/audits/native-workflow-20261205-143930-55cb0juv/04-重启后的初始画布.png) |

验收时还观察到，易界窗口在后台时曾持续显示画布加载提示，切回前台后可正常编辑。公网预发时仍需在另一台 Mac 上验证静态资源可达，并复测以上操作。

## 2. 公测用户应得到的功能

| 用户看到的功能 | 本次交付口径 |
| --- | --- |
| 登录、个人空间和积分 | 真实短信和个人空间。沿用首次开户 30.00 积分、用量、流水和申领。现行规则是余额低于 10.00 时每次申领 50.00，每人累计最多 4 次。“购买积分”保持当前禁用提示。用新账号验收，开发者历史空间、赠额及迁入资产只归原账号。[开户](../../../yijie-api/internal/modules/personal/workspace.go) · [申领规则](../../../yijie-api/internal/modules/personal/credit_claims.go) · [购买按钮](../../../yijie-desktop/src/components/yijie/YjCreditOverview.vue) |
| 对话、工具和媒体 | 保留 MiniMax-M3、Kimi K3.1 Pro 现有推理档和逐段回复、已有的文件与工具审批、内置检索、Seedream 生图、Seedance 生视频。分别验证普通聊天、显式专家、工具返回和产物交付。“即将支持”的模型沿用现状。[模型与专家验收](../features/FEAT-179-account-first-daily-demo-migration/08-verification-report.md) · [内置检索边界](../adr/ADR-0027-builtin-web-retrieval.md) |
| 文档、技能、专家、定时任务 | 将当前已交付的文档工具、可分发技能与专家资源逐项列入包清单，用户可生成、预览、导出并重开文件。连接器沿用可用性、选中与审批规则，用户凭自己的商户账号授权。定时任务沿用 App 运行、Mac 醒着且账号可用的条件。[文档打包基础](../../../yijie-desktop/document-runtime/README.md) · [本地定时设计](../adr/ADR-0020-local-scheduled-task-authority.md) · [连接器边界](../adr/ADR-0021-local-market-connector-authority.md) |
| 我的店铺 | 全部图表、店铺与商品数据、经营简报和运营操作均作示例展示。切换店铺、筛选、预览和模拟生成只改变当前页面状态，不向云端写入记录。用户主动导出的示例 CSV 由本机接收。[店铺页面](../../../yijie-desktop/src/pages/store/StorePage.vue) · [页面状态](../../../yijie-desktop/src/composables/useStoreDashboard.ts) |
| 工作流 | “我的工作流”和“推荐工作流”均展示内置示例。用户可点“创建工作流”，填写名称、描述，进入原画布添加和配置节点、调整位置与连线。创建弹窗说明仅本次体验，离开后丢弃，列表不新增记录。试运行、执行和发布均不产生业务操作。[示例列表](../../../yijie-desktop/src/pages/workflows/WorkflowPage.vue) · [临时画布](../../../yijie-coze/frontend/apps/workflow-local/src/showcase.ts) |

## 3. 公网拓扑与数据去向

| 位置 | 部署内容 | 数据边界 |
| --- | --- | --- |
| 用户 Mac | 签名的 Tauri 客户端、Desktop Host、固定 arm64 Codex Runtime、媒体 MCP、启用功能所需的 worker、文档工具、技能及专家。Native 与 Host/Runtime 继续只在机器内部通信。公网连接均由设备发起。 | 聊天、历史、附件、生成的文字/文档/图片/视频、保存位置、定时计划及本地执行映射归当前设备和账号。沿用 SQLCipher、钥匙串、Host 的 bbolt 和现有产物接收/确认机制。本机导出的文件由用户管理。[本地数据权威](../adr/ADR-0013-desktop-local-conversation-data-authority.md) · [删除与备份边界](../adr/ADR-0014-desktop-conversation-protection-and-deletion-boundary.md) |
| 官网和下载 | `foryj.com` 保留现有静态官网。建议 `download.foryj.com` 通过版本化 HTTPS URL 发布 DMG、摘要和发行说明。可选 R2 自定义域或现有等效下载服务。 | 下载存储只装发行制品。官网、安装包与用户生成内容各有明确归属。[R2 自定义域](https://developers.cloudflare.com/r2/buckets/public-buckets/) |
| 公网入口 | 建议预发 `auth-staging.foryj.com`、`api-staging.foryj.com`，公测正式环境 `auth.foryj.com`、`api.foryj.com`。受信任 HTTPS 443 按域分流至身份服务和账号/模型入口。 | 仅公布 OIDC 登录所需路径、账号和受授权的设备/模型操作。数据库、短信桥、内部结算、管理台、迁移和运维探针在私网。长响应单独配置超时、流式输出和缓存规则。 |
| 云端私网 | 易界定制 Keycloak、账号 Go API、短信适配器、模型/媒体接入、内置网页检索执行器，PostgreSQL 的业务库与身份库。账号 API 同时提供已校验的静态画布文件。 | 持久化身份绑定、设备归属及撤销、工作空间、权限、任务/供应商操作号、状态和脱敏审计。账号业务库保存积分明细所需的任务标题、模型、用量、扣费时间和积分数。云端备份仅覆盖所需后台状态。 |
| 外部供应商 | PNVS 处理短信。模型和媒体供应商按用户发起的操作处理所需输入。网关按需转送提示词、选用的附件和模型输出。 | 易界云端只做内存流式中转，或让设备取得限时授权后从允许的供应商源下载。供应商生成视频或提供下载地址可能临时持有结果，核实其保留期限、处理地域、删除和训练政策，写入隐私说明。 |

**积分明细（2026 年 12 月 5 日确认）**　任务标题保存在易界云端账号数据库。用户换一台 Mac 登录同一账号，打开“积分明细”，即可按已记录的任务标题、时间、模型和积分数核对扣费。删除原 Mac 上的聊天后，已入账的标题和扣费记录仍可查询。历史扣费若一直没有标题，“请求”列沿用现有文案“任务标题未记录”。隐私说明应写明标题可能取自首条消息或附件文件名。[明细查询和历史标题补传](../../../yijie-api/internal/modules/personal/credit_usage.go) · [积分明细界面](../../../yijie-desktop/src/components/yijie/YjCreditHistoryDialog.vue)

**聊天内容与产物**　聊天正文、附件内容和生成的文档、图片、视频等产物只保存在用户本地。调用模型或交付结果时，易界网关按需转发，设备也可从允许的供应商地址限时下载。入口、代理和模型网关关闭正文、附件及响应的持久缓存和落盘缓冲。对象存储、CDN、请求日志、错误追踪和云备份均不留存这些内容。对异步任务保留供应商操作号，供设备重查。

## 4. 云资源和运营方要准备什么

下面是**单个预发环境的起步配置**，规格供询价和首次测试使用。把并发流数、视频时长、下载带宽、数据库连接和第三方限额作为扩容依据。

| 开通时点 | 准备事项 |
| --- | --- |
| 地域确定后 | 选好运营主体和地域。沿用已有方案时，开阿里云中国香港 VPC、至少两个可用区的交换机、安全组，SAE 命名空间、私有镜像仓库、HTTPS ALB、公信证书及续期。私网应用通过 NAT 和固定出口访问短信及模型供应商。保留现有官网解析，先增加预发域。正式环境独立数据库、issuer、凭据、发布渠道和备份。[SAE 地域](https://help.aliyun.com/zh/sae/product-overview/regions-supported-by-sae) · [ALB 路由](https://help.aliyun.com/zh/sae/set-routing-rules-for-an-application-alb) · [SAE 私网出网](https://help.aliyun.com/zh/sae/configure-a-nat-gateway-for-an-sae-application-to-access-internet) |
| 登录预发 | 每环境一套私网 PostgreSQL 16，建立两个逻辑库、两个运行账号及受限迁移身份。预发可从 2 核/4 GB 起。在容器平台各常驻一份账号 API、Keycloak、短信适配器，可分别从 1 核/2 GB、2 核/4 GB、0.5 核/1 GB 起测。开备份、恢复和预算告警。 |
| 对话和媒体预发 | 一个模型/媒体接入服务，一份内置检索执行器及匹配 Linux 的 worker，分别可从 1 核/2 GB 起测。在线推理由已有供应商执行，首批无需自行购置 GPU。检查四类能力在选定地域的资格、配额、限流、实际模型 ID、计价和出口访问。 |
| 公测画布 | 将核验过的静态编辑器文件随账号 API 镜像或只读目录部署，由账号域的 `/editor/` 提供 GET/HEAD。前端资源可从项目中的 Coze 源码构建。预发与百人公测的采购清单均可省去 Coze 引擎、MySQL、Redis 和工作流对象存储（MinIO）。账号、身份及积分仍使用 PostgreSQL，DMG 使用独立的发行下载存储。[静态文件入口](../../../yijie-api/cmd/personal-local/workflows.go) |
| 正式公测前 | 按预发结果确定关键入口副本数与数据库可用性，核对平台、数据库、备份、ALB/NAT、出网/下载、短信、文本、检索和媒体的预算。为媒体设置独立总额与并发上限。100 个新号按现有规则最多获发 **23,000 积分**，即 100 × (30 + 4 × 50)。这是产品积分，真实账单按供应商用量计算。现有受理检查是余额大于零，一次已验的图加视频轮次合计 144.24 积分。要在派发前限制运营方的实际支出，并用 30 分的新号实测体验。[当前受理](../../../yijie-api/internal/modules/personal/send.go) · [媒体费用记录](../features/FEAT-179-account-first-daily-demo-migration/08-verification-report.md) |

运营方准备域名 DNS 权限、云账号及费用接收人、Apple 签名机、PNVS 已通过的签名与模板标识、各模型项目的最小权限身份、可用于真实验证的普通手机号及独立测试设备。现有文档登记的登录/注册模板为 `100001`，以同一 PNVS 账号控制台已批准、且本机实际使用的组合为准。分别在秘密管理服务建立预发与正式引用。服务账号按需读取。手机索引密钥与身份映射、签发密钥有各自的备份与轮换流程。[本机短信配置说明](../../../yijie-desktop/docs/personal-login-local.md) · [PNVS 发送接口](https://help.aliyun.com/zh/pnvs/developer-reference/api-dypnsapi-2017-05-25-sendsmsverifycode) · [PNVS 核验接口](https://help.aliyun.com/zh/pnvs/developer-reference/api-dypnsapi-2017-05-25-checksmsverifycode)

**开放地区的确认也应在采购前完成。** 若面向中国大陆用户，由运营主体按官网、下载 CDN、登录/API 的实际接入地核对 ICP 和公安联网备案。macOS 官网直装是否适用移动 APP 备案，向属地或接入商核实。境内公众生成式 AI 服务还要核对所用模型、应用登记或备案、公示及生成内容显式/隐式标识，包含导出的图片和视频。采用香港时，再核对手机号、提示词与附件的跨境处理、告知及适用依据。公测人数和 Apple 会员资格不能单独决定这些事项。[阿里云分地域备案说明](https://help.aliyun.com/zh/icp-filing/basic-icp-service/product-overview/faq-about-icp-filing-applications-in-different-scenarios) · [工信部 APP 备案解读](https://www.miit.gov.cn/zwgk/zcjd/art/2023/art_39b4f1acc36745b98478e0ec3e07128d.html) · [生成式 AI 服务管理办法](https://www.cac.gov.cn/2023-07/13/c_1690898327029107.htm) · [应用登记说明](https://www.cac.gov.cn/2025-09/10/c_1759222982377536.htm) · [生成内容标识](https://www.cac.gov.cn/2025-03/14/c_1743654684782215.htm) · [个人信息保护法](https://www.cac.gov.cn/2021-08/20/c_1631050028355286.htm) · [数据跨境规定](https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm)

当前 Seedream 请求显式设置 `watermark: false`。请把目标地区适用的标识要求落到实际展示和导出文件上，在预发核验导出原图和视频。供应商侧的水印参数只是其中一项。[当前图片请求](../../../yijie-agent-host/internal/imagegen/seedream.go) · [生成合成内容标识办法](https://www.cac.gov.cn/2025-03/14/c_1743654684782215.htm)

## 5. 按依赖顺序实施

### 1. 固定公测范围和服务契约

**负责方**　运营方、元仓、Contracts

从日常版逐项记录可点、可执行、示例和“即将支持”的入口，核对临时画布、专家、检索和店铺示例各自的入口。固定首发范围、目标 macOS、现有工作区兼容性、预算和每仓提交。按项目的 `production_hardened / public` 处理真实手机号、多租户和持久账本。把设备登记、续期/撤销、单次任务授权、媒体查询与可信结算的公开与内部契约先定版，沿用既有个人账号及审批语义。先部署能兼容旧客户端的服务端，再启用新客户端。

**验收**　有一份发行清单，列明每个按钮、执行位置、外部费用、权限、数据写入和验收样例。各消费者可固定相同契约版本。[现有账号契约](../../../yijie-contracts/openapi/public/personal-accounts.yaml) · [现有执行契约](../../../yijie-contracts/openapi/internal/personal-execution.yaml)

### 2. 建预发网络和两套数据库

**负责方**　Infra、API

建预发网络、镜像仓库、Secret、日志和私网数据库。增加正式账号进程和独立迁移作业，复用现有路由及业务模块，把固定回环、机器路径、本机 CA 替换为按环境校验的配置。应用用 TLS 核验数据库身份。对空业务库先运行公共迁移，再运行个人迁移及所需回填。验证 `personal_schema_version`。Keycloak 使用独立身份库。已有开发卷、演练账本、测试身份和历史文件留在原环境。

部署工作流画布时，将规范构建 `node scripts/yijie/workflow-editor.mjs build-showcase` 输出的 `bin/workflow-showcase-editor/dist` 作为独立静态制品复制到只读目录。将该目录及发行清单的 SHA-256 分别配置为 `YIJIE_PERSONAL_WORKFLOW_EDITOR_DIR` 和 `YIJIE_PERSONAL_WORKFLOW_EDITOR_SHA256`。部署时仅开放这组静态路径的 GET/HEAD。名称、描述、节点、连线只在客户端内存传递，未离开设备。该模块无需数据库迁移或工作流服务凭据。

**验收**　同一镜像和清单可重建预发。就绪检查确实读到迁移后的业务库。若要迁移个别既有用户，另核对 issuer/subject、内部用户/租户和余额，在隔离副本演练后逐笔对账。[现有迁移顺序](../../../yijie-api/internal/modules/personal/database.go) · [SAE 镜像部署](https://help.aliyun.com/zh/sae/use-images-to-deploy-applications-in-the-sae-console)

### 3. 接通公网上的普通短信注册

**负责方**　Infra、API、Desktop

构建带现有 Java 短信插件和主题的 Keycloak 镜像，配置正式 hostname、realm、公钥和原生桌面公共客户端。把短信桥迁到私网服务名，保留服务间双向验证。Linux 适配器从受控凭据源调用原 PNVS 发码/验码。前端和 Native 新增公测账号配置，复用 Native 的 production TLS 分支。严格校验 issuer、JWKS、客户端与受众。当前令牌受众为 `https://api.yijie.ai`，与访问域名分别配置。保留系统浏览器、PKCE S256、state/nonce 及本机随机端口回调。`yijie-account://login/return` 只负责唤回窗口。

**验收**　外网 Mac 使用系统信任和真实短信回到正确 App。首次开户只赠一次，重登回原空间。预发与正式的会话、钥匙串和账号互相隔离。[原生配置](../../../yijie-desktop/src-tauri/src/native_auth/config.rs) · [访问令牌验证](../../../yijie-api/internal/platform/authn/verifier.go) · [Keycloak 生产设置](https://www.keycloak.org/server/configuration-production)

在云控制台按以下顺序接线，便于定位是哪一段没有就绪。

1. 将账号 API、短信服务和带插件的 Keycloak 构建成固定摘要的 Linux 镜像，推送私有仓库。每个应用授予读取本服务秘密的权限。用一次性私网作业完成业务库迁移。
2. 启动私网短信服务，再启动 Keycloak。身份服务以受支持的生产模式启动，通过私网服务名调短信。把登录域指向 HTTPS 入口，核对 OIDC discovery 中的 issuer、授权、令牌、JWKS 和撤销地址。
3. 启动账号 API，从运维私网确认服务和数据库就绪。当前个人账号的 `GET /ready` 在数据库连通时返回 HTTP 204。为负载均衡配置相应的健康判断，并单独验证开户、权限和积分读取。
4. 在入口按账号域和路径配置转发规则，只转发已登记的客户端 API。私网短信、管理、结算与迁移接口由服务身份访问。预发包用预发域实测后，按同一清单在正式环境部署。[Keycloak 反向代理](https://www.keycloak.org/server/reverseproxy.html) · [当前个人服务探针](../../../yijie-api/cmd/personal-local/main.go)

### 4. 登记设备并控制调用费用

**负责方**　API、Infra、Desktop、Host

普通手机号通过现有短信验证后幂等开户。保留同号重发等待、供应商频控，设置服务侧发送速率、全局费用预算和异常告警。以官网招募节奏控制首批规模。运营方若需要某批收满即停，可暂停新增开户，老用户仍按正常流程登录。每次付费派发由后台复核账号、租户、设备和额度。设备首次登录时在本机生成密钥对并将私钥存入钥匙串，证明持有私钥后向服务端登记公钥，绑定用户、租户和本机 Host。重开复用，支持续期、单设备撤销和换机。桌面取得限定账号、租户、设备、任务、模型和有效期的短期凭证。保留本地 IPC 鉴权，内部结算仅由可信后台调用。

**验收**　未提前登记的两个普通 +86 号码都能注册，各自独立使用。撤销 A 的设备后无法再派发，B 正常。同一注册或发送的正常重试只开一个空间、只记一笔。[现有受理与账务接口](../../../yijie-api/internal/modules/personal/http.go) · [本机发证位置](../../../yijie-desktop/scripts/login-local.py)

### 5. 接入真实文本、媒体和网页检索

**负责方**　API、Host、Connectors

建立运营方持钥的模型/媒体接入。Host 向易界提交受授权的模型请求，继续复用原 Codex 线程、工具、审批、流式响应与取消。服务端选择已批准的模型与参数。文本接入保留当前 Runtime 使用的 Responses 流、工具事件、推理档和取消语义。代理实测首段及时送达，长请求不会被默认超时截断。媒体请求由服务器调用方舟。内置网页检索继续走账号 API → 私网 `web-executor` → 对应 Linux worker。供应商 Key 仅存在于后台秘密管理和需要它的进程，账务以网关观察的真实请求号、用量/账单为准。

**验收**　两种主聊分别拿到首段、增量及终态，已支持的检索带来源。图片可预览保存，视频可用原任务号查询、播放、保存。取消等待、重开、迟到回执只结算实际发生的用量。结果未知时保留原操作号，不自动重新生成。[主聊接线](../../../yijie-agent-host/internal/codex/chat_models.go) · [图片](../../../yijie-agent-host/internal/imagegen/seedream.go) · [视频](../../../yijie-agent-host/internal/videogen/seedance.go) · [检索执行器](../../../yijie-connectors/cmd/web-executor/main.go)

### 6. 装配能独立工作的桌面发行版

**负责方**　Desktop、Host、Codex、Skills、Connectors

用项目标准构建脚本装配完整的 macOS release 包。内含静态前端、Host、精确 Runtime/manifest、媒体 MCP、所需 worker、文档依赖、字体、技能和专家，并核对可分发许可。把 Host、Runtime 等资源改从已签名的安装目录定位，替换开发启动器传入的运营进程文件描述符。用户从 Finder 启动时无需开发机源码、Vite、Docker、工具链或运营 Key。保留用户主动选择的工作区和原生审批，保护 App 私有目录。按第 3 节验证云端扣费标题和本地产物交付，按第 2 节接入仅在内存中编辑的示例画布。

**验收**　在一台无开发工具的 Apple Silicon Mac 上，仅用安装包即可启动、登录、执行与保存。含文档能力的候选以 macOS 14+、arm64 为项目验收基线，实测最低版本后写官网。检查 App 标识、Bundle 版本和设置页版本一致。当前 Tauri/抽查账号包为 0.1.0，设置资料为 1.1.7 Main。[文档能力基线](../adr/ADR-0024-managed-document-capabilities.md) · [Tauri 配置](../../../yijie-desktop/src-tauri/tauri.conf.json) · [界面版本](../../../yijie-desktop/src/data/desktop-release.ts)

### 7. 签名、公证并接通下载

**负责方**　发布负责人、Desktop、官网

在签名机准备 Developer ID Application 及配套私钥。固定正式 Bundle ID、Team 与钥匙串组，核实所需分发 entitlement/profile。先签嵌套可执行文件和框架并核对签后摘要，再签外层 App、制作并签 DMG，启用 Hardened Runtime 和可信时间戳。用 `xcrun notarytool submit … --wait` 公证，Accepted 后用 `xcrun stapler staple` 装订最终 DMG，再计算 SHA-256。只使用新建的项目发行产物。

**验收**　先将候选放入预发下载路径。从浏览器实际下载，系统默认 Gatekeeper 可打开且无需安装开发 CA。在预发页面逐个检查顶部、首页与页尾的下载按钮，显示芯片、系统、版本、大小、摘要、使用条款和反馈入口。下载地址以版本命名并支持断点续传，DMG 摘要以装订后的文件为准。百人阶段可通过官网下载新版升级。已有用户须验证原数据和钥匙串可读。[Apple 分发签名](https://developer.apple.com/help/account/certificates/create-developer-id-certificates/) · [Apple 公证与装订](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow/)

### 8. 晋升正式环境并准备回退

**负责方**　Infra、发布负责人

按同一基线新建隔离正式环境，执行迁移、就绪检查与脱敏对账，按镜像 digest、数据库版本和最终 DMG 摘要建发行记录。准备上一兼容版、恢复点，以及按需暂停新开户和新派发的手段。监控外网下载、登录、短信成功率、模型首段、任务终态、媒体交付、待结算、余额及真实开销。先在正式域验证候选包的普通注册和真实任务，再将官网所有下载按钮切到验收过的同一文件。

**验收**　正常排空旧实例，分批放行。数据库恢复到隔离实例核账后再判定恢复可用。回退使用兼容版本或前向修复，保留新用户已经发生的消费和本地产物。[RDS 恢复说明](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/restore-data-of-an-apsaradb-rds-for-postgresql-instance)

官网放出下载前可用以下只读命令核对选中的正式文件和 issuer。`APP` 是从最终 DMG 安装的 App 的绝对路径，`DMG` 是浏览器实际下载的文件，`OIDC_ISSUER` 是该渠道包含 realm 路径的完整地址。将文件摘要与发布记录逐字比对，再做真实安装和使用。

```sh
codesign --verify --deep --strict --verbose=2 "$APP"
spctl --assess --type execute --verbose=4 "$APP"
xcrun stapler validate "$DMG"
shasum -a 256 "$DMG"
curl -fsS "${OIDC_ISSUER%/}/.well-known/openid-configuration" |
  jq -e --arg issuer "$OIDC_ISSUER" '.issuer == $issuer and (.jwks_uri | startswith("https://"))'
```

## 6. 扩大至约 100 人前的验收

| 检查 | 正常用户操作及通过条件 |
| --- | --- |
| 独立安装 | 在开发者 Mac 离线时，从外部宽带或手机热点打开官网，浏览器下载候选，SHA-256 与发布记录一致。全新 macOS 用户通过 Gatekeeper 安装打开，机器没有项目源码、Docker、模型 Key 或本机开发 CA。 |
| 身份与隔离 | A、B 各自首次短信登录、退出重开、再登录，首次奖励各一笔、空间各自独立。A 在干净的第二台 Mac 登录同一账号，核对账户余额，并比对同一笔扣费的标题、时间、模型和积分数。B 只能查看自己的明细。验证首次注册无需预设号码、取消登录、正常重发和单设备撤销。 |
| 工作能力一致 | 逐项跑两种主聊、Kimi 现有推理档、普通工具审批/取消、一次带引用的网页检索、一个专家、一项技能、一份可打开的文档、图片和视频的生成/预览/保存，以及一项在 App 内触发的本机定时任务。打开店铺的两个视图，验证示例操作无业务写入。在未部署工作流引擎、MySQL、Redis 和 MinIO 的环境新建临时画布、添加和编辑节点、调整连线，再退出、重进和刷新。确认弹窗提示、两组示例列表无新增、旧画布不可恢复，试运行和发布无真实调用。 |
| 本地产物与服务端数据 | 在预发创建一个样例任务，给标题、后续消息正文和附件内容分别使用不同的标记。原 Mac 可重开聊天、预览并导出生成物。第二台 Mac 的积分明细可见标题，聊天正文、附件和产物只在原 Mac 可读。用受限只读账号核对账单中的标题，并检查云库、对象桶、代理缓存、日志和备份均未留存正文标记、附件内容、成品文件或长期可访问的结果链接。另核实供应商实际临时留存政策。 |
| 费用与普通恢复 | 新号校验首次赠分和现有申领条件，覆盖两种模型各一次、媒体和检索。对同一个操作核对供应商请求号、用量、账本版本。正常取消、正常退出重开或在视频等待时切网，再查原任务。同一结果不再产生新订单、重复生成或重复扣分。已发生的费用即使客户端离线仍可对账。 |
| 容量与运维 | 建议先 2 人外网实用，再 10、30、100 人。先测目标线路的下载安装和长连接。面向大陆用户时覆盖电信、联通和移动的普通网络，再在预先批准的费用内按实际峰值并发验收。每批看短信送达、首段与完成耗时、设备拒绝、视频失败、待结算和供应商日支出。出现跨账号数据、重复扣费、预算失守或打不开签名包时暂停扩批。 |
| 维护与回退 | 正常停止新派发、排空或由用户正常取消在途工作，核对仍在供应商侧的任务，再回退服务镜像或下载指针。验证已安装新版的兼容恢复。一次隔离的数据库恢复应找回原用户、设备和积分流水。 |

**证据范围**　12 月 4 日的工程审计覆盖源码、历史验收、线上官网和本机候选制品。12 月 5 日新增的签名客户端实测覆盖店铺示例、临时画布、完整重启和四项工作流服务停机。公网域名下的短信及付费模型链路、Apple 公证包在异地新 Mac 上的安装、百人负载仍待验证。强杀、权限破坏、可执行文件替换及攻击注入验证因用户长期安全条款未执行，相关异常覆盖不作结论。后续以正常退出、取消、重开、网络切换和隔离恢复核验。
