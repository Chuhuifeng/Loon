# Loon 分流规则

个人 Loon 分流规则的唯一来源。所有分流都放在本仓库，不依赖第三方订阅。
仓库只存放**分流规则**，不包含节点订阅链接、UUID、MITM 证书等任何敏感信息。

## 设计原则

按「国内直连 / 国外代理」两条主线拆分，再对三类特殊流量单独指定出口：

| 类别 | 出口 | 说明 |
|---|---|---|
| 局域网、保留地址 | `DIRECT` | 内网、回环、组播、Apple 定位校验 |
| 系统服务、国内 AI | `DIRECT` | iCloud 推送、Outlook 邮件、豆包 / DeepSeek |
| 流媒体 | `流媒体` | 港 / 台 / 新 / 日 出口，便于解锁 |
| 海外 AI | `AI-海外` | 美 / 日 / 新 出口，刻意排除港台降低风控 |
| Telegram | `电报` | 港 / 新 / 日 出口 |
| 国内流量 | `DIRECT` | 11 万条国内域名 + `GEOIP,CN` 兜底 |
| 其余境外流量 | `境外代理` | 六地区 url-test，自动选延迟最低 |

规则按文件顺序匹配，因此订阅顺序必须是：**私有地址 → 系统服务 → 流媒体 → 海外 AI → 电报 → 国内直连 → 国外通用 → FINAL**。
国内直连排在流媒体 / AI / 电报之后，避免国内域名表抢占境外服务。

## 目录

```
rules/
├── private.lsr        局域网 / 保留地址 / Apple 定位校验（反模拟定位漂移）
├── local-direct.lsr   iCloud 推送、Outlook 邮件、国内大模型直连
├── streaming.lsr      YouTube / Netflix / Disney+ / Spotify / TikTok
├── ai-overseas.lsr    OpenAI / Claude / Gemini
├── telegram.lsr       Telegram
├── cn.lsr             国内域名全量 + GEOIP,CN 兜底
└── global.lsr         国外常用服务
```

每个文件内部已逐行写好策略，订阅时**不要**再加 `policy=` 参数，否则会覆盖全部规则。

## 在 Loon 中订阅

`[Remote Rule]` 段按以下顺序添加（顺序即优先级）：

```
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/private.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/local-direct.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/streaming.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ai-overseas.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/telegram.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/cn.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/global.lsr, enabled=true
```

用 jsDelivr 而不是 `raw.githubusercontent.com`：后者在国内网络下经常返回 503（实测），
jsDelivr 走 CDN 可稳定拉取。jsDelivr 有缓存，更新后若未刷新可加 `?v=时间戳` 强制穿透。

## 需要的策略组

订阅前配置里需存在同名策略组：

```
香港 = url-test,香港节点,interval = 120,tolerance = 50
台湾 = url-test,台湾节点,interval = 120,tolerance = 50
日本 = url-test,日本节点,interval = 120,tolerance = 50
韩国 = url-test,韩国节点,interval = 120,tolerance = 50
新加坡 = url-test,新国节点,interval = 120,tolerance = 20
美国 = url-test,美国节点,interval = 120,tolerance = 50
境外代理 = url-test,香港,台湾,日本,韩国,新加坡,美国,interval = 120,tolerance = 50
流媒体 = url-test,香港,台湾,新加坡,日本,interval = 120,tolerance = 50
AI-海外 = url-test,美国,日本,新加坡,interval = 120,tolerance = 50
电报 = url-test,香港,新加坡,日本,interval = 120,tolerance = 50
```

`[Rule]` 段只需要一行：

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

地区节点过滤器（`[Remote Filter]`）按节点名匹配，不在本仓库范围内。

## 数据来源

`streaming.lsr`、`ai-overseas.lsr`、`telegram.lsr`、`global.lsr`、`cn.lsr` 的域名与 IP 段
来自 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)，
合并去重后逐行固化为本仓库自有格式，因此不再需要订阅第三方。

`private.lsr` 的局域网段同样来自该项目，并补充了保留地址与 Apple 定位校验拦截：

Apple 的 `gs-loc.apple.com` 会在联网时校验真实位置，长距离虚拟定位会被拉回，
拦截后不影响 Apple 地图正常使用。

## 维护

改规则 = 改这里 → 提交 → Loon 自动拉取更新。

同步上游黑名单时重新生成文件：

```bash
# 下载上游 → 追加策略 → 覆盖 rules/
python3 tools/build.py
```

新增规则前先确认：该域名在国内直连是否可用、是否有地区解锁需求、是否属于系统级长连接服务。
