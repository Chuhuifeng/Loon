# Loon 分流规则

个人 Loon 分流规则维护仓库。只存放**分流规则**，不包含节点订阅链接、UUID、MITM 证书等任何敏感信息。

## 设计原则

分流按四类归属，每类一个明确策略组，不把规则一股脑丢给兜底：

| 类别 | 策略组 | 目标 |
|---|---|---|
| 直连 | `DIRECT` | 国内应用、Apple/Microsoft 系统服务、国内 AI |
| 主代理 | `兜底后备策略` | 未分类的境外流量，url-test 自动选延迟最低地区 |
| 流媒体 | `流媒体` | YouTube / TikTok / Spotify，url-test(香港, 台湾, 新国) |
| 海外 AI | `AI-海外` | OpenAI / Anthropic / Gemini，url-test(美国, 日本, 新国) |

`AI-海外` 刻意排除香港和台湾出口，降低风控概率。

## 目录

```
rules/
├── apple-direct.lsr    Apple 推送 / iCloud / Apple Music API 直连
├── ms-direct.lsr       Outlook / Hotmail / Live 直连
├── ai-overseas.lsr     海外 AI 服务 → AI-海外
└── ai-cn.lsr           国内 AI（豆包 / 元宝）→ DIRECT
```

## 在 Loon 中订阅

在配置文件的 `[Remote Rule]` 段加入：

```
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/apple-direct.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ms-direct.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ai-overseas.lsr, enabled=true
https://cdn.jsdelivr.net/gh/Chuhuifeng/Loon@main/rules/ai-cn.lsr, enabled=true
```

> 用 jsDelivr 而不是 `raw.githubusercontent.com`：后者在国内网络下经常返回 503（实测），
> jsDelivr 走 CDN 可稳定拉取。jsDelivr 有缓存，更新后若未刷新可加 `?v=时间戳` 强制穿透。

不要加 `policy=` 参数——每个文件内部已逐行指定策略，加了会覆盖全部规则。

## 策略组定义

订阅规则前，配置里需先存在同名策略组：

```
流媒体   = url-test,香港节点,台湾节点,新国节点,interval = 60,tolerance = 50
AI-海外  = url-test,美国节点,日本节点,新国节点,interval = 60,tolerance = 50
兜底后备策略 = url-test,香港自动策略,台湾自动策略,日本自动策略,韩国自动策略,新国自动策略,美国自动策略,interval = 60,tolerance = 50
```

## 这些规则解决的实际问题

均来自真实请求记录（Loon MCP 采集），不是凭经验猜的：

| 现象 | 证据 | 处理 |
|---|---|---|
| Apple 推送变慢 | `gateway.icloud.com` 经香港 60.9s | 移入 `apple-direct.lsr` |
| Outlook 收信慢 | `m.hotmail.com` 经香港 125.6s，17 次被 QUIC 阻断 | 移入 `ms-direct.lsr` |
| 境外站点失败 | `api.ipify.org` 命中 `IP-CIDR,172.64.0.0/13,DIRECT` 后 failed | Cloudflare 订阅策略由 DIRECT 改为代理 |
| 国内 AI 绕路 | 豆包 / 元宝无解锁需求却被兜底策略覆盖 | 移入 `ai-cn.lsr` |

## 维护

改规则 = 改这里 → 提交 → Loon 自动拉取更新。

新增规则前先确认：该域名在国内直连是否可用、是否有地区解锁需求、是否属于系统级长连接服务。
