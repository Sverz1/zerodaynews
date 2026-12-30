# Snapshot locale PoC · topway-ai/confusedtcp-guard

- URL originale: https://github.com/topway-ai/confusedtcp-guard
- Preso il: 2026-12-30
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# confusedtcp-guard

一键挡住 Linux 内核漏洞 ConfusedTCP（CVE-2026-157840）的临时防护脚本。

A one-command stopgap for the Linux kernel bug ConfusedTCP (CVE-2026-157840). [English below](#english).

**它是防火墙规则，不是内核补丁。** 真正的修复在内核 7.4、7.3.11、6.18.71 里。你的系统出了更新，请更新内核、重启，然后卸载这个脚本。

## 用法

```bash
curl -LO https://raw.githubusercontent.com/topway-ai/confusedtcp-guard/main/guard.sh
sudo bash guard.sh install
```

| 命令 | 作用 |
|---|---|
| `sudo bash guard.sh install` | 装上防护，马上生效，重启后还在 |
| `sudo bash guard.sh status` | 看防护开没开、拦下了几个包 |
| `sudo bash guard.sh test` | 自检：在隔离的网络环境里发两个包，看规则拦得对不对，不动你的防火墙 |
| `sudo bash guard.sh uninstall` | 全部删干净 |

需要 `nft` 和 systemd，自检还要 Python 3。

## 它做了什么

攻击要靠一种伪造的 ICMP 报错包，里面引用的地址是 `127.0.0.6`。正常的网络不会从外面发来这种包，所以脚本加一条规则，专门丢掉它，其他报错包照常放行。规则思路来自漏洞作者公布的[临时办法](https://agus.red/ConfusedTCP#mitigation)，这里改用 nftables 写，并且开机自动加载。

规则放在自己单独的表里，不改你原有的防火墙规则。只新增两个文件：`/etc/confusedtcp-guard.nft` 和 `/etc/systemd/system/confusedtcp-guard.service`。

## 挡不住的情况

- **L2TP 隧道**（走 UDP/IPv6、没有指定对端端口的）：这条规则不管用。作者的办法是 `sudo sysctl -w net.ipv4.ip_no_pmtu_disc=2`，副作用是某些线路会变慢或卡住。
- **有独立 IPv4 地址的容器**：规则只管宿主机自己的网络环境，保护不到这类容器。
- **防火墙被整个清空之后**，例如执行 `nft flush ruleset` 或重启 `nftables` 服务：重新运行一次 `install`。

## 测过什么

12 月 29 日，`test` 在这些系统上通过：Ubuntu 20.04、22.04、24.04、26.04，Debian 12、13，Rocky Linux 8、10，Oracle Linux 9。其中 Ubuntu 24.04 和 Oracle Linux 9 是真机，其余是容器。安装、重启后仍生效、卸载这一整套，在 Ubuntu 24.04 上跑过。

只验证了规则能拦下带攻击特征的包、放行普通报错包。没有复现真正的攻击。

---

## English

**This is a firewall rule, not a kernel fix.** The fix is in Linux 7.4, 7.3.11 and 6.18.71. Once your distribution ships it, update, reboot and uninstall this.

```bash
curl -LO https://raw.githubusercontent.com/topway-ai/confusedtcp-guard/main/guard.sh
sudo bash guard.sh install     # apply now and at every boot
sudo bash guard.sh status      # is it on, how many packets were dropped
sudo bash guard.sh test        # self-test in throwaway network namespaces
sudo bash guard.sh uninstall   # remove everything
```

It drops ICMPv4 "destination unreachable" messages that quote a packet from `127.0.0.6`, which the attack needs and legitimate traffic from outside never contains. All other ICMP errors pass. The idea is the discoverer's published [mitigation](https://agus.red/ConfusedTCP#mitigation), rewritten for nftables in a table of its own and loaded at boot. Your existing firewall rules are not changed.

Not covered:

- L2TP tunnels over UDP/IPv6 created without a peer port. The discoverer suggests `sudo sysctl -w net.ipv4.ip_no_pmtu_disc=2`, which can slow or hang some connections.
- Containers with their own reachable IPv4 address: the rule applies only to the network namespace it is loaded in.
- After the whole ruleset is flushed (`nft flush ruleset`, or a restart of the `nftables` service), run `install` again.

On December 29, 2026 `test` passed on Ubuntu 20.04, 22.04, 24.04 and 26.04, Debian 12 and 13, Rocky Linux 8 and 10, and Oracle Linux 9. Ubuntu 24.04 and Oracle Linux 9 were full systems, the rest containers. The full cycle of install, reboot and uninstall was run on Ubuntu 24.04.

The tests check that the rule drops attack-shaped packets and passes normal ICMP errors. The attack itself was not reproduced.

## Credit

The bug was found by Hyunwoo Kim and Juan Agustin Niccolini; the mitigation is Niccolini's. See the [write-up](https://agus.red/ConfusedTCP) and the [advisory](https://www.openwall.com/lists/oss-security/2026/12/29/9).

MIT license.
