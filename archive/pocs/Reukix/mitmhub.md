# Snapshot locale PoC · Reukix/mitmhub

- URL originale: https://github.com/Reukix/mitmhub
- Preso il: 2026-12-25
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# mitmhub

> **纯 Go 单二进制 + 原生 Apple 风格 Web 控制台的模块化 HTTP(S) MITM 代理平台**  
> 整合 **CVE-2026-114015 免 CA MITM**、**标准 CA MITM**、**实时抓包调试**、**纯 JS 脚本化可导入模块引擎** 与 **Surge + Tailscale 一键分流**。

[![Go](https://img.shields.io/badge/Go-1.24%2B-00ADD8?logo=go&logoColor=white)](go.mod)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue.svg)](LICENSE)
[![JS Runtime: goja](https://img.shields.io/badge/JS%20Runtime-goja%20(Pure%20Go)-F7DF1E?logo=javascript&logoColor=black)](script_runtime.go)

> **免责与合规声明**：本项目仅限用于你拥有或已获明确授权的设备与网络流量调试、研究与个人体验优化。CVE-2026-114015 免 CA 模式仅对未修复的 Apple TLS 栈生效（Apple 已于 iOS/iPadOS 27.3.1 / 18.7.13 / 17.7.12 修复该漏洞）。

---

## 界面预览

### 模块中心与模板库

![mitmhub 模块中心](docs/screenshots/modules.png)

### 实时流量抓包与模块改写（CVE 免 CA + X 去广告）

![mitmhub 实时流量](docs/screenshots/traffic.png)

---

## 核心特性

- **双模式 HTTPS MITM 与无侵入透传**
  - **免 CA 模式（`-mode cve`，默认）**：基于 CVE-2026-114015 畸形叶证书，未修复 Apple 设备无需安装根证书即可解密；握手失败或证书固定的目标自动进入临时透传缓存（`auto-bypass`），不中断正常联网。
  - **标准 CA 模式（`-mode ca`）**：自动生成并持久化本地 Root CA，提供 `/api/ca.pem` 与 iOS 描述文件 `/api/ca.mobileconfig` 下载，适用于任意客户端或已修复系统。
  - **灵活拦截范围**：支持 `仅模块域名 (modules)` 与 `全部域名 (all)` 实时切换，未命中流量原样透传并记录摘要。
- **纯脚本驱动的可导入模块系统（零硬编码业务模块）**
  - **原生 JSON 模块（`mitmhub-module/v1`）**：支持 `reject`、`mock`、`redirect`、`url-rewrite`、`header-rewrite`、`body-rewrite`（正则、字面量、`jsonDeletePaths`、`jsonSet`）与 `script`，并支持 `binaryBody`、`noKeepAlive`、`uiPath`、`virtualHosts`、`webRoutes`、`stateKey` 等扩展能力。
  - **Surge `.sgmodule` 兼容（兼支持 Loon `[Script]` 简写）**：直接导入远程 URL 订阅、本地文件拖拽上传或粘贴源码，支持 `#!arguments`（`{{{key}}}`）、`[MITM]`、`[URL Rewrite]`、`[Map Local]`、`[Header Rewrite]`、`[Body Rewrite]`、`[Script]`（含 `binary-body-mode=1`）与 `[Rule]`。
  - **内置纯 Go JavaScript 运行时（`goja`）**：无 CGO 依赖，兼容 `$request`、`$response`（含 `Uint8Array` 二进制 `bodyBytes`）、`$done`、`$httpClient`、`$persistentStore`、`$notification`、`$utils`、`$module`、`$argument`、`$environment` 与 `console.*`，内置超时中断与实时日志面板。
  - **两套预置 JSON + JS 脚本模块**（首次启动自动播种到 `<data>/modules/`，可直接在线编辑、导出、删除或从模板库一键重置）：
    - **`reloc`（Reloc2 定位改写）**：移植自 [Reukix/Reloc2](https://github.com/Reukix/Reloc2)，纯 JS 二进制 Protobuf 改写 Apple `/clls/wloc` Wi‑Fi / 基站坐标，附带亮/暗自适应 Leaflet 地图选点页（`/modules/reloc/`）与 `/reloc-settings/save` 兼容接口。
    - **`x-adblock`（X / Twitter 去广告）**：纯 JS 移除 GraphQL 时间线推广条目，并在本地拦截 `/1.1/promoted_content/*` 广告上报。
- **Surge 分流 + Tailscale 一键接入**
  - 内置符合 Surge 官方规范的动态分流模块端点 `GET /api/surge.sgmodule`（自动汇总所有已启用模块域名与虚拟主机，并以 `[MITM] hostname = %INSERT% -...` 前置排除防止 Surge 双重 MITM）。
  - 支持 Surge 官方 URL Scheme（`surge:///install-module?url=...`），在 iPhone Safari 或 Mac 浏览器点击 **「一键添加到 Surge」** 即可直接唤起安装。
- **原生 Apple 风格桌面与移动端 Web 控制台**
  - 内嵌于单二进制中，**零外部 CDN 依赖**（仅 Reloc2 选点页地图瓦片与 Leaflet 按需联网，离线亦提供坐标输入兜底）。
  - 桌面端采用 macOS Sequoia 紧凑原生风格；移动端（`<= 768px`）自动切换为 iOS 底部磨砂 Tab 栏、底部弹出 Sheet、防 Safari 自动缩放输入框与全屏流量详情页；全面支持 **亮色 / 暗色 / 跟随系统** 主题及与 Reloc2 选点弹窗的实时主题同步。
  - 内置 **可视化 + 源码 + 运行日志** 三合一模块编辑器（支持全屏展开与 JSON 一键格式化）、可拖拽分栏流量检查器（JSON 语法高亮、自动换行、图片预览、复制 cURL、请求重放与 HAR 导出）。

---

## 快速开始

### 1. 编译与运行

需要 **Go 1.24+**（依赖仅 `github.com/dop251/goja`，无 CGO）：

```sh
git clone https://github.com/Reukix/mitmhub.git
cd mitmhub
go build -o mitmhub .

# 局域网 / Tailscale 运行（默认免 CA + 仅拦截启用模块域名）
./mitmhub -listen 0.0.0.0:8888 -web 0.0.0.0:8899
```

启动后打开 Web 控制台：

- 本机：<http://127.0.0.1:8899>
- 局域网 / Tailscale：`http://<你的 IP>:8899`（启动日志会自动打印检测到的局域网与 Tailscale 地址）

> 如需用于已修复 CVE 的 iOS 或非 Apple 设备，请改用标准 CA 模式启动：`./mitmhub -mode ca -listen 0.0.0.0:8888 -web 0.0.0.0:8899`，并在设备安装 `/api/ca.mobileconfig` 或 `/api/ca.pem` 根证书并开启完全信任。

---

## 接入方式

### 方式一：Surge 分流 + Tailscale（推荐，Wi‑Fi / 蜂窝网络通用）

将 `mitmhub` 作为 Surge 的上游 HTTP CONNECT 代理，结合 Tailscale 组网即可在 Wi‑Fi 与蜂窝网络下按域名精准分流，无需更改 iPhone 系统 Wi‑Fi 代理设置。

1. **启动服务端并配置入站**
   - 运行 `./mitmhub -listen 0.0.0.0:8888 -web 0.0.0.0:8899`（如使用 Surge Mac 内置 Tailscale，可通过 `-tailscale-ip <Tailscale IP>` 指定或在控制台「接入」页保存）。
   - 若服务端运行官方 Tailscale 客户端，天然支持入站；若使用 **Surge Mac 内置 Tailscale**，请在 Surge Mac 对应 `[Tailscale ...]` 段添加：
     ```ini
     allow-peer-access = true
     ```
     并在 Surge Mac 的 `[Rule]` 顶部添加回包直连规则：
     ```ini
     IP-CIDR,<Tailscale IP>/32,DIRECT,no-resolve
     ```
   - 如需经由 `mitmhub` 访问 X / Twitter 等外网域名，请确保宿主机网络可访问目标站点（例如在 Mac 上开启 Surge 增强模式）。

2. **在 iPhone Surge `[Proxy]` 添加上游策略**
   - Tailscale 跨网络（Wi‑Fi / 蜂窝通用）：
     ```ini
     [Proxy]
     mitmhub = http, <Tailscale IP>, 8888, underlying-proxy=Tailscale
     ```
   - 仅同一局域网直连：
     ```ini
     [Proxy]
     mitmhub = http, <局域网 IP>, 8888
     ```

3. **一键安装动态 Surge 分流模块**
   - **一键安装（推荐）**：在 iPhone Safari 或 Mac 浏览器打开 `http://<Tailscale IP>:8899`，在「模块」或「接入」页直接点击 **「一键添加到 Surge」**（调用官方 `surge:///install-module?url=...`）。
   - **手动订阅**：在 Surge「模块 → 安装新模块」中填入：
     ```text
     http://<Tailscale IP>:8899/api/surge.sgmodule
     ```
     亦支持按策略/单模块订阅：`/api/surge/mitmhub.sgmodule`、`/api/surge/reloc.sgmodule` 或 `?policy=<策略名>&scope=enabled|all&module=<id>&arguments=1&exclude_mitm=1|0&download=1`。
   - 后续在 `mitmhub` 启用、停用或新导入模块后，在 Surge 中点击「更新模块」即可同步最新 `[Rule]` 与 `[MITM]` `%INSERT%` 排除规则。

4. **清理冲突配置**
   - 停用 Surge 中旧的同类定位 / 去广告模块，确保 Surge `[MITM]` 不与 `mitmhub` 重复解密相同域名，并关闭 iPhone Wi‑Fi 中的手动代理。

### 方式二：iPhone Wi‑Fi 手动代理（仅局域网）

1. 启动 `./mitmhub -listen 0.0.0.0:8888 -web 0.0.0.0:8899`。
2. iPhone 进入 `设置 → Wi‑Fi → 当前网络 ⓘ → 配置代理 → 手动`，服务器填局域网 IP、端口填 `8888`。
3. 如使用 `-mode ca`，用 Safari 打开 `http://<局域网 IP>:8899/api/ca.mobileconfig` 安装描述文件，并在 `通用 → 关于本机 → 证书信任设置` 中开启 `mitmhub Root CA` 完全信任。

### Reloc2 定位刷新步骤

1. 在控制台「模块」页点击 `Reloc2 定位改写` 的 **地图选点**，或直接用手机 Safari 打开 `http://<IP>:8899/modules/reloc/`。
2. 选定坐标、设置精度（米）与随机扰动半径（米，0 为关闭），点击 **储存到设备**。
3. 关闭「定位服务」→ 开启飞行模式（确认 Wi‑Fi 和蓝牙均关闭）→ 等待 10 秒 → 关闭飞行模式 → 等待代理恢复 → 重新打开「定位服务」。
4. 仅改写 Apple 网络定位（Wi‑Fi / 基站 `/clls/wloc`）；室外 GPS 信号强时系统仍可能切回真实 GPS 定位。

---

## 命令行参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `-listen` | `127.0.0.1:8888` | HTTP(S) 代理监听地址 |
| `-web` | `127.0.0.1:8899` | Web 控制台监听地址 |
| `-data` | `~/.mitmhub` | 数据目录（存放 `config.json`、CA、`modules/*.json`、`scripts/*.js`、`script-store.json`） |
| `-mode` | `cve` | TLS MITM 模式：`cve`（免 CA）/ `ca`（标准 CA）/ `off`（仅透传） |
| `-intercept` | `modules` | 拦截范围：`modules`（仅启用模块域名）/ `all`（拦截全部允许域名），支持 Web 实时切换 |
| `-hosts` | 空 | 逗号分隔的允许拦截域名通配符列表（留空为不限） |
| `-exclude` | 空 | 逗号分隔的始终原样透传域名通配符列表 |
| `-max-flows` | `2000` | 内存中最多保留的流量条数 |
| `-max-body` | `10485760` | 单个请求/响应体最大捕获与改写字节数（默认 10 MiB） |
| `-verify-upstream` | `false` | 是否校验上游服务器 TLS 证书 |
| `-lan-ip` | 自动检测 | 手动指定局域网 IP（用于接入提示与虚拟主机匹配） |
| `-tailscale-ip` | 自动检测 (`100.64.0.0/10`) | 手动指定 Tailscale IP 或 MagicDNS 主机名，写入持久化配置 |
| `-open` | `false` | 启动后自动在默认浏览器打开 Web 控制台 |
| `-version` | `false` | 打印版本信息并退出 |

---

## 可导入模块与脚本开发

所有模块均可在 Web 控制台 **「+ 导入模块」**（URL 订阅 / 本地文件拖拽 / 粘贴源码 / 剪贴板 / 模板库）热加载，持久化在 `<data>/modules/<id>.json`。

### 1. mitmhub 原生 JSON 模块（`mitmhub-module/v1`）

```json
{
  "schema": "mitmhub-module/v1",
  "id": "demo-rewrite",
  "name": "API Mock 与响应改写",
  "description": "演示本地 Mock、响应头注入、JSON 路径清理与内联 JS 脚本",
  "version": "1.0.0",
  "hosts": ["api.example.com", "*.example.com"],
  "rules": [
    {
      "id": "mock-health",
      "name": "本地 Mock",
      "enabled": true,
      "phase": "request",
      "match": {
        "urlRegex": "^https?://api\\.example\\.com/v1/mock",
        "methods": ["GET"]
      },
      "action": {
        "type": "mock",
        "status": 200,
        "headers": { "Content-Type": "application/json" },
        "body": "{\"mock\":true}"
      }
    },
    {
      "id": "strip-ads",
      "name": "JSON 字段清理",
      "enabled": true,
      "phase": "response",
      "match": {
        "urlRegex": "^https?://api\\.example\\.com/v1/feed",
        "contentTypes": ["json"]
      },
      "action": {
        "type": "body-rewrite",
        "jsonDeletePaths": ["data.ads", "items[?promoted]"],
        "jsonSet": { "meta.patched": true }
      }
    }
  ]
}
```

**可选高级字段**（完整示例见 [presets/reloc/module.json](presets/reloc/module.json)）：
- `noKeepAlive`：模块级或规则级禁用上游连接池复用（适用于主动断连的边缘服务）。
- `uiPath` / `uiHtml`：为模块挂载 Web 配置页面路径（如 `/modules/reloc/`）。
- `virtualHosts`：通过代理响应的本地域名（如 `reloc.setup`），并自动加入 `/api/surge.sgmodule` 分流。
- `webRoutes`：挂载到控制台 HTTP 服务的自定义 API 路径（如 `/reloc-settings/save`），直接交给模块 `request` 脚本处理。
- `stateKey`：模块启动时自动从 `$persistentStore` 恢复并展示在模块卡片上的 JSON 状态键。
- `action.binaryBody`（对应 Surge `binary-body-mode=1`）：将二进制 Body 以 `Uint8Array` 无损传入脚本。

### 2. Surge `.sgmodule` 兼容格式

```ini
#!name=示例模块
#!desc=演示 URL 重写、Header/Body 改写与 JS 脚本
#!arguments=tag:mitmhub

[MITM]
hostname = %APPEND% api.example.com

[Rule]
DOMAIN,ads.example.com,REJECT-TINYGIF

[URL Rewrite]
^https?://api\.example\.com/ads - reject-dict
^https?://api\.example\.com/old/(.*) https://api.example.com/new/$1 302

[Header Rewrite]
http-request ^https?://api\.example\.com/ header-add X-Client {{{tag}}}

[Body Rewrite]
http-response ^https?://api\.example\.com/feed "ad":true "ad":false

[Script]
patch-feed = type=http-response, pattern=^https?://api\.example\.com/feed, requires-body=1, timeout=5, script-path=https://example.com/patch.js, argument={{{tag}}}
```

远程 `script-path` 会在导入或点击「更新」时自动拉取并缓存到 `<data>/scripts/`。

### 3. JS 脚本运行时 API 速查

| 全局对象 / 方法 | 说明 |
|---|---|
| `$request` | `{ url, method, headers, body, bodyBytes }`（`headers` 支持大小写无关读取，`bodyBytes` 为 `Uint8Array`） |
| `$response` | `{ status, statusCode, headers, body, bodyBytes }`（仅 `response` 阶段可用） |
| `$done(obj)` | 结束脚本：修改请求 `{ url, method, headers, body, bodyBytes, note }`；本地响应 `{ response: { status, headers, body, bodyBytes }, note }`；修改响应 `{ status, headers, body, bodyBytes, note }`；空 `{}` 放行 |
| `$httpClient` | `.get / .post / .put / .delete / .head / .options(req, (err, resp, data) => ...)` 异步 HTTP 请求 |
| `$persistentStore` | `.read(key)` / `.write(val, key)` / `.remove(key)`，原子持久化至 `<data>/script-store.json` |
| `$utils` | `.gunzip(u8)` / `.gzip(u8)` / `.base64Encode(val)` / `.base64Decode(str)` |
| `$module` | `.setState(obj)` / `.getState()` / `.addStat(key, delta)`，更新模块卡片状态与统计并实时推送 SSE |
| `$notification` | `.post(title, subtitle, body)`，记录通知至运行日志与卡片摘要 |
| `$argument` / `$environment` | 模块传入参数字符串与运行环境元数据 |
| `console` | `.log` / `.warn` / `.error`，写入模块最近 60 条实时运行日志 |

---

## REST API 与 SSE 事件

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/info` | `GET` | 运行信息、MITM 模式、拦截范围、LAN / Tailscale IP 与 Surge 配置 |
| `/api/config` | `GET` / `POST` | 读取或更新 `interceptMode`、`tailscaleIP`、`surgePolicy`、`surgeUnderlying` |
| `/api/surge.sgmodule` | `GET` | 动态生成官方规范 Surge 分流模块（另支持 `/api/surge/<name>.sgmodule`、`/surge/mitmhub.sgmodule`） |
| `/api/bypass/clear` | `POST` | 清空临时 TLS 自动透传缓存 |
| `/api/modules` | `GET` | 获取全部模块快照（含开关、统计与状态） |
| `/api/modules/templates` | `GET` | 获取预置与示例模块模板 |
| `/api/modules/import` | `POST` | 导入模块（支持 `application/json` 与 `multipart/form-data` 文件上传） |
| `/api/modules/<id>` | `GET` / `DELETE` | 获取单个模块详情或删除模块 |
| `/api/modules/<id>/toggle` | `POST` | `{"enabled": true\|false}` 实时开关模块并持久化 |
| `/api/modules/<id>/source` | `GET` / `PUT` | 获取或更新模块源码 / 可视化结构定义，返回最近脚本日志 |
| `/api/modules/<id>/refresh` | `POST` | 从远程 `sourceUrl` 重新拉取模块与远程脚本并热重载 |
| `/api/modules/<id>/export` | `GET` | 导出模块（`?format=raw\|json\|sgmodule`） |
| `/api/flows` | `GET` / `DELETE` | 查询或清空流量（支持 `mode=cve\|passthrough\|module`、`module=`、`status=`、`q=`） |
| `/api/flows/<id>` | `GET` | 获取单条流量完整请求/响应头、Body 与 WebSocket 帧 |
| `/api/replay/<id>` | `POST` | 重放指定流量 |
| `/api/har` | `GET` | 导出当前（或筛选后的）流量为 HAR 文件 |
| `/api/ca.pem` / `/api/ca.mobileconfig` | `GET` | 下载本地 Root CA 证书或 iOS 描述文件 |
| `/api/events` | `GET` | SSE 实时推送：`flow`、`update`、`module`、`module_deleted`、`clear` |

---

## 目录结构

```text
mitmhub/
├── main.go                 # 启动入口、命令行参数、LAN/Tailscale IP 检测
├── proxy.go                # HTTP(S) CONNECT 代理、MITM 握手、请求/响应管线与重放
├── cve.go                  # CVE-2026-114015 畸形叶证书生成与源站证书链缓存
├── ca.go                   # 本地 Root CA 生成、签发与 iOS mobileconfig 导出
├── bypass.go / tunnel.go   # 握手失败自动透传缓存与原始 TCP 隧道追踪
├── config.go / store.go    # 配置持久化、内存流量仓库与 SSE 事件广播
├── decode.go / har.go      # 内容解压解码与 HAR 1.2 导出
├── module.go               # Module / VirtualHostModule / WebRouteModule 接口与调度器
├── mod_import_format.go    # 原生 JSON 与 Surge .sgmodule 解析与双向序列化
├── mod_dynamic.go          # 动态模块执行引擎、磁盘存储、远程脚本缓存与预设播种
├── script_runtime.go       # 纯 Go goja JS 运行时与超时/二进制/KV/日志支持
├── web.go                  # Web 控制台路由、REST API 与动态 /api/surge.sgmodule
├── presets/
│   ├── reloc/              # Reloc2 纯 JS 预设模块 (module.json, settings.js, wloc.js)
│   └── x-adblock/          # X / Twitter 去广告纯 JS 预设模块 (module.json, block-logs.js, strip-ads.js)
├── web/
│   ├── index.html          # 主控制台 HTML（桌面 macOS + 移动 iOS 双适配）
│   ├── style.css           # 亮/暗自适应样式与移动端 Sheet / TabBar
│   ├── app.js              # 模块中心、脚本编辑器、流量检查器与接入向导
│   └── modules/reloc/      # Reloc2 亮/暗自适应地图选点页
├── *_test.go               # 端到端代理、脚本引擎、API 与 Protobuf 单元测试
├── LICENSE                 # GNU AGPL-3.0 许可证全文
└── NOTICE.md               # 上游来源、参考资料与署名说明
```

---

## 开发与测试

```sh
go vet ./...
go test -race -count=1 ./...
```

---

## 安全提醒

- 本控制台与代理默认**无鉴权**，请勿将 `-listen 0.0.0.0` 或 `-web 0.0.0.0` 直接暴露到公网；跨网络访问请始终通过 Tailscale 或受信内网进行。
- 导入第三方 `.sgmodule` / JS 脚本前请先在编辑器中审阅源码，脚本具备修改匹配域名请求/响应及调用 `$httpClient` 的能力。

---

## 开源许可（AGPL-3.0）

本项目依据 **[GNU Affero General Public License v3.0 (AGPL-3.0)](LICENSE)** 开源分发。

- 你可以自由使用、修改与分发本项目代码；
- 如分发修改版本，或通过网络向他人提供基于本项目修改后的服务，均须遵循 AGPL-3.0 条款公开对应完整源代码并保留相同的 AGPL-3.0 许可及署名说明；
- 第三方参考与上游项目署名详见 [NOTICE.md](NOTICE.md)。
