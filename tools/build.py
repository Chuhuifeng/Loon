#!/usr/bin/env python3
"""从 blackmatrix7/ios_rule_script 拉取规则，合并去重后生成本仓库的 .lsr。

用法：python3 tools/build.py
输出：rules/*.lsr（直接覆盖）
"""
import os
import re
import urllib.request

UPSTREAM = "https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Loon"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_DIR = os.path.join(ROOT, "rules")
CACHE = os.path.join(ROOT, ".cache")

SOURCES = {
    "Lan": "Lan/Lan.list",
    "ChinaMax": "ChinaMax/ChinaMax_Domain.list",
    "YouTube": "YouTube/YouTube.list",
    "Netflix": "Netflix/Netflix.list",
    "Disney": "Disney/Disney.list",
    "Spotify": "Spotify/Spotify.list",
    "TikTok": "TikTok/TikTok.list",
    "OpenAI": "OpenAI/OpenAI.list",
    "Claude": "Claude/Claude.list",
    "Gemini": "Gemini/Gemini.list",
    "Telegram": "Telegram/Telegram.list",
    "Global": "Global/Global.list",
}


def download():
    os.makedirs(CACHE, exist_ok=True)
    for name, path in SOURCES.items():
        dst = os.path.join(CACHE, name + ".list")
        try:
            with urllib.request.urlopen(f"{UPSTREAM}/{path}", timeout=60) as r:
                data = r.read()
            with open(dst, "wb") as f:
                f.write(data)
            print(f"下载 {name}.list（{data.count(chr(10).encode())} 行）")
        except Exception as e:
            if os.path.exists(dst):
                print(f"下载 {name}.list 失败（{type(e).__name__}），使用本地缓存")
            else:
                raise


def load(name):
    """返回去掉注释和空行的规则行。"""
    rows = []
    with open(os.path.join(CACHE, name + ".list"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                rows.append(line)
    return rows


def to_lsr(rows, policy):
    """给每条规则追加策略；已有 no-resolve 时插在策略之后。"""
    out = []
    for r in rows:
        parts = r.split(",")
        if parts[-1].strip().lower() == "no-resolve":
            out.append(",".join(parts[:-1]) + "," + policy + ",no-resolve")
        else:
            out.append(r + "," + policy)
    return out


def dedup(rows):
    seen = set()
    res = []
    for r in rows:
        parts = r.split(",")
        key = (parts[0].upper() + "," + parts[1].lower()) if len(parts) > 1 else r
        if key in seen:
            continue
        seen.add(key)
        res.append(r)
    return res


def write(fname, header, rows):
    os.makedirs(RULES_DIR, exist_ok=True)
    with open(os.path.join(RULES_DIR, fname), "w", encoding="utf-8") as f:
        f.write("\n".join(header) + "\n")
        f.write("\n".join(rows) + "\n")
    print(f"生成 {fname}：{len(rows)} 条")


def build():
    # 1. 局域网 / 保留地址
    private = [
        "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
        "IP-CIDR,127.0.0.0/8,DIRECT,no-resolve",
        "IP-CIDR,169.254.0.0/16,DIRECT,no-resolve",
        "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
        "IP-CIDR,224.0.0.0/4,DIRECT,no-resolve",
        "IP-CIDR,28.0.0.0/8,DIRECT,no-resolve",
        "IP-CIDR,198.18.0.0/15,DIRECT,no-resolve",
        "DOMAIN,wpad,DIRECT",
        "DOMAIN-SUFFIX,resolver.arpa,DIRECT",
        "DOMAIN-SUFFIX,local,DIRECT",
    ]
    write("private.lsr",
          ["# 局域网 / 保留地址",
           "# 来源：blackmatrix7 Lan.list + 手工补充",
           "# 订阅时 policy 参数会覆盖本文件策略，因此本文件只放 DIRECT 规则"],
          dedup(private + to_lsr(load("Lan"), "DIRECT")))

    # 1b. 反定位漂移（必须单独订阅，policy=REJECT）
    write("reject.lsr",
          ["# 反模拟定位漂移",
           "# Apple 联网时通过 gs-loc 校验真实位置，拦截后长距离虚拟定位不会被拉回，",
           "# 且不影响 Apple 地图正常使用。本文件订阅时须指定 policy=REJECT"],
          ["DOMAIN,gs-loc.apple.com,REJECT",
           "DOMAIN,gs-loc-cn.apple.com,REJECT"])

    # 2. 微软邮件与账户登录直连
    write("ms.lsr",
          ["# 微软邮件与账户登录直连（Outlook / Hotmail / Live / Microsoft 登录与账户）",
           "# 实测经代理反而慢，国内直连更稳",
           "# 登录/账户域名：login.microsoftonline.com、account.microsoft.com、msauth/msftauth CDN"],
          ["DOMAIN-SUFFIX,hotmail.com,DIRECT",
           "DOMAIN-SUFFIX,outlook.com,DIRECT",
           "DOMAIN,outlook.office365.com,DIRECT",
           "DOMAIN,outlook.office.com,DIRECT",
           "DOMAIN-SUFFIX,live.com,DIRECT",
           "DOMAIN-SUFFIX,microsoftonline.com,DIRECT",
           "DOMAIN,account.microsoft.com,DIRECT",
           "DOMAIN,login.microsoft.com,DIRECT",
           "DOMAIN,login.windows.net,DIRECT",
           "DOMAIN-SUFFIX,msauth.net,DIRECT",
           "DOMAIN-SUFFIX,msftauth.net,DIRECT"])

    # 2b. 国内 AI 直连
    write("ai-cn-direct.lsr",
          ["# 国内 AI 服务直连（豆包 / DeepSeek / 智谱 / Kimi）",
           "# 与 AI-海外 对称：海外 AI 走代理，国内 AI 走直连"],
          ["DOMAIN-SUFFIX,doubao.com,DIRECT",
           "DOMAIN-SUFFIX,zijieapi.com,DIRECT",
           "DOMAIN-SUFFIX,volces.com,DIRECT",
           "DOMAIN-SUFFIX,deepseek.com,DIRECT",
           "DOMAIN-SUFFIX,moonshot.cn,DIRECT",
           "DOMAIN-SUFFIX,bigmodel.cn,DIRECT"])

    # 2b. Apple 全系域名直连（所有 Apple 相关规则集中在此文件）
    # time.apple.com、weather-edge.apple.com、icloud-content.com 等未收录在国内域名表，
    # 会被 GEOIP,CN 判为境外而绕代理，这里整域直连。
    write("apple.lsr",
          ["# Apple 全系域名直连（所有 Apple 相关规则集中于此）",
           "# 国内可直连 Apple 服务，走代理反而更慢",
           "# 覆盖：apple.com 全系、推送、iCloud、App Store、Apple Music、iCloud 内容 CDN"],
          ["DOMAIN-SUFFIX,apple.com,DIRECT",
           "DOMAIN-SUFFIX,icloud.com,DIRECT",
           "DOMAIN-SUFFIX,itunes.com,DIRECT",
           "DOMAIN-SUFFIX,mzstatic.com,DIRECT",
           "DOMAIN-SUFFIX,apple-dns.net,DIRECT",
           "DOMAIN-SUFFIX,cdn-apple.com,DIRECT",
           "DOMAIN-SUFFIX,icloud-content.com,DIRECT",
           "DOMAIN-SUFFIX,apple-cloudkit.com,DIRECT",
           "DOMAIN-SUFFIX,aaplimg.com,DIRECT",
           "DOMAIN-SUFFIX,apple.cn,DIRECT",
           "DOMAIN-SUFFIX,apple.com.cn,DIRECT",
           "DOMAIN,amp-api-edge.apps.apple.com,DIRECT"])

    # 3. 流媒体
    # 上游 TikTok 列表含 snssdk.com（抖音 / 今日头条的国内域名，国内应直连），
    # 这里剔除，交给 cn.lsr 走 DIRECT，避免抖音接口绕代理。
    stream = []
    for name in ["YouTube", "Netflix", "Disney", "Spotify", "TikTok"]:
        stream += [r for r in load(name) if r.strip().lower() != "domain-suffix,snssdk.com"]
    write("streaming.lsr",
          ["# 流媒体：YouTube / Netflix / Disney+ / Spotify / TikTok",
           "# 来源：blackmatrix7 ios_rule_script（合并去重）",
           "# 已剔除 snssdk.com（抖音/头条国内域名，见 cn.lsr）"],
          dedup(to_lsr(stream, "流媒体")))

    # 4. 海外 AI
    # 上游 OpenAI 列表夹带若干通用第三方服务（支付 / 统计 / 身份 / 客服），
    # 不属于 AI 专属，剔除后交 境外代理，避免这类请求占用 AI-海外 出口。
    ai_generic = {"stripe.com", "cloudflareinsights.com", "algolia.net", "auth0.com",
                  "identrust.com", "intercom.io", "intercomcdn.com", "launchdarkly.com",
                  "featuregates.org", "observeit.net", "segment.io", "sentry.io",
                  "usefathom.com", "datadoghq.com", "statsig.com", "statsigapi.net"}
    ai = []
    for name in ["OpenAI", "Claude", "Gemini"]:
        for r in load(name):
            low = r.lower()
            if any(k in low for k in ai_generic):
                continue
            ai.append(r)
    # 手工补充：上游三份列表未覆盖的海外 AI 服务（走 AI-海外 规避港台出口，
    # 实测 grok.com 走香港 49-54 秒且被拒）
    ai += [
        "DOMAIN-SUFFIX,x.ai",
        "DOMAIN-SUFFIX,grok.com",
        "DOMAIN-SUFFIX,perplexity.ai",
        "DOMAIN-SUFFIX,pplx.ai",
        "DOMAIN-SUFFIX,poe.com",
        "DOMAIN-SUFFIX,copilot.microsoft.com",
        "DOMAIN-SUFFIX,cursor.com",
        "DOMAIN-SUFFIX,cursor.sh",
        "DOMAIN-SUFFIX,mistral.ai",
        "DOMAIN-SUFFIX,meta.ai",
        "DOMAIN-SUFFIX,huggingface.co",
        "DOMAIN-SUFFIX,hf.co",
        "DOMAIN-SUFFIX,character.ai",
        "DOMAIN-SUFFIX,midjourney.com",
        "DOMAIN-SUFFIX,openrouter.ai",
        "DOMAIN-SUFFIX,groq.com",
        "DOMAIN-SUFFIX,replicate.com",
        "DOMAIN-SUFFIX,together.ai",
    ]
    write("ai-overseas.lsr",
          ["# 海外 AI：OpenAI / Claude / Gemini + 手工补充的 xAI / Perplexity / Poe / Copilot / Cursor 等",
           "# 来源：blackmatrix7 ios_rule_script（合并去重）+ 手工补充",
           "# 已剔除 stripe / auth0 / sentry 等通用第三方服务，见 境外代理",
           "# 策略组 AI-海外 只含美国 / 日本 / 新加坡出口，规避港台节点风控"],
          dedup(to_lsr(ai, "AI-海外")))

    # 5. 电报
    write("telegram.lsr",
          ["# Telegram",
           "# 来源：blackmatrix7 ios_rule_script"],
          dedup(to_lsr(load("Telegram"), "电报")))

    # 6. 国内直连：域名全量 + GEOIP 兜底
    # 上游 ChinaMax 里的 Apple 域名剔除，统一由 apple.lsr 维护。
    apple_keys = {"apple.com", "icloud.com", "itunes.com", "mzstatic.com", "aaplimg.com",
                  "apple-dns.net", "cdn-apple.com", "apple-cloudkit.com", "icloud-content.com"}
    cn_raw = []
    for line in load("ChinaMax"):
        if re.match(r"^[A-Z-]+(,[A-Z-]+)?,", line):
            key = line.split(",")[1].lstrip(".").lower() if "," in line else ""
            if key in apple_keys:
                continue
            cn_raw.append(line)
        else:
            dom = line.lstrip(".").lower()
            if dom in apple_keys:
                continue
            cn_raw.append("DOMAIN-SUFFIX," + line.lstrip("."))
    write("cn.lsr",
          ["# 国内流量直连",
           "# 域名：blackmatrix7 ChinaMax_Domain 全量；末行 GEOIP,CN 兜底未收录的国内 IP",
           "# 本文件应排在流媒体 / AI / 电报之后，避免抢占境外服务",
           "# Apple 域名已剔除，统一见 apple.lsr",
           "# 末尾手工补充：AWS 中国区、抖音/头条接口域名、NTP 校时"],
          dedup(to_lsr(cn_raw, "DIRECT")) + [
              "DOMAIN-SUFFIX,amazonaws.com.cn,DIRECT",
              "DOMAIN-SUFFIX,snssdk.com,DIRECT",
              "DOMAIN-SUFFIX,ntp.org.cn,DIRECT",
              "GEOIP,CN,DIRECT"])

    # 7. 国外通用
    # 上游 Global 里含 USER-AGENT,com.apple.trustd*（Apple 证书信任守护进程），
    # 不应走代理；剔除后由 Apple 域名规则接管（直连）。
    glob = [r for r in load("Global") if "com.apple.trustd" not in r.lower()]
    write("global.lsr",
          ["# 国外常用服务",
           "# 来源：blackmatrix7 ios_rule_script Global.list",
           "# 已剔除 com.apple.trustd（Apple 进程，交 apple.lsr 直连）"],
          dedup(to_lsr(glob, "境外代理")))


if __name__ == "__main__":
    download()
    build()
