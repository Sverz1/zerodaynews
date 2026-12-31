# Snapshot locale PoC · koalstingkdelaney-gif/ghostcorp-papercut-mitigation

- URL originale: https://github.com/koalstingkdelaney-gif/ghostcorp-papercut-mitigation
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# GhostCorp PaperCut NG/MF Remediation Kit — CVE-2026-160619 / CVE-2026-160620 chain

A free, public remediation kit for the December 2026 **PaperCut NG/MF**
vulnerability chain — seven vulnerabilities, two rated **9.2 Critical**,
that attackers chained together to run code on internet-facing print
servers.

## The vulnerabilities

PaperCut's security bulletin of **December 29, 2026** lists seven flaws
in PaperCut NG and MF. Attackers chained **up to four** of them, across
multiple steps, to reach remote code execution on the Application
Server. PaperCut has received reports of a small number of **targeted
attacks on internet-facing servers**, and says it has not established
that every listed flaw was used.

| CVE | Score (CVSS 4.0, vendor) | What it allows |
|---|---|---|
| CVE-2026-160619 | 9.2 Critical | MF: code execution through unsafe Java deserialization in a device integration — unauthenticated, given network access and the ability to place a crafted file in a sensitive location |
| CVE-2026-160620 | 9.2 Critical | NG/MF: privilege escalation — a registered username that normalizes to an administrator's name can gain administrator rights |
| CVE-2026-160621 | 7.5 High | MF: code execution through card-number conversion scripts on installs upgraded from before 22.1.1 that kept a legacy setting |
| CVE-2026-160616 | 7.1 High | NG/MF: a non-privileged user can change restricted settings and remove security controls |
| CVE-2026-160617 | 7.1 High | MF: reading sensitive settings values |
| CVE-2026-150054 | 6.3 Medium | NG/MF: predictable Release Station tokens — view/redirect/cancel held jobs, create internal accounts where internal user management is on |
| CVE-2026-160618 | 5.9 Medium | MF: file write through scan-to-folder actions |

- **CISA added four PaperCut flaws to the KEV catalog on
  December 30, 2026**: CVE-2026-94182 (from the December 10 bulletin)
  and CVE-2026-160619 with federal due date **January 2, 2027**, and
  CVE-2026-160616 and CVE-2026-160618 with due date **January 13,
  2027**.
- PaperCut released the fixes — **26.0.8 and 25.0.15** — on
  **December 28, 2026** and warns that attackers can turn a published
  fix into a working attack within 24–48 hours.

## Affected products

| You run | Install |
|---|---|
| NG/MF 26.x up to 26.0.7 | **26.0.8** — including if you applied the December 10 bulletin (26.0.7 does **not** fix this chain) |
| NG/MF 25.x up to 25.0.14 | **25.0.15**, or move to 26.0.8. On Linux/macOS, prefer 26.0.8: 25.0.15 omits the December 10 Print Provider fixes |
| NG/MF 24.x or earlier | **No fix on your branch** — move to 26.0.8 |

All versions on Windows, Linux, and macOS are affected. **Not
affected:** PaperCut Hive, Pocket, Mobility Print, and Print Deploy.

### ⚠️ The trap versions

**26.0.7 and 25.0.14 look current — they are the December 10 security
release — and they do not fix this chain.** A server patched two weeks
ago still needs 26.0.8 / 25.0.15.

## Why this kit exists — what the upgrade does not do

PaperCut is explicit, and this kit is built around its own warnings:

1. **Upgrading does not remove an attacker.** PaperCut directs every
   customer to check every server for signs of compromise — including
   servers already upgraded and servers not reachable from the
   internet.
2. **Evidence goes first.** If compromise is suspected, PaperCut's
   guidance is to preserve the current backups and start incident
   response before changing the server.
3. **The upgrade has prerequisites that bite.** Release Stations on
   separate computers stop connecting after the upgrade unless the
   December 10 hardening steps were completed first — plan them as
   one job.

This kit orders the work: **close the exposure, copy the evidence,
hunt for compromise, patch, then verify against the pre-patch state.**

## Contents

- **`REMEDIATION.md`** — the full runbook, in the correct order, built
  from PaperCut's December 29, 2026 security bulletin.
- **`hunt-checklist.md`** — a standalone one-page compromise checklist
  built on the bulletin's indicators and the flaws' mechanics.

## Scope and honesty notes

- This kit is **defensive only**: containment, evidence preservation,
  compromise hunting, patching, and verification. No exploit material.
- Only PaperCut's signed releases fix these flaws. This kit does not
  replace the upgrade — it makes sure the upgrade leaves you with a
  clean server.
- PaperCut publishes specific indicators (an IP address and log
  messages) in its bulletin; the bulletin is the authoritative,
  updatable source for those, and this kit points to it rather than
  copying values that may change.
- Sources: PaperCut NG/MF Security Bulletin (December 29, 2026);
  PaperCut NG/MF Security Bulletin (December 10, 2026); CISA KEV
  entries (December 30, 2026).

Built and published by **GhostCorp** (ghostcorpnet.com) as a public
service.
