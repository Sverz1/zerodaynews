# Snapshot locale PoC · xiki45/loon-cve114015-mitm

- URL originale: https://github.com/xiki45/loon-cve114015-mitm
- Preso il: 2026-12-30
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# Loon 3.5.5 CVE-2026-114015 无根证书 MITM 适配

本工程为提供的 Loon 3.5.5（构建 1037，arm64）增加独立的 CVE-2026-114015 模式。开启后，Loon 使用“畸形叶证书 + 上游真实证书链”完成本机 TLS 终止，不需要安装或信任 Loon 根证书。

## 范围

- 支持未修复 iOS/iPadOS 上的 TCP TLS 1.2、TLS 1.3。
- 沿用 Loon 的 MITM 主机规则、HTTP/1.1 和 HTTP/2 转发逻辑。
- 不处理 QUIC/HTTP3，不新增 UDP 或防火墙规则。
- 不改变 Loon 原根证书 MITM；开关关闭时全部原方法按原实现执行。
- 不覆盖自研 TLS 栈、独立证书固定、ECH 或无法匹配 MITM 规则的目标。

## 结构

- `plugin/src/CVE114015TLSServerCore.mm`：临时 RSA 身份、畸形叶证书、TLS 1.2/1.3 服务端状态机。
- `plugin/src/CVE114015TunnelHooks.mm`：在 `LNMitmIngressChannel` 启动客户端侧 TLS 前，先用 `LNRuleSearch` 为目标主机解析分流策略，再经该策略发起临时上游 TLS 探针，逐连接取得真实链并替换 `LNMitmTLSServer`。
- `plugin/src/CVE114015CertHooks.m`：CVE 模式下跳过原 CA 就绪检查。
- `plugin/src/CVE114015UIHooks.m`：MITM 管理页的独立开关。
- `patches/openssl-cve114015.patch`：OpenSSL 3.5.6 原始证书链序列化补丁。
- `packaging/package.py`：Mach-O 注入、权限保留、重签名和 IPA 打包。
- `.github/workflows/build.yml`：GitHub Actions 构建配置。

## 构建

本机需要 macOS、Apple clang 和 iPhoneOS SDK。完整 Xcode 环境可直接运行：

```sh
BASE_IPA=/path/to/Loon-3.5.5-decrypted.ipa ./build.sh
```

未设置 `BASE_IPA` 时只构建并测试两个 dylib。也可在 GitHub Actions 中添加仓库 Secret `BASE_IPA_BASE64`，再手动运行工作流。Secret 内容是基础 IPA 的 Base64 文本；基础 IPA 不进入仓库。

构建脚本固定下载 OpenSSL `openssl-3.5.6`，应用 `patches/openssl-cve114015.patch`，执行：

1. 构建主机版和 iPhoneOS arm64 版 OpenSSL。
2. 构建 `CVE114015Tunnel.dylib` 与 `CVE114015UI.dylib`。
3. 执行 TLS 1.2 证书消息测试、TLS 1.3 CertificateVerify 测试和证书回调输入测试。
4. 设置 `BASE_IPA` 时注入、保留原 entitlements、重签名并重建 IPA。

## 安装与使用

修改后的 IPA 保留原包名、扩展关系和网络权限，使用 ad-hoc 签名，供 TrollStore 或已越狱设备安装。安装前先卸载同包名的现有 Loon，避免数据与扩展注册状态冲突。

1. 安装 IPA 并启动 Loon。
2. 打开 Profile → MitM Management，点击右上角 `CVE MITM`。
3. 在弹窗中开启 CVE 模式。
4. 保持 Loon 的 MITM 总开关开启，并配置需要处理的域名。
5. 删除系统中已有的 Loon 根证书后仍可访问匹配域名。

CVE 模式按连接读取配置。切换开关只影响之后新建的连接。现有连接不会改变证书模式。

## 调试

日志以 warning 级别写入 Loon 隧道日志，同时通过 `NSLog` 写入 Unified Log。Loon MCP 可使用 `loon_log_get` 读取，设备 Console 可过滤 `CVE114015`：

- `tunnel hooks installed client=... proxy=... ingress=... server=...`
- `ingress probe start host=... port=... proxyType=... connType=...`
- `probe rule host=... proxy=... type=... path=... elapsed=...`
- `probe peer cert host=... ssl=... certs=... h2=... result=...`
- `ingress probe ready host=... certs=... h2=... elapsed=...`
- `ingress host=... chain=ready via=probe h2=...`
- `TLS handshake ready host=... h2=...`
- `TLS server failure`

日志不记录证书 DER、私钥、HTTP 请求内容或会话令牌。

## 安全属性

- 临时 RSA-2048 私钥只在网络扩展进程内存中生成和持有。
- 合法临时证书只用于 OpenSSL 选择算法，不进入线上证书消息。
- 线上列表首项为无法被 Security.framework 解析的畸形叶，后续项为上游握手返回的真实证书。
- 获取不到真实链、主机名不匹配或 ALPN 不匹配时关闭该连接，不回退到 CA 证书。
- CVE 服务端禁用票据、会话恢复、0-RTT 和证书压缩。

## 已知限制

- 只适配提供的 Loon 3.5.5 构建 1037，二进制方法布局变化后需要重新核对 Hook。
- 已修复系统版本由允许列表禁用该模式。
- QUIC 保持原状；继续使用 HTTP/3 的连接不会进入 TCP TLS 终止路径。
- 实机覆盖范围需要由设备持有人验证；仓库内的自动验证覆盖证书消息字节、TLS 1.2 报文、TLS 1.3 握手摘要和签名。
