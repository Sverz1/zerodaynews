# Snapshot locale PoC · ikow/nginx2root-poc

- URL originale: https://github.com/ikow/nginx2root-poc
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

<p align="center"><img src="docs/cover.svg" alt="nginx2root: nginx HTTP/2 to Linux host-root research" width="100%"></p>

# nginx2root — nginx HTTP/2 RCE to Linux Host Root

**CVE-2026-123007 · CVE-2026-64564 / SCTPhantom · nginx security research · Linux container escape**

Public research companion for **nginx2root**: an nginx HTTP/2 flow-control accounting PoC, a pinned vulnerable-versus-patched Docker lab, read-only inventory, detection rules, and a documented full-chain verification record. The complete nginx-to-shell / host-root implementation is included inline in the paid section of the published article; it is not hidden somewhere in this repository.

**Author:** [Qi Deng](https://github.com/ikow) · **Write-up:** [nginx2root: From nginx HTTP/2 RCE to a Verified Linux Host-Root Shell](https://qideng.substack.com/p/nginx2root-from-nginx-http2-rce-to) · **Related:** [PHP2Shell](https://github.com/ikow/php2shell-poc) / [Java4Shell](https://github.com/ikow/java4shell-poc)

## Start Here

| Goal | Start here |
| --- | --- |
| Read the end-to-end research write-up | [Published Substack article](https://qideng.substack.com/p/nginx2root-from-nginx-http2-rce-to) |
| Understand the vulnerabilities and chain | [Technical analysis](details/ANALYSIS.md) |
| Reproduce the public accounting oracle | [PoC guide](poc/README.md) |
| Run the real nginx comparison lab | [Environment guide](env/README.md) |
| Inventory versions and HTTP/2 exposure | [Scanner](scanner/README.md) |
| Deploy detection and understand its limits | [Suricata and Sigma rules](detection/README.md) |
| Check what was actually demonstrated | [Verification record](details/VERIFICATION.md) |
| Review upstream advisories and attribution | [Primary sources](details/SOURCES.md) |

## CVEs and First Fixes

| Stage | Vulnerability | Upstream affected range | First upstream fixes |
| --- | --- | --- | --- |
| nginx → nginx worker | **CVE-2026-123007** — HTTP/2 memory corruption | 1.9.5–1.31.8, excluding fixed stable releases | **1.30.7**, **1.31.9** |
| Container process → Linux host | **CVE-2026-64564** — SCTP use-after-free, also called **SCTPhantom** | Linux 2.6.25 onward, subject to branch/vendor fixes and SCTP reachability | **5.10.265**, **5.15.216**, **6.1.183**, **6.6.148**, **6.12.101**, **6.18.42**, **7.1.6**, **7.2** |

These are first-fixed baselines, **not a claim that those historical releases are the latest or appropriate production upgrade**. Use a currently supported, patched vendor release and check vendor backports. Sources: [nginx advisory](https://nginx.org/en/security_advisories.html), [Linux CNA record](https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/2026/64xxx/CVE-2026-64564.json), [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-64564).

## Quick Start

Run from this repository's root. Docker Engine and Docker Compose are required. The target images remain `linux/amd64`; use native Linux/amd64 for the most comparable target behavior.

```bash
docker compose -f env/compose.yaml build probe
docker compose -f env/compose.yaml up -d vulnerable patched
docker compose -f env/compose.yaml run --rm --no-deps probe \
  --insecure https://vulnerable
docker compose -f env/compose.yaml run --rm --no-deps probe \
  --insecure https://patched
docker compose -f env/compose.yaml down
```

The lab publishes nginx only at `127.0.0.1:19443` and `127.0.0.1:19444`. It uses the real, digest-pinned nginx images and their existing static page; no vulnerable server implementation is substituted. The probe stops after the accounting oracle. It does **not** send the large signed-window amplifier, disclose heap memory, execute a command, or invoke the Linux kernel exploit. See the [PoC guide](poc/README.md) for exit codes and calibration requirements.

For a non-exploiting inventory:

```bash
python3 scanner/scan.py --nginx-version 1.31.8 \
  --kernel-release 6.12.95+deb13-amd64
python3 scanner/scan.py --target https://127.0.0.1:19443 --insecure
python3 env/check_host.py
```

## What Is Proven?

The private reference run reached an nginx worker as UID/GID 101, delivered a checksum-verified second stage, and established a live host-root PTY on **December 3, 2026 at 00:29 UTC**. The host reported Linux `6.12.95+deb13-amd64`, PID 1 `systemd`, and matching initial namespace identities. See [verification](details/VERIFICATION.md) for the evidence standard and environment fingerprints.

The tested container was already privileged and permitted the required namespace operations. This is **not** a claim that every nginx container is escapable, that a banner proves RCE, or that a container-local `uid=0` proves host root. The public two-container lab reproduces the HTTP/2 accounting stage only.

## Public and Paid Material

| Public repository | Paid section of the article |
| --- | --- |
| Root-cause explanation and upstream references | Complete nginx-to-shell client and target profile |
| Bounded accounting-only PoC | Full-chain runner and checksum-verified payload delivery |
| Real vulnerable/patched nginx lab | Kernel-specific Stage 2 and live PTY handoff |
| Inventory, detection, mitigation, tests | Reproduction/troubleshooting notes and source manifest |
| Curated verification summary | Complete inline source reconstruction, not raw private run evidence |

The upstream vulnerabilities and original research are already public. The [published article](https://qideng.substack.com/p/nginx2root-from-nginx-http2-rce-to) covers this project's verified integration and reproducibility work, not exclusive ownership of a CVE. Its paid section includes the important exploit code and a copyable script that reconstructs all 46 reviewed source files plus `SHA256SUMS`; no separate source-package download is required. No paid archive or full-chain code is stored in Git history, releases, or public CI artifacts.

## Repository Layout

```text
details/       Root cause, verified scope, primary sources
poc/           Accounting-only HTTP/2 client and runtime image
env/           Pinned nginx comparison lab and host inventory
scanner/       Read-only version and TLS/ALPN inventory
detection/     Suricata and Sigma rules with deployment notes
docs/          Original publication artwork
tests/         Protocol, inventory, rule, and release-boundary tests
tools/         Public file allowlist and release checks
```

## Validation

```bash
python3 -m pip install -r tests/requirements.txt
python3 -m unittest discover -s tests -v
python3 tools/check_public_release.py
docker compose -f env/compose.yaml config --quiet
```

With the lab running, `python3 tools/test_lab.py` repeats both real controls. The GitHub Actions workflow runs offline checks and a pinned Suricata engine test; its optional manual live-comparison job runs the actual nginx PoC.

The release check audits the current Git index and worktree against an explicit file allowlist, rejects private artifact paths and symlinks, and checks for common credential markers. It does not replace a review of repository history or subscriber access controls.

## Credits and License

Original vulnerability research: **Stephen Fewer / Rapid7** for the nginx issue and **Tencent Matrix** for SCTPhantom. See [sources](details/SOURCES.md) and [NOTICE.md](NOTICE.md). Original files in this public repository use the [MIT license](LICENSE); linked third-party research retains its own terms.
