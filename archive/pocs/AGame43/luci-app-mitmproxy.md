# Snapshot locale PoC · AGame43/luci-app-mitmproxy

- URL originale: https://github.com/AGame43/luci-app-mitmproxy
- Preso il: 2026-12-25
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# luci-app-mitmproxy

> **CVE-2026-114015 (`boringfail`)** — 在 QWRT / OpenWrt 路由器上免安装 CA 证书，透明抓取脆弱 Apple 设备 HTTPS 流量的 LuCI 插件。

基于 [mitmproxy PR #8731](https://github.com/mitmproxy/mitmproxy/pull/8731)（`--boringfail`），把畸形叶证书 + 真实证书链的利用搬到路由器上：路由器只做透明拦截，抓包数据在 LuCI 里实时查看。

![QWRT](https://img.shields.io/badge/QWRT-25.12.2-blue) ![OpenWrt](https://img.shields.io/badge/OpenWrt-24.10-green) ![Python](https://img.shields.io/badge/Python-3.11-yellow) ![License](https://img.shields.io/badge/License-MIT-lightgrey)

## ✨ 功能

- **路由器本地抓包**：纯 Python 3.11 标准库 + 系统 OpenSSL CLI 守护进程 `boringfail_proxy.py`，无 `cryptography` / `pyOpenSSL` 依赖
- **设备勾选**：从 DHCP 租约 + ARP 自动列举局域网设备，勾选谁抓谁
- **LuCI 实时流量查看器**：请求/响应头、状态码、耗时、请求体预览、搜索过滤
- **mihomo 混合端口出墙**：可选自动启用 `mihomo-lite`，优先级提前，mitmdump 上游经 mihomo 出墙
- **防断网门禁**：后端未就绪时不建拦截规则；`local` 模式无 Python 时拒绝建表
- **QUIC 拦截**：`udp/443` 拒绝，强制 TCP 回退（boringfail 只对 HTTP/2 生效）

## ⚠️ 适用范围

仅对**未修复**的 Apple libboringssl 设备有效（iOS/iPadOS/macOS/watchOS/tvOS/visionOS 等，修复版见下表）。已修复系统会以 `TLSV1_ALERT_DECODE_ERROR` 拒绝畸形叶证书。

| 系统 | 修复版本 |
|---|---|
| iOS / iPadOS | 18.7.13 / 27.3.1 |
| macOS | 14.8.10 / 15.8.5 / 26.7.5 / 27.3.1 |
| watchOS / tvOS / visionOS | 26.6.2 / 27.3.1 |

> 仅用于**自有设备**的安全测试与学习。抓包期间请关闭手机 VPN。

## 🚀 快速开始

### 1. 安装依赖并部署

```sh
# 路由器 (root@192.168.10.1)
opkg install python3-light python3-asyncio python3-openssl python3-logging python3-email python3-codecs openssl-util ip-full
opkg install luci-app-mitmproxy_1.6.0-r1_all.ipk
```

### 2. LuCI 配置

**服务 → mitmproxy 抓包**：启用 → 勾选目标设备 → 保存并应用。

### 3. 验证

```sh
# 严格客户端应报 DECODE_ERROR / UNKNOWN_CA（预期）
curl -s https://www.apple.com/
# 脆弱 Apple 设备打开 Safari https://www.apple.com/ 应成功且无 CA 证书
```

## 🧩 架构

```
设备 (脆弱 Apple) ──tcp/80,443──> 路由器 nft REDIRECT ──> boringfail_proxy.py:8080
                                                            ├─ 畸形叶 (validity=XXXXXXXX) + 真实链
                                                            └─ 上游直连 / mihomo 7893
```

- `root/` — ipk 文件系统（`firewall.sh` / `init.d` / `rpcd ucode` / LuCI 页面）
- `backend/` — Linux 后端 `mitmdump` 备用方案（`setup.sh` / `mitmdump.sh`）
- `build_ipk.py` — 一键打包

## 📦 构建

```sh
python build_ipk.py   # 输出 dist/luci-app-mitmproxy_1.6.0-r1_all.ipk
```

## 🙏 致谢

- [mitmproxy PR #8731](https://github.com/mitmproxy/mitmproxy/pull/8731) by [@3j27](https://github.com/3j27) — `--boringfail` 原始实现
- Substrate — CVE-2026-114015 发现与报告
- QWRT / ImmortalWrt 社区

## 📄 许可证

MIT（见 [LICENSE](LICENSE)）。
