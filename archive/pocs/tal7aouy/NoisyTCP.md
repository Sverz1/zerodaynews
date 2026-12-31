# Snapshot locale PoC · tal7aouy/NoisyTCP

- URL originale: https://github.com/tal7aouy/NoisyTCP
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# NoisyTCP — CVE-2026-99288

> **Research snapshot:** 17 November 2026  
> **Status:** Publicly disclosed; upstream fixes exist for selected kernel lines.  
> **Primary concern:** unauthenticated remote denial of service against reachable Linux TCP listeners.  
> **Scope:** Defensive research and local exposure assessment. This document does not provide exploit instructions.

## Repository Maintainer

Maintained by [tal7aouy](https://github.com/tal7aouy).

## Credits & References

- Original research: [V4bel/NoisyTCP](https://github.com/V4bel/NoisyTCP)
- CVE: CVE-2026-99288

## Executive summary

NoisyTCP is the name used by researcher Hyunwoo Kim (`@v4bel`) for **CVE-2026-99288**, a race condition in the Linux kernel TCP connection-lookup path. Under the required concurrency conditions, a stale established-socket hash (`ehash`) lookup can race with freeing and reusing a request socket. The lookup may then accept a reference to a newly reused, unhashed object.

The demonstrated failure path can dereference a null listener and panic the kernel. The advisory also describes a second, more complex race that may result in a use-after-free. **The published material does not establish a general-purpose remote code-execution exploit.** The researcher described a limited, lab-specific exploit for virtual machines; the clearly demonstrated impact is remote denial of service.

The bug is in the kernel, not in Nginx, Apache, or SSH themselves. Those services are examples of ordinary TCP listeners that may make a host reachable to an attacker.

## At-a-glance

| Field                           | Details                                                                                                                |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Identifier                      | `CVE-2026-99288`                                                                                                       |
| Researcher-assigned name        | NoisyTCP                                                                                                               |
| Component                       | Linux kernel TCP established-socket lookup / request-socket lifecycle                                                  |
| Bug class                       | Race condition; stale reference / ABA-style object reuse; possible use-after-free on a second path                     |
| Remote reachability             | Pre-authentication; attacker must be able to send TCP packets to the target                                            |
| Primary demonstrated impact     | Kernel panic / remote denial of service                                                                                |
| RCE status                      | No general-purpose RCE demonstrated in the public advisory                                                             |
| Introduced                      | Commit `079096f103fa` (2015-10-03, according to the advisory)                                                          |
| Mainline fix                    | Commit `4e2b3ef19e0e` (2026-11-03)                                                                                     |
| Upstream stable fixes confirmed | 6.12.117, 6.18.63, 7.3.4; the 7.4 development line is fixed from 7.4-rc2                                               |
| CVSS                            | No score was present in the sources reviewed for this snapshot; verify the current CVE/NVD record before assigning one |

## Technical overview

Linux performs lockless TCP established-hash lookups. The relevant socket caches use `SLAB_TYPESAFE_BY_RCU`, which permits an object at a memory address to be reused while an RCU reader may still hold the old address.

In the vulnerable path, the lookup:

1. Finds an object by its TCP tuple.
2. Acquires a reference to the object at that address.
3. Rechecks the tuple, but does not sufficiently establish that the reused object is still hashed.
4. Can therefore return a different, newly allocated request socket at the same address.

In the demonstrated SYN-cookie request-socket path, the replacement object has no listener attached. The TCP receive path can subsequently dereference the missing listener and crash the kernel. The fix checks the hash state after taking the reference and restarts the lookup when the object is unhashed or the tuple no longer matches. Related request-socket failure paths also release references with `reqsk_put()` rather than freeing an object that may still have a transient reference.

### Trigger conditions described by the researcher

The advisory describes a race across different receive (RX) contexts. Conditions that can provide the required concurrency include:

- Two or more receive queues on an ingress network interface; or
- Receive Packet Steering (RPS) distributing packet processing across CPUs.

The report describes using the different receive-hash behaviour of IPv4 fragments and regular TCP packets to spread processing across RX contexts. A directly reachable TCP listener is sufficient; an application-level login is not required. These conditions describe the researcher's trigger model, not a guarantee that every multi-queue host is remotely exploitable.

### Impact and exploitability

- **Remote kernel DoS:** demonstrated via a null-listener dereference and kernel panic.
- **Possible UAF:** a second full-child-socket ABA race is described, but the advisory characterizes it as substantially harder to trigger.
- **RCE:** do not label this CVE as a confirmed general-purpose TCP RCE. The public advisory explicitly says a general-purpose exploit was still under research.
- **Containers:** a host-kernel panic can affect the host and workloads sharing that kernel, not just the container running the network-facing service.

The advisory reports markedly different trigger times depending on environment and race timing. Such reported timings are experimental observations, not reliable predictions for a particular system.

## Affected code and version information

### Kernel source files named by the Linux kernel CVE announcement

- `net/ipv4/inet_connection_sock.c`
- `net/ipv4/inet_hashtables.c`
- `net/ipv4/syncookies.c`
- `net/ipv4/tcp_input.c`
- `net/ipv6/inet6_hashtables.c`

### Relevant commits

| Purpose                  | Commit                                     |
| ------------------------ | ------------------------------------------ |
| Vulnerability introduced | `079096f103faca2dd87342cca6f23d4b34da8871` |
| Mainline fix             | `4e2b3ef19e0e04adca38442f07dd6bc93c712bf1` |
| 6.12 stable backport     | `d69100340b4cae08d40f898f1b601032403f6be6` |
| 6.18 stable backport     | `8e5172cbd227fae32f3313cba1f3e1b9edb5c4fd` |
| 7.3 stable backport      | `eb8a2d156f2c1d862fffdfd1b3432bfbcd939879` |

### Upstream fixed versions confirmed in the kernel CVE announcement

| Kernel line          | Fixed release |
| -------------------- | ------------: |
| 6.12.y               |    `6.12.117` |
| 6.18.y               |     `6.18.63` |
| 7.3.y                |       `7.3.4` |
| 7.4 development line |     `7.4-rc2` |

**Do not treat this table as a universal distro package table.** Linux vendors routinely backport security patches without changing the upstream base version in the way a simple version comparison expects. For example, Debian Bookworm has a distribution-specific fix even though its kernel is based on the 6.1 line.

As of this snapshot, the latest upstream stable releases in the 6.6, 6.1, 5.15 and 5.10 lines did not include this patch. A distribution may nevertheless ship its own backport. Verify the exact package and release against the vendor tracker rather than inferring status from `uname -r`.

### Debian package status shown by the Debian Security Tracker

| Debian release      | Package status / fixed version                         |
| ------------------- | ------------------------------------------------------ |
| Bookworm (security) | Fixed in `6.1.192-2`                                   |
| Trixie (security)   | Fixed in `6.12.117-1`                                  |
| Forky               | `7.2.15-1` shown as vulnerable in the tracker snapshot |
| Sid                 | Fixed in `7.3.4-1`                                     |

Distribution status changes over time. Recheck the tracker and the exact installed kernel image package before closing a finding.

## How to assess a Linux host

Use the included `noisytcp-check.sh` script for a non-invasive first pass.

```bash
chmod +x noisytcp-check.sh

# Look up the CVE in the NVD API and inspect the current host
./noisytcp-check.sh

# Only query whether a CVE record exists in NVD
./noisytcp-check.sh --lookup CVE-2026-99288

# Only inspect the local Linux host (no web request)
./noisytcp-check.sh --host
```

### Requirements

- `bash`
- `curl` and `jq` for `--lookup` / default combined mode
- Linux for `--host`
- Optional: `ethtool`, `ip`, `ss`, `lsns`, `dpkg-query`, or `rpm` improve inventory output

The script is read-only: it does not change sysctls, NIC queue counts, RPS/RFS settings, firewall rules, or kernel packages.

### What the host check collects

- Running kernel release and operating-system identification.
- A hint for known upstream fixed kernel lines; it does not use that hint as a final distro vulnerability verdict.
- Number of visible RX queue directories per non-loopback interface.
- RPS CPU masks and RFS flow-count settings where exposed via sysfs.
- Current `net.ipv4.tcp_syncookies` value in the current network namespace.
- Local TCP listening sockets, if `ss` is installed.
- Available Debian or RPM kernel package inventory.

### What it cannot prove

The script cannot establish whether a remote attacker can reach a listener, whether a distribution has backported the fix unless its package metadata is interpreted against the correct vendor advisory, or whether another network namespace/container has different settings. It also cannot safely test the race by sending attack traffic. Treat the result as **inventory and triage**, not a proof of exploitability or non-exploitability.

## Mitigation and remediation

### Preferred remediation

1. Install the kernel package fixed by your distribution for the exact OS release and kernel flavour.
2. Reboot into the fixed kernel.
3. Confirm the running kernel and package version after reboot.
4. Retest each host and each relevant network namespace/container environment.
5. Keep the vendor advisory or package changelog as evidence for the backport.

For upstream kernels, use the fixed release applicable to the kernel line in the table above. Do not cherry-pick a random commit into production as a substitute for a supported vendor kernel unless this is an explicit, tested engineering decision.

### Temporary mitigations described by the researcher

These are stopgaps, not a replacement for patching:

- **Disable SYN cookies:** the advisory gives `net.ipv4.tcp_syncookies=0` as a way to block the SYN-cookie request-socket reconstruction path. This weakens protection against SYN floods. The setting is per network namespace, so each relevant container namespace must be considered. Do not apply it blindly to production.
- **Serialize RX processing:** restrict the external ingress interface to one RX queue and disable RPS/RFS. This may reduce throughput and requires interface/driver-specific operational testing. Do not assume changing one host-level interface setting covers every container or network namespace.

No mitigation command is run by the supplied script.

## Suggested defensive verification checklist

- [ ] Record OS vendor, release, kernel flavour, installed kernel package and currently running kernel.
- [ ] Check the vendor advisory for the exact package release; confirm whether the patch is backported.
- [ ] Determine whether a reachable TCP listener exists (for example, web, SSH or proxy services).
- [ ] Inventory active RX queues and RPS/RFS settings on interfaces receiving untrusted traffic.
- [ ] Review network namespaces and container-specific sysctl values.
- [ ] Schedule the supported kernel update and reboot.
- [ ] Verify the post-reboot kernel/package and retain evidence.
- [ ] Reassess temporary mitigations and remove them when the fixed kernel is deployed.

## References

1. **Researcher advisory:** [NoisyTCP: Linux Kernel TCP Pre-auth Remote Corruption (Openwall oss-security, 16 Nov 2026)](https://www.openwall.com/lists/oss-security/2026/11/15/2)
2. **Research repository:** [V4bel/NoisyTCP](https://github.com/V4bel/NoisyTCP)
3. **Linux kernel CVE announcement:** [CVE-2026-99288 — linux-cve-announce](https://lists.openwall.net/linux-cve-announce/2026/11/10/4)
4. **Debian Security Tracker:** [CVE-2026-99288](https://security-tracker.debian.org/tracker/CVE-2026-99288)
5. **Kernel.org:** [Linux kernel releases and stable branches](https://www.kernel.org/)
6. **NVD:** [CVE-2026-99288](https://nvd.nist.gov/vuln/detail/CVE-2026-99288)
7. **Mainline fix:** [4e2b3ef19e0e — inet: reject unhashed sockets during established lookups](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=4e2b3ef19e0e04adca38442f07dd6bc93c712bf1)

---

**Research note:** This document reflects sources checked on 17 November 2026. CVE records, distribution package states, supported kernel branches, and vendor backports can change. Refresh the vendor advisory before making a production remediation decision.
