# Loon 分流规则

个人 Loon 分流规则的唯一来源。所有分流都放在本仓库，不依赖第三方订阅。
仓库只存放**分流规则**，不包含节点订阅链接、UUID、MITM 证书等任何敏感信息。

## 设计原则

按「国内直连 / 国外代理」两条主线拆分，再对三类特殊流量单独指定出口：

| 类别 | 出口 | 说明 |
|---|---|---|
| Apple 定位校验 | `REJECT` | 拦截 `gs-loc`，避免虚拟定位被拉回 |
| Apple 全系（集中管理） | `DIRECT` | 全部 Apple 规则集中在 `apple.lsr`，走代理反而更慢 |
| 系统服务、国内 AI | `DIRECT` | Outlook 邮件、国内大模型 |
| 流媒体 | `流媒体` | 港 / 台 / 新 / 日 出口，便于解锁 |
| 海外 AI | `AI-海外` | 美 / 日 / 新 出口，刻意排除港台降低风控 |
| Telegram | `电报` | 港 / 新 / 日 出口 |
| 国内流量 | `DIRECT` | 11 万条国内域名 + `GEOIP,CN` 兜底 |
| 其余境外流量 | `境外代理` | fallback，香港优先，不通再台湾 / 新加坡 |

规则按订阅顺序匹配，因此顺序必须是：
**反定位拦截 → Apple 直连 → 局域网 → 系统服务 → 流媒体 → 海外 AI → 电报 → 国内直连 → 国外通用**。
国内直连排在流媒体 / AI / 电报之后，避免国内域名表抢占境外服务。

## 目录

```
rules/
├── reject.lsr         反模拟定位漂移（gs-loc 拦截）
├── apple.lsr          Apple 全系域名直连（所有 Apple 规则集中于此）
├── private.lsr        局域网 / 保留地址
├── local-direct.lsr   Outlook 邮件、国内大模型
├── streaming.lsr      YouTube / Netflix / Disney+ / Spotify / TikTok
├── ai-overseas.lsr    OpenAI / Claude / Gemini
├── telegram.lsr       Telegram
├── cn.lsr             国内域名全量 + GEOIP,CN 兜底
└── global.lsr         国外常用服务

icons/                 策略组图标（108×108，Orz-3 Color 集）
tools/build.py         从上游重新生成 rules/
```

## 在 Loon 中订阅

`[Remote Rule]` 段按以下顺序添加（顺序即优先级）：

```
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/reject.lsr, policy=REJECT, tag=反定位拦截, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/apple.lsr, policy=DIRECT, tag=Apple直连, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/private.lsr, policy=DIRECT, tag=局域网与保留地址, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/local-direct.lsr, policy=DIRECT, tag=系统与国内AI直连, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/streaming.lsr, policy=流媒体, tag=流媒体, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ai-overseas.lsr, policy=AI-海外, tag=海外AI, enabled=true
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

## 需要的策略组

```
香港 = url-test,香港节点,interval = 120,tolerance = 50
台湾 = url-test,台湾节点,interval = 120,tolerance = 50
日本 = url-test,日本节点,interval = 120,tolerance = 50
韩国 = url-test,韩国节点,interval = 120,tolerance = 50
新加坡 = url-test,新国节点,interval = 120,tolerance = 20
美国 = url-test,美国节点,interval = 120,tolerance = 50
境外代理 = fallback,香港节点,台湾节点,新国节点,日本节点,韩国节点,美国节点,interval = 120
流媒体 = url-test,香港,台湾,新加坡,日本,interval = 120,tolerance = 20
AI-海外 = url-test,美国,日本,新加坡,interval = 120,tolerance = 50
电报 = url-test,香港,新加坡,日本,interval = 120,tolerance = 50
```

`境外代理` 用 **fallback 直接挂节点过滤器**，而不是挂地区策略组：
fallback 的健康检查不认「策略组」作为成员，会一路跳过香港选到新加坡。
挂节点过滤器后才会按「香港 → 台湾 → 新加坡 → …」的顺序真正生效。

`流媒体` 保留 url-test：需要在港台新日之间自动挑解锁效果最好的出口。

## 必须放在本地 [Rule] 的例外

两条，因为无法用订阅实现：

```
DOMAIN-SUFFIX,jsdelivr.net,DIRECT
DOMAIN-SUFFIX,snssdk.com,DIRECT
```

**jsdelivr.net**：BoxJs 插件内置了 `DOMAIN-SUFFIX,cdn.jsdelivr.net` 指向策略组的规则，
**插件规则优先级高于订阅规则**，导致 Loon 拉取本仓库订阅时绕到代理，实测单次 30 秒以上。
本地 `[Rule]` 优先级最高，可以压住插件规则，因此这条只能放在本地。

**snssdk.com**：上游 TikTok 列表把它标成流媒体，但它是抖音 / 今日头条的国内接口域名，
流媒体订阅排在 国内直连 之前会抢先命中，实测走代理单次 120–460 秒。
本仓库已从 `streaming.lsr` 剔除并放进 `cn-extra.lsr`，重新订阅前先在本地加这条立即生效。

本地 `[Rule]` 段其余内容只需要：

```
FINAL,境外代理
```

## 图标

策略组图标托管在本仓库 `icons/`，源自 [Orz-3/mini](https://github.com/Orz-3/mini) 的 Color 系列，
统一 108×108，风格一致。同样走 jsDelivr：

```
img-url = https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/icons/hk.png
```

| 文件 | 用于 |
|---|---|
| `hk.png` `tw.png` `jp.png` `kr.png` `sg.png` `us.png` | 六个地区策略 |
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

同步上游黑名单时重新生成文件：

```bash
python3 tools/build.py
```

新增规则前先确认：该域名在国内直连是否可用、是否有地区解锁需求、是否属于系统级长连接服务。
