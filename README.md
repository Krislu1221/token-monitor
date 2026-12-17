# Token Monitor · AI 订阅额度监控

> 一个只跑在**本机**的轻量监控：把你在各家 AI 平台的**余额 / 套餐额度 / 套餐用量**汇总到
> 一个网页面板 + macOS 顶部菜单栏。零第三方依赖（数据服务仅用 Python 标准库），不上传任何数据。

**支持 11 家平台**：DeepSeek · 智谱 GLM · 火山方舟（Agent Plan + Coding Plan）· 阿里云百炼 · MiniMax（M Plan）· 小米 MiMo（Token Plan）· 腾讯云 TokenHub · OpenRouter · Nous Research · 两江智算 · Antigravity（手动查看）

<p align="center">
  <img width="76%" alt="网页面板" src="docs/panel.png">
  <img width="22%" alt="菜单栏" src="docs/menubar.png">
</p>

<p align="center"><sub><b>左：</b>网页面板（卡片 + 趋势线）　<b>右：</b>macOS 菜单栏下拉（顶部图标常驻，不占 Dock）</sub></p>

> 截图说明：<b>智谱</b>卡片展示的是登录态过期时的样子 —— 会明确写出原因和修复命令，不会静默失败；<b>MiniMax</b> 余额同理（M Plan 配额仍正常显示）。

---

## 能监控什么

| 平台 | 监控内容 | 认证方式 |
|---|---|---|
| **DeepSeek** | 账户余额（充值 / 赠金） | API Key |
| **智谱 GLM** | 余额、累计充值与消费；Coding Plan 的 5h / 周用量 | API Key + 控制台登录态 |
| **火山方舟**（已暂停监控） | ~~**Agent Plan** 与 **Coding Plan** 两套套餐的 5h / 周 / 月用量与重置时间；**按量付费账户余额**~~ | 已在 `config.json` 的 `disabled_providers` 里禁用（AP 监控已拿掉）：不再请求接口、面板/菜单栏/`t` 均不显示。代码与 `.creds/volc.env` 凭据保留，从 `disabled_providers` 移除后即可恢复。原实现：套餐 AK/SK 直查 OpenAPI（无权限时回落 `arkcli` SSO）；余额 Billing OpenAPI `QueryBalanceAcct` |
| **阿里云百炼** | 账户余额 | 只读 RAM 子账号 AK/SK |
| **MiniMax** | **M Plan** 的 5h / 周用量；按量余额 | API Key（额度）/ 控制台登录态（余额） |
| **小米 MiMo** | **Token Plan** 套餐用量（含本月）、余额、套餐周期 | 控制台登录态 + 请求签名 |

| **腾讯云 TokenHub** | **通用 + Hy Token Plan 双套餐额度** + **腾讯云账户余额**（现金 / 信用额度） | SecretId/SecretKey 调管控面 API：套餐 `DescribeTokenPlanPersonalPackage` 分别查 `ProductType=personal`（通用）与 `personal-hunyuan`（Hy），两者共用同一个 API Key；余额 `billing DescribeAccountBalance`（建议只读策略 `QcloudTokenHubReadOnlyAccess`） |
每种指标的展示形态：
| **OpenRouter** | **账户余额（USD）** + Key 每日限额与日/周/月用量 | Bearer API key：`/api/v1/credits`（总额度与累计用量相减得余额）、`/api/v1/key`（限额、剩余、重置时间）。按模型/按天明细需 management key，普通 key 会 403 |
| **Nous Research** | **Portal Credits（USD）**：充值余额 / 订阅月额度 / 付费访问状态 | 读 `~/.hermes/auth.json` 里的 Nous OAuth token → `GET /api/oauth/account`（未文档化接口）+ `/api/billing/state`。**`sk-nous-` 静态 API key 只能推理、查不到余额**；token 临期时自动调用 `hermes auth refresh nous` 续期 |
| **Antigravity**（Google） | Gemini / Claude 双池的 5h 与周额度 | **仿 ClaudeBar 的 App 模式**：找本机 `language_server` 进程命令行里的 `--csrf_token`，POST 到 `127.0.0.1:<port>/exa.language_server_pb.LanguageServerService/RetrieveUserQuotaSummary`（回退 `GetUserStatus`、`GetCommandModelConfigs`），自签证书仅在 loopback 放行。取不到时回退官方 `agy usage --json`。**不读 OAuth 凭证**——Cloud 模式（读 Keychain 打 Google 云端点）违反 Google ToS，有意不实现 |

| **两江智算 AI 中枢** | 账户余额（CNY） | 门户登录态（不是模型 Key）。token 藏在 `sessionStorage['ljzs.session']`，用 `liangjiang_login.py` 登录后落盘；经 `/api/knowledge/model-gateway/me/bills/page` 取最新 `balanceAfter` |
- **网页面板** `http://127.0.0.1:8317` — 卡片式汇总、近期趋势线（sparkline）、跳转各平台控制台、本地"备忘余额"手填
- **菜单栏** — 顶部常驻图标（不占 Dock），下拉逐行显示各平台关键数字：

  ```
  DeepSeek: ¥38.09
  智谱: 登录态失效
  火山AP: 5h 0.0% w 0.0% m 0.0%
  火山CP: 5h 42% w 22% m 37%
  火山余额: ¥19.87
  千问: ¥7.75
  MiniMax M: 5h 0.0% w 15%
  MiMo: ¥0.00
  MiMo TP: 79% 月 79%
  ```
- **JSON API** — `/api/status`、`/api/poll`、`/api/history`，方便接自己的脚本/桌面组件
- **按 Agent 拆分** — `/agents`：把本机每个 agent 在各模型上的调用量与 token 列出来（点某一行还能只看那个模型）

## 快速开始

```bash
git clone https://github.com/Krislu1221/token-monitor.git ~/model-monitor
cd ~/model-monitor

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

cp config.example.json config.json   # 填入你自己的密钥（该文件已被 .gitignore 排除）
./scripts/install.sh                 # 安装开机自启（数据服务 + 菜单栏）
```

打开 <http://127.0.0.1:8317> 看面板；菜单栏出现图标后，下拉即可看各平台数字。

只想先看网页面板（不装服务、不要菜单栏）：

```bash
./scripts/install.sh --panel         # 前台跑，Ctrl-C 结束
```

停止 / 查看状态：

```bash
./scripts/install.sh unload
./scripts/install.sh status
```

## 配置

密钥支持三种来源，**优先级从高到低**：

1. **环境变量**（见 `.env.example`）
2. **`config.json`**（推荐；`config.example.json` 复制后填写）
3. **`.creds/*.env`**（各平台登录/签名状态文件，自动管理）

```json
{
  "deepseek": "sk-...",
  "zhipu": "...",
  "volc_agent_plan": "ark-...",
  "volc_ak": "AKLT...",
  "volc_sk": "...",
  "minimax": "sk-cp-...",
  "qwen": "sk-...",
  "aliyun_ak": "LTAI...",
  "aliyun_sk": "..."
}
```

> 只填你有的平台即可；缺哪个就在面板上显示"待配置"，不影响其它平台。

也可以用 `TOKEN_MONITOR_CONFIG=/path/to/my.json` 指定配置文件位置。

**只关某一路（如余额）而保留套餐**：`disabled_balances` 里的平台只停余额取数，套餐额度照常监控。

**腾讯通用 / Hy 双套餐**：`config.json` 的 `tencent_show` 控制展示哪一路——`"both"`（默认，两路都显示）、`"general"`（只看通用 Token Plan）、`"hy"`（只看 Hy Token Plan）。数据始终两路都采集，切换只影响展示，改完重启服务即可。旧开关 `tencent_show_hy_only: true` 等价于 `tencent_show: "hy"`。

```json
{ "disabled_balances": ["minimax", "mimo"] }
```

火山方舟默认显示 Agent Plan + Coding Plan + 按量余额三路。想暂时只看 Agent Plan：

```json
{ "disabled_balances": ["volc"], "volc_show_cp": false }
```

配置只是开关，凭据和历史数据都保留；改完下一轮轮询生效，删掉这两项即恢复。

腾讯云凭据可放 `.creds/tencent.env`（推荐，权限 600）或 `config.json`：

```
TENCENT_SECRET_ID=AKID...
TENCENT_SECRET_KEY=...
TENCENT_REGION=ap-guangzhou
```

**临时不看的平台**可以直接停掉（不再请求接口，面板与菜单栏都不显示，历史数据保留）：

```bash
.venv/bin/python providers.py list              # 看哪些启用了
.venv/bin/python providers.py disable zhipu qwen  # 停用
.venv/bin/python providers.py enable  zhipu     # 恢复
```

等价于在 `config.json` 里写 `"disabled_providers": ["zhipu"]`。

## 需要登录态的平台

部分平台的用量接口只对**控制台会话**开放（推理 Key 读不到），需要各自登录一次：

| 平台 | 命令 | 说明 |
|---|---|---|
| Nous Research | `hermes portal login` | 登录态存在 `~/.hermes/auth.json`（不是本项目的 `.creds/`）；token 临期自动 `hermes auth refresh nous` |
| 小米 MiMo | `.venv/bin/python mimo_login.py` | 弹独立 Chrome 登录一次；之后 `--auto` 可无头续期 |
| 智谱 GLM | `.venv/bin/python zhipu_login.py` | 扫码登录 |
| MiniMax（余额） | `.venv/bin/python minimax_login.py` | 弹独立 Chrome 登录 |

登录态保存在 `.creds/`（权限 600，**已在 .gitignore 中排除**）。会话过期时对应行会显示"需重登"，重跑一次登录脚本即可。

> 登录辅助脚本用 Playwright + 本机 Chrome（`channel="chrome"`），需要先装 Chrome：
> `.venv/bin/playwright install`

### 小米 MiMo 的请求签名

MiMo 控制台 API 在 2026-11 起要求请求签名（只带 cookie 会返回 `403 SIGN_MISSING`）。本项目已实现：

1. `GET /api/v1/user/sign-key` 取按天轮换的 `signKey`；
2. 业务请求带 `X-Sign` / `X-Timestamp` / `X-Key-Epoch` / `X-Timezone`；
3. `canonical = METHOD\n完整路径\n排序后的query\nbodyHash\ntimestamp`，
   `X-Sign = HMAC-SHA256(canonical, signKey)`；
4. 签名失效时自动重取密钥重试一次，并用响应头 `x-server-time` 校准本机时钟偏差。

详见 `poller.py` 的 `_mimo_sign_key()` / `_mimo_signed_get()`。

### 火山引擎「按量付费」余额

火山有两套账：**套餐额度**（Agent Plan / Coding Plan）和**按量付费账户余额**，两者互不相干。

余额走 Billing OpenAPI（`billing.volcengineapi.com`，Action `QueryBalanceAcct`，Version `2022-01-01`），用同一个 AK/SK 签名，需要该子账号具备 `billing:QueryBalanceAcct` 权限（预置策略 `BillingCenterReadOnlyAccess` 即可）。返回可用余额、现金余额、信用额度、冻结金额与欠费。

没有权限时面板会明确显示「缺 billing 权限」，不影响套餐额度那两行。

### 火山：Agent Plan 可以单独用另一个账户

火山的三路取数各自独立，**换 Agent Plan 账户不需要动 Coding Plan 和按量付费余额**：

| 路 | 用哪套凭据 | 换账户命令 |
|---|---|---|
| Agent Plan 额度 | `volc_ap_ak` / `volc_ap_sk`（留空则回落共用） | `volc_account.py set-ap <AK> <SK>` |
| Coding Plan 额度 | `volc_ak` / `volc_sk` | `volc_account.py set-main <AK> <SK>` |
| 按量付费余额 | `volc_ak` / `volc_sk` | 同上 |

```bash
.venv/bin/python volc_account.py show      # 看当前是两个户口还是同一个
.venv/bin/python volc_account.py set-ap    AKLT新账号AK  SK新账号密钥  --key ark-新APKey
.venv/bin/python volc_account.py test      # 三路立刻实测
.venv/bin/python volc_account.py reset-ap  # 撤掉 AP 专用凭据，回落共用
```

切到独立账户后，面板的 Agent Plan 行会显示「独立账户」徽章 + AK 尾 4 位（如 `AK/SK …kMGM`），一眼能看出这块额度来自哪个账号。改完等下一轮轮询（≤5 分钟）或点「立即刷新」即可，不需要重启服务。


## 打包成 macOS App（可选）

```bash
cd packaging/build
./build-app.sh          # 组装 → ad-hoc 签名 → 安装到 /Applications/Token monitor.app
```

App 是个薄壳：双击 → 确保后台服务在跑 → 打开面板 → 自己退出。
**关掉 App 或面板页面，监控仍在后台运行**（由 launchd 托管）。

默认从 `~/model-monitor` 找程序；装到别处时设置 `TOKEN_MONITOR_DIR=/你的路径`。

> 从 Release 下载的 `.app` 是 **ad-hoc 签名（未公证）**，首次打开可能被 Gatekeeper 拦。
> 右键 → 打开，或执行：`xattr -dr com.apple.quarantine "/Applications/Token monitor.app"`

## 结构

```
poller.py          # 数据服务：采集各平台 + HTTP API + 每 5 分钟轮询（标准库）
menubar.py         # 菜单栏（rumps）
dashboard.html     # 网页面板（内嵌在 poller 里提供）
volc_usage_cli.py  # 火山套餐用量 CLI（也可被其它程序调用）
mimo_login.py      # 小米 MiMo 登录 / 自动续期
minimax_login.py   # MiniMax 登录
zhipu_login.py     # 智谱登录
scripts/install.sh # 安装器（生成 launchd plist）
packaging/         # macOS .app 打包
```

数据流：`poller.py` 每 5 分钟拉一次各平台 → 写 `status.json` + `history.json` → 面板与菜单栏读它。
全部在本机完成，**没有任何数据外发**。

## 安全说明

- HTTP 服务只绑定 `127.0.0.1:8317`（不对外网开放）
- 密钥、登录态、历史数据都在本地，且被 `.gitignore` 排除
- 仓库中不含任何真实密钥；`probe_*.py` 之类的一次性调试脚本未收录
- 平台接口属于**非公开接口**，随时可能变更；失效时面板会显示具体原因而不是静默失败

## 常见问题

**Q：菜单栏没有图标？**
`rumps` 没装或服务未启动：`.venv/bin/pip install rumps`，然后 `./scripts/install.sh`。

**Q：某个平台显示"查询失败"？**
面板卡片里会显示原始错误（HTTP 状态 / 平台返回 code）。常见原因：Key 失效、登录态过期、需要的权限没给（如火山 Coding Plan 需要 `ark:GetCodingPlanUsage`）。

**Q：会不会把我的 key 传到别处？**
不会。代码里没有任何上报逻辑，唯一的出站请求是去各平台官方接口取你自己的余额。

## License

MIT


## 腾讯云 TokenHub（TC3-HMAC-SHA256）

管控面域名 `tokenhub.tencentcloudapi.com`，签名是腾讯云 TC3 规范。**一个必踩的坑**：
派生签名密钥时，第一层 HMAC 的 key 是 `"TC3" + SecretKey`（不是裸 SecretKey），
漏掉这个前缀会一直返回 `AuthFailure.SignatureFailure`。

- 套餐额度：`DescribeTokenPlanPersonalPackage`（Version `2026-03-22`，必填 `ProductType=personal`）

### 单位说明

`TotalCredits` / `CycleCredits` 的单位是 **额度点（credit）**，不是人民币元。比如 780 表示每月可用 780 点，
面板里的「套餐额度 0/780」就是这个口径；账户余额 `¥8.59` 是另一个独立的钱袋子（Billing 接口）。

开通套餐后 `PackageStatus` 从 `UNPURCHASED` 变成 `ACTIVE`，监控会自动从「未购买」切到套餐用量视图，无需改代码。

- 账户余额：`billing DescribeAccountBalance`（Version `2018-07-09`，返回单位是**分**，面板已换算成元）

未购买套餐时接口返回 `UNPURCHASED`，面板会显示「未购买」并照常展示账户余额。


### 按 Agent 拆分（本机视角）

平台侧（火山 / 腾讯 / MiniMax）只能按 **API Key / 端点**统计，分不出是哪个 agent 在调。
想看「谁用了多少」，数据只能从各自的本地会话日志里算：

| Agent | 数据源 | 拆分粒度 |
|---|---|---|
| DSH | `~/.dsh/sessions/**/session.jsonl.zstd` | `request/header` 取模型，`assistant/chunk` 取 usage；`delegationDepth>0` 记为「DSH·子代理」 |
| Claude Code | `~/.claude/projects/**/*.jsonl` | `message.model` + `message.usage`；`subagents/` 单独算一个 agent |
| nanobot | `~/.nanobot/llm_usage.sqlite3` | provider × model × source（user / dream / cron） |

页面 `/agents`，接口 `/api/agents?days=7&model=`。默认近 7 天，可切换 1 / 7 / 30 / 90 天。


## OpenRouter

两个只读接口，都是用同一个 Bearer key：

- `GET /api/v1/credits` → `total_credits`、`total_usage`；**余额 = 总额度 − 累计用量**
- `GET /api/v1/key` → `limit` / `limit_remaining` / `limit_reset`、`usage_daily|weekly|monthly`、`effective_budget.resets_at`

> `/api/v1/activity`（按天/按模型明细）只对 **management key** 开放，普通 key 返回 403 ——
> 所以面板只显示余额与 Key 限额，不做模型级拆分。


## 两江智算（ljaicompute.com）

登录页有**图形认证**，脚本抓不到密码流程，只能弹窗让人登录：

```bash
.venv/bin/python liangjiang_login.py     # 弹独立 Chrome，登录后自动抓 sessionStorage 的 token
```

**为什么是 token 不是 cookie**：逆向它的前端发现 token 存在 `sessionStorage['ljzs.session']`（`Authorization: Bearer`），
cookie 里什么都没有。所以 Playwright 的 `storage_state()` 没用，必须直接在页面里读 sessionStorage。
登录态掉了会提示「需重登」，重跑上面命令即可。

> 两套账：账单接口返回的是**钱包余额**（现在 ¥199.96）；而推理接口之前报过 402「余额不足，请联系企业管理员」——
> 那是**订阅配额/企业分配额度**，与钱包不是一回事。面板显示的是钱包余额，并明确标注了这一点。


## 网络变化自愈（小火箭 / TUN 模式）

**症状**：开关 Shadowrocket 后，面板突然全平台报 `Connection refused`，重启服务才恢复。

**根因**：小火箭用 TUN 模式（`utun3`）+ fake-ip，所有域名解析成 `198.18.0.x`。
切换时虚拟网卡重建，但 Python 进程缓存了失效的 fake-ip / 连接，
直到进程重启才重新解析。应用自身看不到代理环境变量，所以 `NO_PROXY` 之类没用。

**自愈**：`com.shabian.model-monitor-heal` 每 5 分钟检查 `/api/status`，
若连续 2 次过半平台报网络错误（`Connection refused` / `URLError` / DNS 失败），
自动 `kickstart` 重启数据服务与菜单栏。日志见 `heal.log`，计数在 `/tmp/token-monitor-heal-state`。

想临时停掉：`launchctl bootout gui/$UID/com.shabian.model-monitor-heal`
