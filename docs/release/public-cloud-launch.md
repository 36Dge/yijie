# 易界 macOS 客户端公网部署与发布手册

**本轮百人公测可以省去 Coze 工作流引擎、MySQL、Redis 和工作流对象存储（MinIO）。** 2026 年 12 月 5 日，本机签名客户端在四项服务全程停机时完成店铺展示、节点编辑和连线，正常退出重开后仍只有原来的 8 项示例。公测画布由账号 API 分发静态文件，账号、身份和积分继续使用 PostgreSQL。[实机结果与验收证据](public-beta-100.md#店铺与临时画布实测)

目标是让普通 Apple Silicon Mac 用户从 `foryj.com` 下载安装易界 AI。运营方已准备域名和 Apple 开发者账号，已开通 Kimi、MiniMax、生图和生视频。官网现由 ChatGPT 托管，拟迁到 Cloudflare。以下采用 Cloudflare 国际网络发布官网和下载、阿里云中国香港运行后台的参考方案。适用用户包括中国大陆 +86 用户。采购规格是小规模首发建议，待用目标账号核价并在公网预发实测。更新于 2026 年 12 月 2 日。

**上线的判据是开发者的 Mac 关机后，另一台普通 Mac 仍能从官网下载易界，用真实手机号登录，完成真实任务，看到结果和正确积分流水。** 第三节说明备案与访问，第五至八节说明部署和分发。采购看第四节，按仓执行与勾选看配套的[工程待办与验收清单](mac-cloud-implementation-checklist.md)。

## 一　当前版本离公网发布还有多远

| 环节 | 已有基础 | 转为公开服务要补的工作 |
| --- | --- | --- |
| 日常账号版 | 12 月 1 日的本机交付已验收真实短信登录、首次开户一次赠送 30.00 积分、回访原空间、一次真实 MiniMax 文本任务和扣费。日常入口在这台 Mac 已切到账号版。 | 为公开环境建立独立发布候选。现有发布记录的范围是本机，生产就绪与灰度观察属于后续交付。[本机交付](../features/FEAT-179-account-first-daily-demo-migration/10-delivery-summary.md) · [验收范围](../features/FEAT-179-account-first-daily-demo-migration/feature.yaml) |
| 账号 API 和数据库 | 个人账号进程要求本地配置，监听回环地址。账号连接池限定了数据库名、用户及 `127.0.0.1:19432`。账号迁移按顺序应用公共表和个人业务表。 | 增加生产的服务入口、内网数据库连接、TLS 和专用迁移任务，复用已有 Go 业务逻辑。只启动通用 `api-server` 会漏掉个人业务。[运行边界](../../../yijie-api/internal/platform/personallocal/runtime.go) · [数据库限定](../../../yijie-api/internal/platform/personallocal/database.go) · [两组迁移](../../../yijie-api/internal/modules/personal/database.go) |
| 登录和短信 | 桌面原生端限定 `https://localhost:18443` 的身份服务和 `https://localhost:19443` 的 API。Keycloak 自定义短信插件调用 Docker 宿主机，短信适配器依赖 macOS 钥匙串。 | 提供独立的预发和生产发行方、客户端信任配置、私网短信地址和 Linux 可用的凭据读取方式。保留系统浏览器登录后的本机临时回调。[原生认证](../../../yijie-desktop/src-tauri/src/native_auth/personal.rs) · [短信桥接](../../../yijie-infra/local/personal-idp/src/ai/yijie/identity/SmsBridge.java) · [非 macOS 凭据实现](../../../yijie-api/internal/modules/personalsms/vault_stub.go) |
| 执行和费用 | 账号启动器在开发机查找 Runtime 和运营模型密钥，为本机 Host 签发证书。现有个人执行接口通过双向 TLS 识别领取任务的 Host。 | 建立真实安装设备的登记、短期授权、撤销和云端模型调用。供应商密钥与计费凭据由运营侧保管。[账号启动器](../../../yijie-desktop/scripts/login-local.py) · [执行与费用接口](../../../yijie-api/internal/modules/personal/execution.go) |
| 部署和下载 | Infra 的云部署脚本目前只输出提示。本机账号包走开发签名。官网已有 macOS 下载入口，点击仍提示安装包暂未开放。 | 补生产镜像、环境清单、持续交付和可回退版本，制作 Developer ID 分发包并接上真实下载链接。登录界面的协议和隐私政策也要换成正式文本。[部署脚本](../../../yijie-infra/scripts/deploy.sh) · [现行签名](../../../yijie-desktop/scripts/personal_signing.py) · [官网下载入口](../../../yijie-site/dist/site.js) · [本机界面核验](../features/FEAT-179-account-first-daily-demo-migration/08-verification-report.md) |

## 二　服务与数据放在哪里

| 位置 | 部署内容 | 用户可感知的效果 |
| --- | --- | --- |
| 用户的 Mac | 签名的桌面 App、Host、固定版本的易界 Codex Runtime、启用功能需要的资源和本地工具。用 SQLCipher 保存按账号隔离的聊天、待发送记录和本机计划，钥匙串保护本机密钥，Host 的 bbolt 保存执行映射。 | 安装后直接打开。相同账号换电脑可以取回云端空间和余额。旧电脑的聊天正文、文件引用和定时计划继续归原设备。跨设备同步和退出 App 后的云定时执行需要单独设计。[本地数据职责](../adr/ADR-0013-desktop-local-conversation-data-authority.md) · [删除与恢复](../adr/ADR-0014-desktop-conversation-protection-and-deletion-boundary.md) · [定时执行范围](../adr/ADR-0020-local-scheduled-task-authority.md) |
| 云端公网入口 | 官网、下载与更新域名、登录域名、业务 API。业务 API 提供经认证的设备调用入口。用户发起 HTTPS 连接，设备无需公网 IP 或路由器端口映射。 | 用户从任何受支持的普通网络登录和使用。浏览器完成登录后回到发起登录的 Mac。 |
| 云端私网 | 身份数据库、账号数据库、短信适配器、模型供应商适配、费用结算、审计，以及首发承诺的工作流或连接器服务。后台管理通过受限网络或身份访问代理进入。 | 每个人只使用自己的身份、余额、工作流与商户授权。运营方可以撤权、控费和定位一次失败请求。 |
| 外部供应商 | 阿里云号码认证 PNVS、已开通的两种文本模型及生图和生视频、按产品范围启用的检索与商户平台。核对现有合同、额度和允许的服务地区。 | 用户无需填运营方模型 Key。使用商家的第三方服务时由商家授权。隐私说明列清手机号、模型输入和生成文件会发给谁、保留多久。 |

**首发功能逐项定范围。** 以下清单也适用于希望当前日常功能全部对外开放的情况。对外承诺一项，就把该行依赖、权限、预算和验收排入同一次发布。

| 对外功能 | 对应准备和完成条件 |
| --- | --- |
| 手机号、个人空间、文本任务和积分 | 生产身份服务、号码认证、账号 API、PostgreSQL、受控设备执行入口和至少一个真实模型端点。这是第一条应该在公网预发打通的链路。 |
| 持久化工作流（扩展方案） | 部署项目适配过的 Coze 镜像、编辑器资源和账号 API 的工作流模块。账号版还用到 MySQL、Redis 和 MinIO 对象存储。可用托管 MySQL、Redis 兼容服务替换对应依赖。选 OSS 替换 MinIO 时，先实测实际读写、签名、过期链接和历史资源访问。用两个账号分别创建、保存、运行、重开工作流，核对空间归属。[账号工作流装配](../../../yijie-api/cmd/personal-local/workflows.go) · [实际依赖](../../../yijie-infra/compose/workflow-account.yml) · [OSS 的 S3 兼容范围](https://help.aliyun.com/zh/oss/developer-reference/compatibility-with-amazon-s3) |
| 店铺和连接器 | 为每个承诺的平台核对应用审核、回调域名、商用授权、配额、数据范围。商户本人授权，凭据归 Connectors，执行前核权，需要审批的动作保留原生审批及服务端校验。逐个平台用真实授权读出本店数据并验证撤销。当前店铺示例报表在上线文案和界面中应标清。[连接器职责](../adr/ADR-0021-local-market-connector-authority.md) · [实际账号验收](../features/FEAT-179-account-first-daily-demo-migration/08-verification-report.md) |
| 图片、视频、联网检索 | 分别核对供应商资质、地区、并发、计价、限额、内容标识和隐私条件。检索依照现有设计由 Connectors 服务端持钥。媒体异步任务要能凭原任务号查询、取消本地等待、交付和保存，避免重复创建及计费。[内置媒体](../adr/ADR-0025-builtin-media-mcp.md) · [内置视频](../adr/ADR-0026-builtin-video-mcp.md) · [网页检索](../adr/ADR-0027-builtin-web-retrieval.md) |
| 技能、专家、文档生成和定时任务 | 打包已准许分发的技能、专家和文档工具、字体及许可证，在无开发工具的 Mac 上打开真实产物。定时任务沿用本机运行条件，说明合盖、退出、关机对执行的影响。[文档运行环境](../adr/ADR-0024-managed-document-capabilities.md) · [技能发布](skills-release.md) |
| 知识库、运营后台和收费 | 知识库检索另需采集与授权、切分、Embedding、pgvector、索引版本及检索质量验收，当前知识仓将 pgvector 标为占位。运营后台只发布已有真实 API 支持的操作。若销售积分或订阅，增加支付商户、订单、验签回调、幂等入账、退款、对账、客服及发票流程。现有积分扣减仅能证明账本流程。[知识仓现状](../../../yijie-knowledge/README.md) · [后台职责](../../../yijie-admin-web/README.md) |

## 三　境外托管的备案条件和实际访问

**按网站接入地域判断。** 如 `foryj.com` 的官网、下载、登录和业务 API 都在中国内地以外提供接入，CDN 也只使用内地以外的节点，按接入商公开规则，这条路径通常无需办理中国内地网站 ICP 备案。域名可继续留在 Cloudflare Registrar，转出等待期不妨碍此方案。如果某个子域仍指向中国内地源站，或启用内地 CDN、Cloudflare China Network，须对该实际接入办理相应手续。[阿里云分场景说明](https://help.aliyun.com/zh/icp-filing/basic-icp-service/product-overview/faq-about-icp-filing-applications-in-different-scenarios) · [Cloudflare 中国网络 ICP 说明](https://developers.cloudflare.com/china-network/concepts/icp/)

| 名称 | 计划中的真实去向 | 验证方法 |
| --- | --- | --- |
| `foryj.com`、`www.foryj.com` | Cloudflare Pages 普通全球服务，部署项目自己的静态文件。两个域名选择一个作为主站，另一个统一跳转。 | 从普通浏览器打开官网、静态资源、协议和下载入口，无需 ChatGPT 会话。先用验收域验证，再切正式域。 |
| `download.foryj.com` | Cloudflare R2 正式自定义域，按版本存 DMG、更新归档和签名。预发包用独立桶和限定领取方式。 | 浏览器下载、文件摘要、断点续传及稳定版本更新均可验证。 |
| `auth-staging.foryj.com`、`api-staging.foryj.com` | Cloudflare 仅做 DNS 解析，CNAME 指向香港预发 ALB。 | 公司以外网络的 Mac 信任证书，可获得预发 OIDC 信息。账号与生产隔离。 |
| `auth.foryj.com`、`api.foryj.com` | 解析到独立的香港生产 ALB，登录、设备、模型请求继续走这一组域名。 | 生产 issuer、证书、DNS、受众和回调按发布清单逐项核对。 |
| 短信、模型及商户供应商域名 | 香港后台主动访问供应商获准的 API。当前代码包含内地供应商端点，例如用于图像生成的方舟北京端点。 | 记录实际出网、允许区域、输入与结果的数据流。区分供应商为易界处理数据和易界自己向用户提供域名接入。[生图适配代码](../../../yijie-agent-host/internal/imagegen/seedream.go) |

**能否正常访问要用实际线路验收。** 独立托管可以移除官网对 ChatGPT 托管链路的依赖。Cloudflare 明确提示跨境访问可能存在延迟和可靠性问题。分别从大陆电信、联通、移动的普通网络测试官网、下载、登录以及流式模型响应，记录成功率、耗时和失败环节。以实际访问结果决定是否扩大分发。[Cloudflare 网络说明](https://developers.cloudflare.com/china-network/)

**网站 ICP 之外的事项。** 阿里云的境外源站说明还单列公安联网备案。境内运营主体应结合所在地核实该项。工信部的 APP 备案通知面向移动互联网应用，macOS 官网直装按具体业务和分发渠道核实口径。面向境内公众提供生成式 AI，要向属地核实应用登记或备案、公示和生成内容标识的适用要求。针对大陆手机号、商家资料、提示词及媒体经香港处理的路径，落实告知、合法处理依据、保留和删除期限，并核查适用的数据出境条件。若拟收费，同时核定经营资质与收款方式。上述事项在开放服务前跟进。[工信部 APP 备案解读](https://www.miit.gov.cn/zwgk/zcjd/art/2023/art_39b4f1acc36745b98478e0ec3e07128d.html) · [生成式人工智能服务管理暂行办法](https://www.cac.gov.cn/2023-07/13/c_1690898327029107.htm) · [应用登记公告](https://www.cac.gov.cn/2026-09/14/c_1791136833136332.htm) · [内容标识办法](https://www.cac.gov.cn/2025-03/14/c_1743654684782215.htm) · [个人信息保护法](https://www.cac.gov.cn/2021-08/20/c_1631050028355286.htm) · [数据跨境规定](https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm)

## 四　云资源采购清单和计算费用

**先只建香港预发。** 在阿里云选择中国香港 `cn-hongkong`，开通 SAE 托管容器，按应用设置实例数。表内数量均为单个环境。预发转生产时新建隔离的生产环境，分别核算持续费用。下列资源组合无需购买 ECS、GPU 或 Kubernetes 集群。[SAE 支持地域](https://help.aliyun.com/zh/sae/product-overview/regions-supported-by-sae) · [SAE 实例规格](https://help.aliyun.com/zh/sae/product-overview/sae-instance-types) · [香港 ALB 可用区](https://help.aliyun.com/zh/slb/application-load-balancer/supported-regions-and-zones)

### 持续运行的应用实例

| 何时开 | SAE 应用及职责 | 建议每实例 CPU / 内存 | 预发 | 小规模正式 |
| --- | --- | --- | --- | --- |
| 验证登录 | 账号 API。复用个人开户、RBAC、积分与审计，新增设备登记和受控设备入口。 | 1 核 / 2 GB | 1 | 2 |
| 验证登录 | Keycloak。打包易界短信插件及品牌登录页。正式双实例验证会话共享和节点发现。 | 2 核 / 4 GB | 1 | 2 |
| 验证登录 | 私网短信适配器。连接 PNVS 发码、核验和记发送预算。 | 0.5 核 / 1 GB | 1 | 2 |
| 接四种模型 | 一个新建的云端模型接入服务，共用一套鉴权、受理与用量核对，内部分四类适配。API 提供用户访问入口。 | 1 核 / 2 GB | 1 | 2 |
| 开放持久化工作流时 | 为需要保存草稿、版本和执行记录的扩展方案部署 Coze 工作流引擎。 | 2 核 / 4 GB | 1 | 2 |
| 开放内置网页检索 | `yijie-connectors/cmd/web-executor` 与其 Linux worker，由账号 API 通过私网委派。按已取得的检索权限启用。 | 1 核 / 2 GB | 1 | 2 |

单环境合计为 **仅登录预发 3 个实例，含四种模型 4 个，另含持久化工作流和网页检索 6 个**。按表中双副本运行的正式环境分别为 6、8、12 个实例。数据库迁移是一次性作业。用户 Mac 上的 Agent Host 和 Codex Runtime 随安装包分发，实例数无需按用户人数采购。正式双副本需实际分散到可用区，并验证滚动发布、数据库连接池和模型并发上限。[账号服务](../../../yijie-api/cmd/personal-local/main.go) · [账号工作流](../../../yijie-api/cmd/personal-local/workflows.go) · [网页执行进程](../../../yijie-connectors/cmd/web-executor/main.go)

### 配套资源与开通时点

| 开通时点 | 产品和数量 | 控制台配置及费用要点 |
| --- | --- | --- |
| 官网迁移 | 现有 Cloudflare 账号与 DNS 区域、Pages 项目 1 个 | 复用 `foryj.com`，先部署 `yijie-site/dist`，在 Pages 绑定自定义域。当前静态目录 81 个文件，最大单文件约 1.65 MiB。Pages 的单文件上限为 25 MiB。[Pages 直接部署](https://developers.cloudflare.com/pages/get-started/direct-upload/) · [域名绑定](https://developers.cloudflare.com/pages/configuration/custom-domains/) · [Pages 限额](https://developers.cloudflare.com/pages/platform/limits/) |
| 发安装包 | Cloudflare R2 每环境 1 个发行桶 | 仅放本渠道的发行制品。正式使用自定义域，预发收紧领取权限。核算存储和读写请求。用户附件不放入公开发行桶。[R2 自定义域](https://developers.cloudflare.com/r2/buckets/public-buckets/) |
| 登录预发 | 香港 VPC 1 个、至少 2 个可用区的交换机、安全组、SAE 命名空间 1 个 | 每个环境独立网络和身份。计算靠 SAE，内部服务以稳定私网服务名通信。迁移作业直接连 RDS 内网地址。[SAE 内部服务发现](https://help.aliyun.com/zh/sae/sae-2-microservices-configure-application-access-based-on-kubernetes-services) |
| 登录预发 | 香港公网 ALB 1 个、HTTPS 监听、覆盖本环境登录与 API 的可信证书 | 一套 ALB 按域名分流。按两个可用区规划各 1 个入口 EIP，核对购买页自动分配/已选 IP，避免重复下单。另计负载均衡容量与公网流量。[公网 ALB 与 EIP](https://help.aliyun.com/zh/slb/application-load-balancer/configure-cname-resolution-for-alb) |
| 登录预发 | 香港公网 NAT 网关 1 个、出口 EIP 1 个 | 在本方案里供私网应用访问 PNVS 和模型。配置 SNAT、路由及供应商需要的白名单。两区 ALB 的入口地址和 NAT 的出口地址分别计入网络预算。[SAE 私网应用出网](https://help.aliyun.com/zh/sae/configure-a-nat-gateway-for-an-sae-application-to-access-internet) |
| 登录预发 | 香港 RDS PostgreSQL 16 每环境 1 个实例，里面建 2 个逻辑库 | 账号业务库、Keycloak 身份库分属不同账号。预发可从 2 核 / 4 GB、50 GB 云盘起步。小规模生产可从跨可用区高可用 4 核 / 8 GB、100 GB 起步。预发若选基础版，须在匹配生产的高可用实例上另演练日志备份与按时间点恢复。核算实例、存储、备份和临时恢复实例。[RDS 规格](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/primary-apsaradb-rds-for-postgresql-instance-types/) · [恢复条件](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/restore-data-of-an-apsaradb-rds-for-postgresql-instance) |
| 登录预发 | 私有 ACR 1 个，按应用或仓库分镜像 | 可由同一仓库服务保存预发与生产镜像，分开写入和晋升权限。选择香港可售、支持所选 SAE 拉取方式的版本，核价实例及存储。迁移作业可复用账号 API 的同一镜像。[ACR 版本及地域](https://help.aliyun.com/zh/acr/product-overview/supported-regions) · [SAE 拉取镜像](https://help.aliyun.com/zh/sae/use-images-to-deploy-applications-in-the-sae-console) |
| 登录预发 | RAM 身份、Secret、SLS 日志、云监控和预算告警，每环境 1 套 | 预发可用 SAE Secret 只读挂载。生产建议香港 KMS 凭据管理与受控交付，按密钥数、调用数及所选实例规格核价。独立保管号码索引密钥、服务证书、数据库与运营方密钥。日志限制保留期、检索范围与写入量。[KMS 香港支持](https://help.aliyun.com/zh/kms/key-management-service/product-overview/supported-regions) · [凭据管理](https://help.aliyun.com/zh/kms/key-management-service/product-overview/getting-started-with-secrets-manager) |
| 登录预发 | 既有阿里云号码认证 PNVS、配套签名和模板、按条预算 | 使用现有能发码的服务资料，核实获准的生产用途、+86 模板、香港服务端调用条件、限频和余量。发送和校验走各自接口。[PNVS 登录短信](https://help.aliyun.com/zh/pnvs/user-guide/sms-authentication-service/) |
| 构建与分发 | Linux 构建执行器和 macOS 构建/签名环境各 1 个通路 | 有现成设备或 CI 可复用，按需付构建分钟。Apple 开发者账号已具备，需准备分发证书、对应授权和更新签名密钥。 |
| 模型联调 | 已开通的 Kimi、MiniMax、图像、视频四项 | 复用现有供应商账号。确认实际 API 项目、模型 ID、香港出网可用性、面向多用户的商用范围、速率和真实账单。易界负责服务端持钥、每用户额度和回执。 |
| 持久化工作流或单独约定的私有产物云存储 | 香港 RDS MySQL 1 个、托管 Redis 兼容服务 1 个、香港私有 OSS 业务桶 1 个 | MySQL 和 Redis 随 Coze 开，版本与当前镜像核对。可从 MySQL 2 核 / 4 GB、Redis 1 GB 预发起测，生产按负载选择主备规格。私有 OSS 按实际用量，如媒体先需要云存放，可提前单独开桶。替换 MinIO 要验证 SDK、预签名、上传下载和过期。[工作流 Compose](../../../yijie-infra/compose/workflow-account.yml) · [OSS S3 兼容范围](https://help.aliyun.com/zh/oss/developer-reference/compatibility-with-amazon-s3) |
| 独立功能 | 知识检索、现金收费、后台管理、全天候云调度 | 依产品范围分别设计。基础账号无需购买向量数据库。现有定时任务随用户 Mac 生命周期运行。知识库、云调度或现金充值上线各有独立验收。 |

### 只算托管计算的月费示例

按阿里云中国站公布的香港标准版默认机型首阶原价、每月常开 730 小时估算。单位单价为 0.00006944 元/CU，1 核秒计 1 CU，1 GB 秒计 0.25 CU。假设未进入更高阶梯、无折扣、无超额临时磁盘。以登录预发为例，`(3.5 + 7 × 0.25) × 730 × 3600 × 0.00006944 ≈ 958 元`。表中规格和费用用于控制台询价，实际以账号账单为准。[SAE 官方计费表](https://help.aliyun.com/zh/sae/product-overview/billing-new)

| 运行范围 | 常驻副本 | 仅 SAE 计算费，约元/月 |
| --- | --- | --- |
| 登录预发 | 3 | 958 |
| 登录和四种模型预发 | 4 | 1,232 |
| 登录、四种模型、工作流、网页检索预发 | 6 | 2,053 |
| 登录和四种模型生产，两副本 | 8 | 2,464 |
| 上述全部六类服务生产，两副本 | 12 | 4,106 |

**月度总预算**另加 RDS、ALB、NAT、EIP 与流量、ACR、凭据服务、日志、对象存储、短信、供应商模型用量及构建。预发和生产同时运行就分别计费。预发可按联调窗口正常启停，公开服务保留常驻实例。先用目标账号生成资源报价，再根据首批实测任务量设置月度费用告警。[阿里云价格计算器](https://www.aliyun.com/price/product)

## 五　代码和构建流水线要交付什么

1. **固定要发行的版本。** 在项目中新建面向公网的 `production_hardened + public` 发布工作，复用本机已验证的业务规则。把账号、设备委派、模型流和费用归属的跨进程变更先落实到 `yijie-contracts`。固定 API、Host、Runtime、Desktop、工作流静态编辑器、连接器、技能与基础设施所用版本，记录可复现的源码提交、依赖、镜像或制品摘要和支持的旧客户端。对已有开发分支先完成评审和预发晋升。[契约治理](../dev/contract-first.md) · [版本晋升](../dev/branch-and-release.md)
2. **为账号服务提供生产启动入口。** 复用个人开户、RBAC、任务受理、积分、审计等逻辑。为 Linux 容器接入内网 RDS、私有服务发现、就绪探针与正常退出。将生产配置和本机配置分开验证，保留本机限制。对公网逐条登记必需的路由，隔离旧 `/v1/tasks`、演练、迁移、结算与管理接口。API 从有效令牌和数据库成员关系核定用户、租户与每个资源的权限。[账号 API](../../../yijie-api/cmd/personal-local/main.go) · [通用 API 路由](../../../yijie-api/internal/app/app.go)
3. **把正式身份和短信接通。** 生产版 Keycloak 镜像带易界短信插件和登录主题，配置独立 realm、签名密钥、生产主机名、私网短信端点与相互认证。桌面是公开客户端，系统浏览器走 OIDC 授权码和 PKCE S256，保留动态 `127.0.0.1` 回调、state、nonce、刷新轮换和注销。短期访问令牌留在原生内存，刷新凭据保存在系统钥匙串。API 校验 issuer、JWKS、算法、受众、有效期、客户端和短信认证声明。当前固定 audience 为 `https://api.yijie.ai`，这是令牌标识。实际域名归属单独核实，变更受众须同步契约和两端验证。Linux 短信适配器通过云凭据服务装配，保留发送意图去重、供应商反馈、月预算及单次验码。[身份决策](../adr/ADR-0012-authoritative-identity-tenant-and-permission-boundary.md) · [账号令牌校验](../../../yijie-api/internal/platform/authn/verifier.go)
4. **给安装在陌生 Mac 上的 Host 一条可信的出站通道。** 推荐设备在本地生成私钥，登录后由云端登记账号及设备，按任务下发短期、可撤销的执行授权。由受认证的公网设备入口校验设备、租户、操作和有效期，再转到私网领取及结果服务。原有本机内部端口和签发 CA 留在其信任边界。关闭账户、退出设备、过期和撤权均应在服务端生效。沿用易界 Codex 的执行、审批和取消能力。[现行本机签发方式](../../../yijie-desktop/scripts/login-local.py) · [现行私有执行契约](../../../yijie-contracts/openapi/internal/personal-execution.yaml)
5. **把四类已开通的付费调用与可信账单接起来。** 此方案将模型接入作为一个独立 SAE 应用。按用户、任务、模型和额度授权，由云端持供应商 Key。按实际 Runtime 协议传递流式响应、工具调用、取消、请求号和用量。图片与视频沿用对应模型能力，记录异步任务、结果交付和费用。服务端按可信的供应商请求、用量及定价结算。重复回执去重，结果未知先查证。将易界出资的模型和用户自付的第三方服务分别核算。[积分与成本归属](../features/FEAT-177-local-demo-turn-credits/08-billing-units-and-cost-ownership-audit.md)
6. **解除本地功能依赖。** 将账号版的工作流引擎地址、编辑器资源路径、服务凭据和空间映射接到生产私网。梳理联网检索、文档、生图、生视频、店铺、技能和连接器各自的本机路径、凭据和权限。把首发需要的本地组件放入发行制品，把运营配置交给云服务。某项准备较晚时，由产品明确开放日期、入口状态和官网描述。
7. **交付基础设施清单和两条流水线。** 在 `yijie-infra` 编写版本化环境声明、镜像构建、迁移、部署、健康检查和流量回退步骤。云端流水线构建与 SAE 目标架构匹配的 Linux 镜像并推送 ACR。受控 macOS 构建机或托管 macOS CI 用同一发行清单构建桌面和 sidecar，生成 SBOM、第三方许可证、签名及摘要。配置中的域名和公开标识可审计，密钥只引用托管位置。[Infra 现状](../../../yijie-infra/docs/deployment.md) · [桌面发布要求](desktop-release.md)

## 六　第一次在阿里云部署和启动

先在预发完成下列操作，使用测试主体、独立的短信和模型预算。达到验收要求后，按同样顺序将同一批服务器镜像发布到生产，使用生产独立的配置、密钥和数据库。

每个环境先填一份配置单。公开项包括 API HTTPS 地址、完整 OIDC issuer、桌面 client ID、API audience、下载与更新 URL。私网项包括各服务的 DNS 和监听端口、账号库与身份库名称、迁移及只读/读写角色、证书和凭据引用、实际模型 ID、短信模板和预算。发行客户端只接收其需要的公开项，原生调用和 WebView 内容安全策略仅允许各自需要的目的地。这些是新生产入口的配置要求，当前本地程序仍会执行第一节所列的固定检查。

| 顺序 | 操作 | 进入下一步的条件 |
| --- | --- | --- |
| 1 | 在云控制台创建环境、VPC、两个可用区的交换机、安全组、私有 ACR、日志和凭据存储。准备实际域名、证书、内网服务名和按需出网。 | 部署身份能拉取本环境镜像、读取本服务凭据。入口、出口、证书续期和费用责任人均明确。 |
| 2 | 在 RDS 建账号库和身份库，创建迁移账号、运行账号。选择持久化工作流扩展方案时，再创建 MySQL、Redis 及工作流私有对象桶。设置连接池上限、备份和恢复保留期。 | 从同一私网的受限任务成功校验数据库证书并连通。备份策略已生效。 |
| 3 | 由 CI 从固定版本构建，推送 API、SMS、带插件的 Keycloak、模型接入及所选功能的镜像。记录每个固定版本对应的 digest。 | 预发能拉取指定版本，制品清单中没有开发机路径、运营 Key 或开发 CA 私钥。 |
| 4 | 已有数据先建立并核实升级前恢复点。通过受限的一次性任务先执行公共 PostgreSQL 迁移，再执行个人账号迁移，核对 `personal_schema_version`。Keycloak 用其受支持的初始化/升级机制维护身份表。启用 Coze 时另跑对应的 MySQL schema 迁移，核对对象桶。每个目标库同一时刻只允许一个发布任务迁移。 | 两组业务表版本与镜像匹配。Go 的通用迁移入口只覆盖其中一部分。为新建库保留初始备份，让应用启动时检查版本。[个人库迁移实现](../../../yijie-api/internal/modules/personal/database.go) · [SAE 任务模板](https://help.aliyun.com/zh/sae/job-template-management-2-0) |
| 5 | 在 **SAE → 创建应用 → 镜像部署**，选择命名空间、VPC、交换机和固定 ACR 版本。逐服务设置启动命令、监听端口、凭据引用、实例数、资源、健康检查、日志和优雅下线时间。先启动私网短信服务。准备好生产优化镜像后，用 `/opt/keycloak/bin/kc.sh start --optimized` 启动身份服务。配置 realm、桌面客户端、短信认证流程，以及登录域的 DNS、ALB 证书和受限路由。 | Keycloak 内网探针就绪，通过登录域名读到与客户端配置一致的发行方和公钥信息。自定义短信插件通过私网调用适配器。[SAE 部署入口](https://help.aliyun.com/zh/sae/use-images-to-deploy-applications-in-the-sae-console) · [Keycloak 生产镜像与启动](https://www.keycloak.org/server/containers) |
| 6 | 启动账号 API 和其中的设备登记入口，先从私网确认就绪。百人公测由账号 API 提供静态画布资源，模型和网页检索应用在对应阶段启动。持久化工作流扩展方案另行启动 Coze 引擎。 | 账号 API 可访问两组业务表并校验发行方。已启用的后续服务可访问供应商或自己的私网依赖。 |
| 7 | 将业务 API 加入香港 ALB 的 443 路由，配置对应 DNS。身份域放行所需 OIDC、登录动作与主题资源。API 域仅放行公共契约，内部结算、短信、管理和探针走私网。设置请求体大小与超时，实际验证 TLS 和流式响应。 | 从外网能打开预发域名，系统信任证书。登录阶段先验真实登录。开模型后再验首段、增量输出、取消与终态。[ALB 路由](https://help.aliyun.com/zh/sae/set-routing-rules-for-an-application-alb) · [Keycloak 反向代理](https://www.keycloak.org/server/reverseproxy) |
| 8 | 在预发安装包中写入预发公开配置，由干净的 Mac 执行第八节的用户流程。完成数据库恢复、版本回退和费用核对。将同一发行基线晋升到生产，先开放指定灰度账号，最后切换官网下载和稳定更新渠道。 | 发布记录包含镜像摘要、数据库版本、DMG 摘要、验收结果及回退目标。首批生产用户实际完成任务并对账后扩大范围。 |

云服务日常由 SAE 按配置保持期望实例数。运维修复或换版本时，在目标应用选择“部署应用”，选指定镜像并分批发布，先等新实例就绪，再正常排空旧实例。如果安全退出无法完成，暂停该次发布、保留在途记录并排查。用户每天使用时只需打开 App。[SAE 健康检查](https://help.aliyun.com/zh/sae/set-health-check-2-0/) · [分批发布](https://help.aliyun.com/zh/sae/perform-a-phased-release-for-an-application)

下面是**正式入口开发完成后**可在运维终端执行的只读检查。三个变量分别取自同一目标环境的完整发行方 URL、运维私网可达的账号就绪 URL、已获准分发的 DMG URL。按现行账号实现，`GET /ready` 在数据库可用时返回 204，可将该状态设为探针成功条件。这些命令验证服务和分发入口，真实登录与扣费要用客户端验收。

```sh
set -eu
discovery=$(curl -fsS --max-time 15 "${OIDC_ISSUER%/}/.well-known/openid-configuration")
printf '%s\n' "$discovery" |
  jq -e --arg issuer "$OIDC_ISSUER" '.issuer == $issuer and (.jwks_uri | startswith("https://"))'
ready_status=$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' "$ACCOUNT_READY_URL")
test "$ready_status" = 204
dmg_status=$(curl -fsSIL --max-time 30 -o /dev/null -w '%{http_code}' "$DMG_URL")
test "$dmg_status" = 200
```

### 现有账号和数据如何上线

- **面向新用户**可从空生产库初始化，创建系统角色、配额和已批准的目录。按正式活动规则首次开户。开发卷、示例租户、演练赠额和开发凭据留在原环境。
- **若要让已在本机开户的人延续账号和余额**，先核实名单和迁移授权。建立旧/新 issuer、subject、内部用户、租户的一对一映射，核对手机号索引密钥和活动绑定。明确准备继承的资产、已撤销的授权和商户重授权清单。先在隔离库演练，核对开户奖励、账本版本及余额、已受理未结算任务和迟到费用。约定窗口正常暂停旧写入，收敛增量，按同一批次仅切换一次。切换后对账，保留审计和新的消费。不能只凭相同手机号合并两个身份。[身份索引绑定](../../../yijie-api/internal/modules/personalsms/binding.go) · [当前切换和恢复要求](../features/FEAT-179-account-first-daily-demo-migration/09-release-and-rollback.md)
- **保护用户 Mac 上的数据。** 登录域或签名身份变化前，在升级候选中确认同一用户能打开原来的加密库。按原账号范围迁移所需引用，保持已删除数据的状态。云端备份覆盖服务端数据，聊天和本机计划按桌面存储边界管理。[本地保护边界](../adr/ADR-0014-desktop-conversation-protection-and-deletion-boundary.md)

## 七　制作用户能直接安装的 Mac 版本

1. 在 Apple Developer Program 的发行团队下确定长期 Bundle ID、Keychain Access Group 和所需分发授权。确认最低 macOS、架构、磁盘空间和资源许可。现有账号候选使用开发标识和开发描述文件，已有用户的升级兼容需单独验证。[本机账号签名条件](../../../yijie-desktop/docs/personal-login-local.md) · [Apple 官网分发说明](https://developer.apple.com/macos/distribution/)
2. 在干净的 macOS 构建环境执行正式 release 构建，装入固定版本和架构匹配的 Host、Runtime、必要 worker、技能、专家、文档工具和字体。随包或通过单独签名的资源包交付约定能力。移走对源码兄弟目录、开发机钥匙串、手工配置、Docker 和包管理器的依赖。将生产 API/issuer、更新公钥等公开配置写入发行构建。
3. 使用 **Developer ID Application**、Hardened Runtime、可信时间戳和匹配 entitlement 对新构建的嵌套组件及 App 从内到外签名，再制作 DMG、向 Apple 公证、装订公证票据，保存公证结果及 SHA-256。对网站最终下载的同一文件做 Gatekeeper 首开验证。构建机采用受控 macOS CI 即可。[Apple 公证流程](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) · [Tauri macOS 签名](https://v2.tauri.app/distribute/sign/macos/)
4. 接入并测试 Tauri 更新器。在 App 内固定更新公钥和 HTTPS 更新地址，生产流水线保管独立的更新私钥。macOS 更新归档及其签名和官网下载 DMG 是不同制品。先上传全部版本化文件，再发布含版本、架构、下载 URL 和签名的更新清单。正式更新前实测从上一受支持版本升级，确认登录、钥匙串、历史和 sidecar 仍可用。[Tauri 更新器](https://v2.tauri.app/plugin/updater/)
5. 将官网现有下载按钮接到对应版本的 DMG，显示系统要求、版本、发布日期、安装步骤、隐私条款、更新说明和支持入口。生产后端就绪且灰度验收通过后开放。用户的操作应当只有 **下载 DMG → 拖入“应用程序” → 打开易界 AI → 短信登录 → 开始任务**。

## 八　公网验收与开放流量

先准备一台从未装过易界、没有开发工具或项目证书的受支持 Mac，使用普通用户权限连接独立外网。准备两个获准的独立测试账号、一个可控费用的真实任务、旧版升级样本和明确的短信与模型预算。开发者电脑关机或正常退出全部本地易界服务后再做核心验证。

| 验收项 | 通过条件 |
| --- | --- |
| 下载、首开和重开 | 官网下载的 DMG 能由默认 Gatekeeper 放行。用户能双击打开，应用能自行启动受管组件。没有手动装运行时、导入 CA、输入供应商 Key 或启动数据库的步骤。 |
| 登录与开户 | 新号收到短信，系统浏览器返回发起登录的 App，建立个人空间。按已批准的运营规则只发一次开户奖励。退出重登、重新启动和同号另一台设备登录均回到正确空间。 |
| 核心任务和费用 | 一次真实文本任务有增量输出和终态，云端有对应的供应商请求、用量及唯一扣费记录。取消、网络正常重连和重复查询保留已知状态，余额和供应商记录能对上。 |
| 数据与权限 | 两个账号分别以正常入口使用，看到各自数据。账号切换、退出和撤权后，旧空间从界面及后续正常操作中退出。原电脑能重开本机历史，新设备按约定呈现云端内容和本机空态。 |
| 所有对外承诺的功能 | 每项选一个用户能判断的真实结果，例如授权店铺后读本店数据、工作流保存并运行、文档可重新打开、图片或视频可下载、检索有来源、本机计划按说明执行。演示数据始终标明。 |
| 更新、备份和回退 | 旧包能验证签名并升级。将云备份恢复到隔离实例，核对身份、租户、余额、最后几笔流水和工作流引用，记录恢复时间。通过正常分批发布演练应用回退，兼容新数据。 |
| 运行和支持 | 记录登录率、API 错误与延迟、模型首段耗时及完成率、费用异常和安装/更新失败。按预计峰值模拟正常并发使用，观察流式连接、RDS 连接池和供应商限额。验证告警送达，客服可用请求号定位问题。抽查日志和崩溃报告，确保凭据、验证码、完整手机号、对话正文及商户敏感数据均受保护。 |

先给内部账号，再给一组外部受邀用户，按实测结果扩大。出现跨账号数据、账务无法对平、安装后普遍无法登录或任务普遍失败时立即暂停扩大，按需关闭该能力或暂停新收费任务。恢复流量前核对在途请求和账务。服务端回退到兼容镜像，数据库优先前向修复。需要时间点恢复时先还原到新实例再核对。桌面已升级的用户通过更高版本号的修复包恢复，保留可读取新数据库的版本。[RDS 恢复步骤](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/restore-data-of-an-apsaradb-rds-for-postgresql-instance) · [SAE 灰度发布](https://help.aliyun.com/zh/sae/perform-a-canary-release-for-an-application)

验收记录应包含制品版本、环境、操作、观察到的结果和脱敏凭证。按项目要求使用正常退出、分批切换、隔离恢复等非破坏性操作。若历史用例依赖故障强杀、篡改制品、破坏权限或攻击注入，将“未执行的项目、原因及影响”记入记录，仅报告实际覆盖的正常场景。

## 九　预算与上线后的值守

- **固定或持续成本**按选定地域估算 SAE 常驻计算、RDS 高可用与备份、ALB、NAT/EIP、镜像仓库、凭据服务、监控日志、域名和 Apple 开发者会员。预发也应单独计入。选用持久化工作流扩展方案时，再计入 MySQL、Redis 和工作流对象存储费用。[阿里云价格计算器](https://www.aliyun.com/price/product)
- **用量成本**按短信条数、模型输入和输出 token、图片张数、视频时长、检索次数、第三方 API、日志写入量、下载流量计。举例，100 个日活用户、每人每天 5 个任务、30 天约为 15,000 个任务。乘以实测的平均每任务成本，即可估算任务费用。下载流量用安装包和更新包大小分别乘以下载次数估算。产品积分和供应商人民币账单分开核算。
- **费用上限在服务端执行。** 给短信、文本和媒体分别设日/月预算、账号配额、并发上限及余额不足时的提示。设置异常增长告警，验证达到内部预算时能停止新付费请求并查询已有任务。每天对比供应商与积分账本，定期复核赠额和退款。
- **恢复目标要实测。** 按可接受的最长数据缺口和停机时长设定 RPO、RTO。例如先以数据缺口不超过 15 分钟、核心服务 2 小时内恢复作为演练目标，再根据实测调整。每次大版本升级前验证一次恢复，定期核对数据库备份、证书、签名密钥、模型合同、短信余额、云账单和紧急联系人。

**现在可以并行开始**官网静态站迁移预演、香港登录预发的三个运行实例及数据层准备，以及正式 Mac 包的身份/签名改造。待设备注册与登录链路通过另一台 Mac 验收后，按模型清单验证 Kimi、MiniMax、图像和视频，再按范围开放工作流和网页检索。[逐项工程待办](mac-cloud-implementation-checklist.md)
