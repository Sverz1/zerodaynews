# Snapshot locale PoC · koalstingkdelaney-gif/ghostcorp-carel-boss-mitigation

- URL originale: https://github.com/koalstingkdelaney-gif/ghostcorp-carel-boss-mitigation
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# GhostCorp CAREL boss Remediation Kit — CVE-2026-149358

A free, public remediation kit for **CVE-2026-149358** (CVSS 4.0
**9.3**, CWE-1391), the predictable-credentials flaw in CAREL
**boss** range supervisors — the units that supervise, monitor,
and connect refrigeration and HVAC plants.

The boss firmware contains a **built-in privileged service account
whose credentials can be predicted**. Anyone who can reach the
device's web management interface can log in with full privileges —
no password guessing, no user interaction. CAREL states in its
advisory (Security Advisory **26073**, December 21, 2026) that
**exploitation was observed in November 2026**. CISA added the CVE
to the Known Exploited Vulnerabilities (KEV) catalog on
**December 29, 2026**, with a federal due date of January 1, 2027
and **forensic triage required**.

## Affected products

| Product | Affected | Fixed in |
|---|---|---|
| boss | All versions before Service Pack **1.15.0** | Service Pack 1.15.0 (released April 10, 2026) |
| boss one | All versions before Service Pack **1.15.0** | Service Pack 1.15.0 |
| boss micro | All versions before Service Pack **1.15.0** | Service Pack 1.15.0 |
| boss mini | All versions before Service Pack 1.15.0 **hotfix 20260501** | Service Pack 1.15.0 **with hotfix 20260501** (released May 26, 2026) |

Software release **2.x** of the boss products is **not affected**.

### ⚠️ The trap: boss mini "1.15.0" is not enough

On **boss mini**, the version string alone will lie to you. A mini
running "Service Pack 1.15.0" **without hotfix 20260501** is still
vulnerable. The check is not done until you have confirmed the
**hotfix identifier** as well as the service pack level — on the
mini, and only on the mini, the two are separate numbers.

## Why this kit exists — what the vendor patch does not do

The fixed service packs have existed since April/May 2026, and
installing one closes the flaw. It does **not**:

1. **Evict anyone who already used the account.** The credentials
   were predictable and exploitation was observed in November 2026.
   Every privileged login the device has ever accepted from an
   address you don't recognize has to be treated as a possible
   intruder until cleared — and CAREL warns explicitly that
   **reviewing the logs and finding nothing cannot rule out a
   compromise**.
2. **Reach the people who actually run these devices.** boss
   supervisors are commonly installed and serviced by refrigeration
   and HVAC contractors, not IT security teams. The vendor advisory
   is a PSIRT PDF (TLP:CLEAR) behind a document portal; the
   one-page version of "check the hotfix number, save the logs
   first, here's how to tell if you were hit" did not exist.
3. **Make the recovery path findable.** CAREL's compromise
   procedure (evidence export → factory reset → reconfigure →
   update) is sound but buried in the advisory's response section.
   This kit puts it in order, with the checks in between.

This kit closes those gaps with an ordered runbook: **restrict the
exposure, copy the evidence, hunt for compromise, patch, then
verify — including the hotfix number.**

## Contents

- **`REMEDIATION.md`** — the full runbook, in the correct order,
  built from CAREL Security Advisory 26073 (v1.1, December 22,
  2026) and CISA's KEV entry.
- **`hunt-checklist.md`** — a standalone one-page compromise
  checklist a service technician or site IT contact can work
  through in under an hour.
- **`notify-email.md`** — the notification drafted for CAREL PSIRT
  offering this kit as a free public resource. **Draft only — not
  sent.**

## Who this is for

Anyone responsible for a CAREL boss, boss one, boss micro, or boss
mini supervisor — site IT, facilities, and the refrigeration/HVAC
service contractors who maintain them — especially where the
supervisor's web interface is reachable over a network. No cost, no
signup, no strings.

## Scope and honesty notes

- This kit is **defensive only**: containment, evidence
  preservation, compromise hunting, patching, and verification. It
  contains no exploit material, and it does not state the built-in
  account's credentials — only that they are predictable, per the
  vendor.
- Only CAREL's service packs fix the flaw itself. This kit does
  not replace the vendor patch — it makes sure the patch is
  actually the fixed build (hotfix included) and that a device
  already visited by an attacker is found, not papered over.
- **Coordinate with site operations before restricting network
  access or resetting a device.** These supervisors run live
  refrigeration and HVAC plant; CAREL's own guidance is to make
  access changes in coordination with site operations.
- Sources: CAREL Security Advisory 26073 (December 21, 2026;
  v1.1 December 22, 2026); CAREL Security Hardening Guide rel. 2.2
  (compromise assessment, Part A/B §5, as referenced by the
  advisory); CISA KEV entry for CVE-2026-149358 (added December
  29, 2026).

Built and published by **GhostCorp** (ghostcorpnet.com) as a public
service.
