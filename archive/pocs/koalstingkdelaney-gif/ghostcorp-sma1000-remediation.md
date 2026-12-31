# Snapshot locale PoC · koalstingkdelaney-gif/ghostcorp-sma1000-remediation

- URL originale: https://github.com/koalstingkdelaney-gif/ghostcorp-sma1000-remediation
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# GhostCorp SMA 1000 Remediation Kit — CVE-2026-152654

A free, public remediation kit for the SonicWall SMA 1000 authentication
bypass vulnerability **CVE-2026-152654** (CVSS 9.8).

## The vulnerability

CVE-2026-152654 is an authentication bypass in the management console REST
API of SonicWall SMA 1000 appliances (CWE-288: authentication bypass using
an alternate path or channel). Anyone who can reach the management
interface can read the appliance's configuration and change its security
settings **without a password**. Where SSH is also reachable, the flaw can
lead to full takeover of the appliance.

- Disclosed by SonicWall on **December 17, 2026** (advisory
  **SNWLID-2026-0024**); the flaw was credited to Vlad Stolyarov of
  Anthropic's Defense Threats team.
- Added to CISA's Known Exploited Vulnerabilities (KEV) catalog on
  **December 28, 2026**, based on evidence of active exploitation.
- CISA remediation deadline for US federal civilian agencies:
  **December 31, 2026**, with **forensic triage required** under Binding
  Operational Directive (BOD) 26-04 — agencies must check for compromise,
  not just patch.

## Affected products

| Product | Affected firmware | Fixed in |
|---|---|---|
| SMA 1000 — models **6210, 7210, 8200v** (incl. virtual, all hypervisors) | 12.4.x, **12.4.3-03670 (platform-hotfix) and older** | **12.4.3-04052 (platform-hotfix) or later** |

Not affected: SMA 1000 on the 12.5.0 firmware branch, the SMA 100 series,
and the SSL VPN built into SonicWall firewalls.

### ⚠️ The trap version

**12.4.3-03670 was the "fixed" version for a different set of flaws in
October 2026 — and it is itself vulnerable to CVE-2026-152654.** If your
appliance was last updated in October and shows 12.4.3-03670, it looks
patched and is not. Only **12.4.3-04052 or later** closes this hole.

## Why this kit exists — what the vendor patch does not do

SonicWall's firmware fix (12.4.3-04052, available since December 17, 2026)
closes the vulnerability. It does **not**:

1. **Remove anything an attacker already planted.** The hotfix does not
   undo changes made before it was installed — added SSH keys, rogue admin
   accounts, or altered settings survive the patch.
2. **Preserve evidence.** Patching and rebooting can destroy the logs and
   artifacts needed to tell whether the appliance was already compromised.
   CISA's guidance is explicit: collect evidence before remediation where
   possible.
3. **Verify the box is clean afterward.** A version number on a status
   page proves the firmware changed — not that the configuration is
   trustworthy.

This kit closes those three gaps with an ordered runbook: **close the
exposure, copy the evidence, hunt for compromise, patch, then verify
against the pre-patch state.**

## Contents

- **`REMEDIATION.md`** — the full runbook, in the correct order, built from
  SonicWall advisory SNWLID-2026-0024 and CISA BOD 26-04 guidance.
- **`hunt-checklist.md`** — a standalone one-page indicators-of-compromise
  checklist an admin can work through in under an hour.
- **`notify-email.md`** — the notification sent to SonicWall PSIRT and CISA
- **`system/v2/`** — the Universal Zero-Day / KEV Remediation System v2: a runnable orchestrator that automates this pipeline (intake → find → close → copy → hunt → patch → verify → report) for any KEV-class vulnerability.
  offering this kit as a free public resource.

## Who this is for

Any SMA 1000 administrator — enterprise, MSP, or federal IT team — working
against the December 31, 2026 deadline. No cost, no signup, no strings.

## Scope and honesty notes

- This kit is **defensive only**: containment, evidence preservation,
  compromise hunting, patching, and verification. It contains no exploit
  material.
- Only SonicWall's signed firmware can fix the flaw itself. This kit does
  not replace the vendor patch — it makes sure the patch actually leaves
  you with a clean appliance.
- Sources: SonicWall advisory SNWLID-2026-0024 (December 17, 2026); CISA
  KEV entry for CVE-2026-152654 (added December 28, 2026); CISA BOD 26-04
  implementation guidance.

Built and published by **GhostCorp** (ghostcorpnet.com) as a public
service.
