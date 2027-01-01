# Snapshot locale PoC · safebyte-sbc/nfreasm6-check

- URL originale: https://github.com/safebyte-sbc/nfreasm6-check
- Preso il: 2027-01-01
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# nfreasm6-check

A read-only remote check for **CVE-2026-157642**, the Linux kernel netfilter
`nf_conntrack_reasm` IPv6 reassembly transport-header bug (published by its
reporters as "BunkerBuster").

`nfreasm6-check` sends one IPv6 host at most **8 ICMPv6 packets of at most
112 bytes**. It opens no TCP connection and contacts no service, and it does
not attempt the firewall bypass. It asks the target kernel's own IPv6 parser a
question that a vulnerable kernel with conntrack defragmentation answers
differently from a fixed one.

The method, the lab results and the remediation are explained in the write-up:
[CVE-2026-157642: asking the Linux kernel whether it still misreads IPv6 fragments](https://www.safebyte.io/en/blog/linux-nf-conntrack-ipv6-cve-2026-157642/)
([română](https://www.safebyte.io/ro/blog/linux-nf-conntrack-ipv6-cve-2026-157642/)).
The detection is active in [Atlas](https://www.safebyte.io/en/atlas/) 1.2.17.

> **Only test systems you are authorized to test.** The tool takes exactly one
> address per run, with no ranges, prefixes or lists. That is deliberate.
> Running it against hosts you do not own or have written permission to assess
> may be illegal where you are.

## The bug

When netfilter connection tracking (`nf_conntrack`) is active for IPv6, the
kernel reassembles fragments early (PREROUTING, in `nf_ct_frag6_gather()`), so
that the firewall sees whole packets. Before the fix, that code set the skb's
transport-header offset to the Fragment header, and `nf_ct_frag6_reasm()` ended
with `skb_reset_transport_header()`. After the 8-byte Fragment header was
removed, the transport header therefore pointed at the first byte *after* it.

That is harmless when the Fragment header comes directly after the IPv6
header. It goes wrong when another extension header, such as Destination
Options (next header 60), **precedes** the Fragment header. The IPv6 input path
reads "next header = 60" and hands the packet to the Destination Options
handler, but the transport header already points at the upper-layer header,
so the stack parses the upper-layer header (TCP, ICMPv6, ...) *as if it were*
a Destination Options header. The upstream commit message puts it this way:
"nf_ct_frag6_reasm() resets the transport header to the fragment header, this
is confusing the stack in case an IPv6 extension header precedes the fragment
header" ([CVE record][cve]).

The reporters (Ryosuke Iwahashi, Ikotas Labs) turned that disagreement between
what the firewall evaluated and what the TCP stack delivered into a host
firewall bypass. On Ubuntu 24.04 they reached an OpenSSH port that an
`ip6tables` rule blocked ([Ikotas Labs][ikotas]). Their stated conditions:
IPv6 fragments must reach an unpatched host, connection tracking must reassemble
them, and the firewall must allow some traffic (for example ICMPv6 or
established/related). The service's own authentication still applies.

* Introduced by `6aafeef03b9d` ("netfilter: push reasm skb through instead of
  original frag skbs"), Linux **3.13**, also backported to 3.10.23 and 3.12.4
  ([CVE record][cve]).
* Fixed upstream by `e048a66805d8` ("netfilter: nf_conntrack_reasm: do not set
  transport header to fragment header"), Linux 7.4 ([commit][fix]).

### Fixed kernel versions

From the kernel CNA's CVE record ([CVE-2026-157642][cve], published
2026-12-22):

| Stable line | First fixed release | Stable commit |
|---|---|---|
| 6.6.y  | 6.6.166 | one of the four stable backports below |
| 6.12.y | 6.12.123 | |
| 6.18.y | 6.18.69 | |
| 7.3.y  | 7.3.10 | |
| mainline | 7.4 | `e048a66805d89abb1694a6cdb3353a0ec2322792` |

Stable backports listed in the record: `3a1ec21f0975`, `d2335c72c2e8`,
`5b1d2f824379`, `860c980366b5`. Each carries `[ Upstream commit e048a668... ]`.

As of 2026-12-30 the record lists **no fix for the 5.10, 5.15 or 6.1 stable
lines**. Distribution kernels carry their own version numbers and backports,
so check **your distribution's advisory**, not `uname -r` against the table
above. Snapshot on 2026-12-30:

* **Debian** ([tracker][debian]): bookworm (6.1.176-1, security 6.1.196-1) and
  trixie (6.12.117-1, security 6.12.122-1) vulnerable; fixed in unstable 7.3.10-1.
* **Ubuntu** ([CVE page][ubuntu]): noble fix pending (6.8.0-166.166); jammy,
  focal, bionic and xenial "needed".
* **Red Hat** ([CVE page][redhat]): RHEL 6 to 10 kernel (and kernel-rt) "Affected",
  no fix released yet. Red Hat rates it Important, CVSS 3.1 7.6
  (`AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:H`, draft).
* **NVD** ([entry][nvd]): received, not yet analysed (no NVD score).

## How the check works

The kernel answers this question by itself. The tool sends three **controls**
and then one **probe**, each an ICMPv6 Echo Request carrying a random per-run
marker:

| Step | Packet(s) | Layout | Size |
|---|---|---|---|
| C1 | 1 | `IPv6(nh 58) \| ICMPv6 echo` | 104 B |
| C2 | 1 | `IPv6(nh 60) \| DestOpts(PadN, nh 58) \| ICMPv6 echo` | 112 B |
| C3 | 2 | `IPv6(nh 44) \| Fragment(nh 58) \| 32 B of the echo` | 80 B each |
| P  | 2 (+2 resend if silent) | `IPv6(nh 60) \| DestOpts(PadN, nh 44) \| Fragment(nh 58) \| 32 B of the echo` | 88 B each |

C1 shows there is an IPv6 path. C2 shows a Destination Options header passes.
C3 shows fragments pass. If any control goes unanswered, the run stops and
**the probe is never sent**.

The probe puts the Destination Options header **before** the Fragment header:

```
probe, fragment 1 of 2                     after conntrack reassembly
+------------------------------+  0        +------------------------------+  0
| IPv6         next hdr 60     |           | IPv6         next hdr 60     |
+------------------------------+ 40        +------------------------------+ 40
| DestOpts     next hdr 44     |           | DestOpts     next hdr 58     |
|  PadN(4)                     |           |  PadN(4)                     |
+------------------------------+ 48        +------------------------------+ 48  <- ICMPv6 type byte
| Fragment     next hdr 58     |           | ICMPv6 Echo Request (64 B)   |
|  offset 0, M=1, id X         |           |  type 128  code 0            |
+------------------------------+ 56        |  cksum 0x0100                |
| ICMPv6 echo, bytes 0..31     |           |  id 0x0102  seq 0x0000       |
+------------------------------+ 88        |  marker + data               |
                                           +------------------------------+ 112
```

The probe's ICMPv6 checksum, identifier and sequence are chosen (a data word
compensates, so the checksum is still *correct*) so that the first 8 bytes of
the ICMPv6 header, read as a Destination Options header, are:

```
80        next header = 128 (no such protocol)
00        header length = 0  ->  8 bytes
01 00     PadN, length 0      (checksum 0x0100)
01 02     PadN, length 2      (identifier 0x0102)
00 00     the 2 padding bytes (sequence 0)
```

That is valid padding, so a vulnerable kernel accepts the bogus header and
moves on to "protocol 128". That protocol does not exist, so it answers the
way RFC 8200 requires:

* **Vulnerable kernel with conntrack IPv6 defrag active:** ICMPv6 **Parameter
  Problem, code 1** (unrecognized Next Header), **pointer 48**, quoting the
  *reassembled* packet: no Fragment header left, the Destination Options next
  header rewritten to 58. Offset 48 is the ICMPv6 type byte. No correctly
  parsing stack treats that byte as a next-header field.
* **Fixed kernel, or no conntrack defrag:** an ordinary **Echo Reply**. The fix
  touches only `net/ipv6/netfilter/nf_conntrack_reasm.c`. Without conntrack
  defrag the kernel's regular IPv6 reassembly handles the packet, and
  vulnerable lab kernels answered the probe correctly that way.

The verdict is `VULNERABLE-BEHAVIOUR` only when **all** of these hold: every
control got the exact Echo Reply, the probe got exactly that Parameter Problem
from the target's own address, the quote is the reassembled packet, the
checksums verify, and the hop limits fit a Linux host (initial 64). Any other
answer is `INCONCLUSIVE`: pointer 40, code 2, a quote that still holds the
Fragment header, a router's answer, a Windows or network-device hop limit, an
echo *and* an error, a truncated or mangled reply, or silence.

The tool also reads its **own outgoing packets** back from the wire (Linux
AF_PACKET `ETH_P_ALL`; Windows a second Npcap handle). A scanner host that runs
conntrack itself (Docker, firewalld) reassembles and refragments outgoing
fragments in LOCAL_OUT. The tool accepts a copy that differs only in the
Fragment identification, which is what that refragmentation produces. Any
other rewrite makes the run a local failure, never a claim about the target.

## Verdicts

| Verdict | Exit | Meaning |
|---|---|---|
| `VULNERABLE-BEHAVIOUR` | 3 | The kernel shows the pre-fix parser state **with conntrack IPv6 defrag active**. Patch it. |
| `NOT-OBSERVED` | 0 | The probe got an Echo Reply: the kernel is **fixed OR conntrack IPv6 defrag is not active**. This is **not "safe"**. A vulnerable kernel answers the same way until a stateful rule (`ct state`, `-m conntrack`, Docker, firewalld, kube-proxy, ...) turns defrag on. Confirm the kernel against your vendor advisory. |
| `INCONCLUSIVE` | 4 | Nothing can be claimed: no IPv6 path, fragments or extension headers filtered, probe silent, an unexpected answer, or a non-Linux host. |
| (not tested) | 1 | Local failure: no raw-socket privilege, no route, Npcap missing, this host rewrote the probe. |
| (usage) | 2 | Bad arguments. |

## Requirements

* **Linux:** `CAP_NET_RAW` (or root). Uses an `IPPROTO_RAW` IPv6 socket to send
  and an `AF_PACKET` socket to receive.
* **Windows** (see [Windows status](#windows-status)): [Npcap](https://npcap.com/)
  installed (not bundled; its own license applies), run as Administrator.
* IPv6 reachability to the target: the same L2 segment (link-local with a zone,
  or a global/ULA address) or a routed path that passes fragments and
  extension headers.
* Go 1.26+ to build. The only dependency is `golang.org/x/sys`.

## Build

```bash
git clone <repo-url> nfreasm6-check && cd nfreasm6-check
go build -trimpath -o nfreasm6-check ./cmd/nfreasm6-check
# Linux: grant the capability instead of running as root
sudo setcap cap_net_raw+ep ./nfreasm6-check
# Windows (from Linux or Windows)
GOOS=windows GOARCH=amd64 go build -trimpath -o nfreasm6-check.exe ./cmd/nfreasm6-check
```

## Usage

```bash
# a global or ULA address
nfreasm6-check -dst 2001:db8:10::25

# a link-local address needs its zone (interface name or index)
nfreasm6-check -dst fe80::5054:ff:fe12:3456%eth0
nfreasm6-check.exe -dst fe80::5054:ff:fe12:3456%6      # Windows: interface index

# show the egress (interface, source, next hop) and exit: sends nothing
nfreasm6-check -dst 2001:db8:10::25 -route-only

# machine-readable result, plus the packets as pcap for your report
nfreasm6-check -dst 2001:db8:10::25 -format json -pcap run.pcap
```

Example output (vulnerable lab host):

```
target  fd00:1::2 (from fd00:1::1), 6 packets sent
  control-plain-echo (1 pkt): echo-reply from fd00:1::2 hlim 64
  control-destopts-echo (1 pkt): echo-reply from fd00:1::2 hlim 64
  control-fragmented-echo (2 pkt): echo-reply from fd00:1::2 hlim 64
  probe-destopts-before-fragment (2 pkt): param-problem code 1 pointer 48 from fd00:1::2 hlim 64 (quote nh 60, destopts nh 58, frag false)
verdict VULNERABLE-BEHAVIOUR
reason  all three controls were answered with Echo Replies, and the reassembled probe was answered with ICMPv6 Parameter Problem code 1 ...
```

Flags: `-dst` (required), `-format text|json`, `-pcap FILE`, `-dump FILE` (plan
and packets as JSON, replayable as a test fixture), `-timeout` (wait per step,
500ms to 10s, default 2s), `-route-only`, `-version`.

## Safety

* At most 8 packets per run, each at most 112 bytes. This is enforced twice:
  by the run sequence and by a transport wrapper that refuses packet 9 or a
  113-byte packet (`nfreasm6.Limit`).
* Both fragments of every fragmented packet are always sent, so no
  half-filled reassembly queue is left on the target.
* Steps are paced: 250 ms between steps (the two fragments of a packet go back
  to back) and up to 2 s of waiting for each answer. There is no flood and no
  retry beyond one probe resend when the probe got no answer at all.
* One target per run. Prefixes, ranges, lists, host names, multicast,
  loopback and this host's own addresses are refused.
* On the vulnerable path the target does ordinary, bounds-checked option
  parsing of a small, complete packet and sends one ICMPv6 error. In the lab,
  vulnerable targets logged nothing in `dmesg`, left no fragment-queue residue
  (`FRAG6 inuse 0`) and held only ordinary ICMPv6 echo conntrack entries.

## Limitations

* **IPv6 only.** A host reachable only over IPv4 cannot be checked (the bug is
  in IPv6 reassembly).
* **Reachability:** fragments and extension headers must reach the target.
  Many networks drop IPv6 fragments or extension headers. The controls detect
  that and the result is `INCONCLUSIVE`, never a false "fixed".
* **Middleboxes that reassemble:** a firewall, load balancer or NAT64 in the
  path that reassembles IPv6 itself delivers whole packets to the target, so
  the target's own conntrack never sees the fragment layout. That masks the
  bug (`NOT-OBSERVED`, or `INCONCLUSIVE` if it drops the combination). The
  answer then describes the path, not the host. Test from the same segment
  where you can.
* **`NOT-OBSERVED` is not "patched".** See above. A credentialed check of the
  kernel package against the vendor advisory is the authoritative answer.
* **The scanner host's own netfilter:** if it rewrites the probe beyond the
  Fragment identification, the run reports a local failure.
* Only the host's own input path is measured. The tool makes no claim about
  traffic the host forwards (routers, container bridges).

## Verify locally

Without privileges, replay the 21 live lab captures and run the simulated
target:

```bash
go test ./...
go test -v -run TestLabCapturesDecide ./nfreasm6
```

`nfreasm6/testdata/lab/` holds the plan and every packet of runs captured
against mainline 6.12.122 (vulnerable) and 6.12.123 (fixed), 6.18.68 and
6.18.69, and Ubuntu 6.8.0-155-generic (vulnerable). They cover conntrack on
(nftables `ct state` and `ip6tables -m conntrack`) and off, conntrack modules
loaded without a stateful rule, a scanner host whose own conntrack refragments,
a cold neighbour cache, and five filtering setups on the target. The lab used
isolated point-to-point links with ULA addresses (`fd00:1::/64`,
`fd00:2::/64`) only.

With root, check **the kernel you are running** using two network namespaces on
one machine. Nothing leaves the host. Both namespaces share one kernel, and
conntrack defrag is enabled per namespace by the stateful rule, so the
"target" namespace behaves like a separate host running your kernel:

```bash
sudo ip netns add nfr-a && sudo ip netns add nfr-b
sudo ip link add nfr0 netns nfr-a type veth peer name nfr1 netns nfr-b
sudo ip -n nfr-a addr add fd00:99::1/64 dev nfr0 nodad
sudo ip -n nfr-b addr add fd00:99::2/64 dev nfr1 nodad
sudo ip -n nfr-a link set nfr0 up && sudo ip -n nfr-b link set nfr1 up

# conntrack IPv6 defrag ON in the "target" namespace
sudo ip netns exec nfr-b nft add table inet t \
  '{ chain input { type filter hook input priority 0; policy accept; ct state established,related accept; } }'
sudo ip netns exec nfr-a ./nfreasm6-check -dst fd00:99::2   # vulnerable kernel: VULNERABLE-BEHAVIOUR

# and OFF: a vulnerable kernel now answers NOT-OBSERVED too
sudo ip netns exec nfr-b nft flush ruleset
sudo ip netns exec nfr-a ./nfreasm6-check -dst fd00:99::2

sudo ip netns del nfr-a && sudo ip netns del nfr-b
```

## Windows status

The Npcap transport (`nfreasm6/transport_windows.go`) takes the interface,
source and next hop only from `GetBestRoute2` for the destination, never from a
"default adapter". It refuses when the route, the adapter table and the Npcap
devices disagree, which matters on a dual-homed host where each link has its
own `fe80::/64`. It resolves the next hop's MAC with `ResolveIpNetEntry2`
(ordinary neighbour discovery) and loads `wpcap.dll` only by absolute path
from `System32\Npcap` or `System32`.

The same transport code gave the same verdicts as the Linux transport in a
real-target A/B test: Ubuntu 6.8.0-155 with conntrack on (`VULNERABLE-BEHAVIOUR`),
mainline 6.12.123 with conntrack on (`NOT-OBSERVED`), and Ubuntu 6.8.0-155 with
the ruleset flushed (`NOT-OBSERVED`). This standalone build is compiled, vetted
and unit-tested for Windows (egress selection, frame decoding). It has not yet
been run end to end on Windows **as this repository**. Treat Windows as
preview in v0.1.

## Credits and references

* Reported by Ryosuke Iwahashi (Ikotas Labs). Fix by Pablo Neira Ayuso, "heavily
  based on patch by Ryosuke Iwahashi" ([commit][fix]).
* This tool and its lab captures are original work by SafeByte Consulting. No
  third-party proof-of-concept code is included or was used.

[cve]: https://www.cve.org/CVERecord?id=CVE-2026-157642
[nvd]: https://nvd.nist.gov/vuln/detail/CVE-2026-157642
[fix]: https://git.kernel.org/stable/c/e048a66805d89abb1694a6cdb3353a0ec2322792
[redhat]: https://access.redhat.com/security/cve/CVE-2026-157642
[ubuntu]: https://ubuntu.com/security/CVE-2026-157642
[debian]: https://security-tracker.debian.org/tracker/CVE-2026-157642
[ikotas]: https://ikotaslabs.com/en/news/2026-12-28

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
Copyright 2026 SafeByte Consulting S.R.L.
