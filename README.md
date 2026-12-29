# Loon 分流规则

个人 Loon 分流规则的唯一来源。所有分流都放在本仓库，不依赖第三方订阅。
仓库只存放**分流规则**，不包含节点订阅链接、UUID、MITM 证书等任何敏感信息。

## 分流分类

一条主线：**国内直连、国外代理**；再用单独的策略组处理有特殊需求的流量。

| 分类 | 订阅 tag | 出口 | 说明 |
|---|---|---|---|
| 反定位拦截 | `反定位拦截` | `REJECT` | 拦截 `gs-loc`，避免虚拟定位被拉回 |
| Apple 全系 | `Apple直连` | `DIRECT` | 所有 Apple 域名集中在此 |
| 局域网 / 保留地址 | `局域网与保留地址` | `DIRECT` | 内网、回环、组播、mDNS `.local` 等 |
| 微软邮件 | `微软邮件` | `DIRECT` | Outlook / Hotmail / Live + Microsoft 登录与账户 |
| 国内 AI | `国内AI` | `DIRECT` | 豆包 / DeepSeek / 智谱 / Kimi |
| 流媒体 | `流媒体` | `流媒体` | YouTube / Netflix / Disney+ / Spotify / TikTok |
| 海外 AI | `AI-海外` | `AI-海外` | OpenAI / Claude / Gemini / xAI / Perplexity / Copilot / Cursor 等 |
| Telegram | `电报` | `电报` | Telegram |
| 国内流量 | `国内直连` | `DIRECT` | 11 万条国内域名 + `GEOIP,CN` 兜底 |
| 其余境外流量 | `国外通用` | `境外代理` | 未匹配到的境外流量走 FINAL |

订阅顺序即优先级：
**反定位拦截 → Apple直连 → 局域网与保留地址 → 微软邮件 → 国内AI → 流媒体 → AI-海外 → 电报 → 国内直连 → 国外通用**。

说明：反定位拦截必须在 Apple 直连之前（`gs-loc.apple.com` 要先被 REJECT）；
国内直连排在流媒体 / AI / 电报之后，避免国内域名表抢占境外服务。

## 目录

```
rules/
├── reject.lsr         反模拟定位漂移（gs-loc 拦截，2 条）
├── apple.lsr          Apple 全系域名直连（12 条）
├── private.lsr        局域网 / 保留地址（147 条）
├── ms.lsr             微软邮件与账户登录直连（11 条）
├── ai-cn-direct.lsr          国内 AI 直连（6 条）
├── streaming.lsr      流媒体（1584 条）
├── ai-overseas.lsr    海外 AI（53 条）
├── telegram.lsr       Telegram（40 条）
├── cn.lsr             国内域名全量 + 手工补充 + GEOIP,CN（110428 条）
└── global.lsr         国外常用服务（200 条）

icons/                 策略组图标（108×108，Orz-3 Color 集）
tools/build.py         从上游重新生成 rules/
```

## 在 Loon 中订阅

`[Remote Rule]` 段按以下顺序添加（顺序即优先级）：

```
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/reject.lsr, policy=REJECT, tag=反定位拦截, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/apple.lsr, policy=DIRECT, tag=Apple直连, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/private.lsr, policy=DIRECT, tag=局域网与保留地址, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ms.lsr, policy=DIRECT, tag=微软邮件, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ai-cn-direct.lsr, policy=DIRECT, tag=国内AI, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/streaming.lsr, policy=流媒体, tag=流媒体, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ai-overseas.lsr, policy=AI-海外, tag=AI-海外, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/telegram.lsr, policy=电报, tag=电报, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/cn.lsr, policy=DIRECT, tag=国内直连, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/global.lsr, policy=境外代理, tag=国外通用, enabled=true
```

用 jsDelivr 而不是 `raw.githubusercontent.com`：后者在国内网络下经常返回 503（实测）。

### 两个必须知道的坑

1. **订阅的 `policy=` 参数会覆盖 .lsr 行内策略。** 所以含 `REJECT` 的规则必须单独成一个文件按 `policy=REJECT` 订阅，
   混在 `policy=DIRECT` 的文件里会被覆盖成直连。
2. **jsDelivr 对已被删除又重建的同名文件会返回旧缓存**，`@main` 分支别名尤其明显。
   内容改不动时，换一个新文件名，不要复用旧文件名。

## 策略组

一共 5 个组，一一对应，没有中间层：

```
境外代理 = fallback,香港节点,台湾节点,新国节点,日本节点,韩国节点,美国节点,interval = 120
流媒体 = url-test,香港节点,台湾节点,新国节点,日本节点,interval = 120,tolerance = 20
AI-海外 = url-test,美国节点,日本节点,新国节点,interval = 120,tolerance = 50
电报 = url-test,香港节点,新国节点,日本节点,interval = 120,tolerance = 50
兜底后备策略 = select,境外代理,DIRECT
```

| 策略组 | 作用 |
|---|---|
| `境外代理` | 主力代理，fallback：香港优先，不通依次台湾 → 新加坡 → 日本 → 韩国 → 美国 |
| `流媒体` | 流媒体出口，在港 / 台 / 新 / 日节点中自动选最优 |
| `AI-海外` | 海外 AI 出口，只用美 / 日 / 新，规避港台风控 |
| `电报` | Telegram 出口，港 / 新 / 日 |
| `兜底后备策略` | 仅给插件用（BoxJs / Sub-Store / Script-Hub / DNS防泄露），默认选 `境外代理`，不要删 |

要点：
- 各组的成员**直接写节点过滤器**（`香港节点` 等），不经过"地区策略组"中间层，
  少 6 个组、界面上一眼能看明白。
- `境外代理` 用 **fallback** 而不是 url-test：fallback 按顺序取第一个可用地区，
  url-test 会因为 tolerance 抖动漂到别的地区；且 fallback 不认"策略组"作为成员，
  所以必须直接挂节点过滤器。
- `兜底后备策略` 这个组名是历史遗留，几个插件的配置行里写死了这个名字，删掉会让它们的规则退化成 DIRECT。

## 必须放在本地 [Rule] 的例外

只有一条：

```
DOMAIN-SUFFIX,jsdelivr.net,DIRECT
```

BoxJs 插件内置了 `DOMAIN-SUFFIX,cdn.jsdelivr.net` 指向策略组的规则，**插件规则优先级高于订阅规则**，
导致 Loon 拉取本仓库订阅（也在 jsdelivr 上）时绕到代理，实测单次 30 秒以上。
本地 `[Rule]` 优先级最高，可以压住插件规则，因此这条只能放在本地。

本地 `[Rule]` 段其余内容只需要：

```
FINAL,境外代理
```

## 图标

策略组图标托管在本仓库 `icons/`，源自 [Orz-3/mini](https://github.com/Orz-3/mini) 的 Color 系列，
统一 108×108，风格一致。同样走 jsDelivr：

```
img-url = https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/icons/global.png
```

| 文件 | 用于 |
|---|---|
| `global.png` | 境外代理 |
| `streaming.png` | 流媒体 |
| `ai.png` | AI-海外 |
| `telegram.png` | 电报 |
| `auto.png` | 兜底后备策略 |

## 数据来源

`streaming.lsr`、`ai-overseas.lsr`、`telegram.lsr`、`global.lsr`、`cn.lsr`、`private.lsr` 的域名与 IP 段
来自 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)，
合并去重后逐行固化为本仓库自有格式，因此不再需要订阅第三方。

## 维护

改规则 = 改这里 → 提交 → Loon 自动拉取更新。

同步上游黑名单时重新生成文件（下载失败会回退 `.cache/` 里已有的缓存）：

```bash
python3 tools/build.py
```

新增规则前先确认：该域名在国内直连是否可用、是否有地区解锁需求、是否属于系统级长连接服务。