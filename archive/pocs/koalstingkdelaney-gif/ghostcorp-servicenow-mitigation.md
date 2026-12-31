# Snapshot locale PoC · koalstingkdelaney-gif/ghostcorp-servicenow-mitigation

- URL originale: https://github.com/koalstingkdelaney-gif/ghostcorp-servicenow-mitigation
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# GhostCorp ServiceNow Remediation Kit — CVE-2026-138442 (AI Platform sandbox escape)

A free, public remediation kit for **CVE-2026-138442**, the critical
script-sandbox escape in the **ServiceNow AI Platform** that lets an
unauthenticated attacker execute arbitrary code on an affected
instance (CVSS 4.0 **9.3**, vendor-rated; CWE-470, unsafe reflection).

## The vulnerability

ServiceNow disclosed the flaw on **December 17, 2026** in advisory
**KB3241765**. Scripts on the platform run inside a sandbox that is
supposed to limit what they can reach; this flaw lets an
unauthenticated user bypass those restrictions and run arbitrary code
on the instance. ServiceNow **detected limited exploitation before
remediation** and notified the customers it identified as affected.

- **CISA added CVE-2026-138442 to the KEV catalog on December 22,
  2026**, with a federal remediation deadline of **December 25, 2026**
  and **forensic triage required** under BOD 26-04.
- The same advisory fixes two further unauthenticated flaws in the
  same builds, including **CVE-2026-129922** (cross-site scripting,
  CVSS 8.7).
- **There is no workaround.** ServiceNow is explicit: upgrading to a
  fixed build is the only fix.
- ServiceNow has **not** published the affected component, endpoint,
  or request pattern, and — as of December 29, 2026 — neither
  ServiceNow nor CISA had published indicators of compromise for this
  CVE. This kit does not invent any; its hunt section is labeled
  accordingly.

## Who is affected — hosting decides your job

| Hosting | Your situation |
|---|---|
| **ServiceNow-hosted** | ServiceNow deployed the update to the instances it hosts. Nothing for you to install — but confirm your patch level (Step 5) and run the hunt, because exploitation predates the fix. |
| **Self-hosted** | **The patch is your job.** An unpatched self-hosted instance remains fully vulnerable. |
| **Partner-managed** | Confirm in writing who applied the fixed build, and when. "The vendor patched it" is not true for your instance until your partner did it. |

## Fixed builds (per KB3241765)

| Release family | Fixed builds |
|---|---|
| Zurich | Patch 12, 12m, 12a, 12b and 13, each at **W46 or later** (November Patching Program builds include Zurich Patch 12a W48) |
| Australia | Patch 5a, 5b, 6, 6m, 7, 7m and 8, each at **W46 or later**; also 5c, 8m, 9 and 9m |
| Brazil | Patch 2 at **W46 or later**; also 2m and 3 |

The **W number matters**: the CVE record's summary ("before Zurich
Patch 12") reads as if any Patch 12 build is safe. The advisory is
narrower — **Patch 12 at W46 or later**. A build number without its
week number is not verification. ServiceNow's own CVE record also
lists fixed builds for the Yokohama family (Patch 13 Hot Fix 5a per
the CVE record) that the advisory text does not list — Yokohama
customers should confirm their fixed build against KB3241765
directly.

## Why this kit exists — what the update does not do

1. **It does not reach self-hosted instances by itself.** The gap for
   this CVE is not the patch — it's the instances nobody applied it
   to, including partner-managed estates where each side assumed the
   other had acted.
2. **It does not undo pre-patch exploitation.** ServiceNow detected
   exploitation *before* remediation. A fixed build on an instance
   that was used while vulnerable is a patched instance with a history
   — it still needs the hunt.
3. **It does not verify itself.** Patch level, including the W number,
   has to be read off the instance and compared against the advisory —
   Step 5 of this kit.

This kit orders the work: **confirm exposure and build, preserve
evidence, hunt, upgrade, then verify.**

## Contents

- **`REMEDIATION.md`** — the full runbook, in the correct order, built
  from ServiceNow advisory KB3241765 and the CISA KEV entry.
- **`hunt-checklist.md`** — a standalone review checklist. Read its
  honesty note: ServiceNow has published no IoCs for this CVE, so the
  hunt is a structured instance review, not an indicator sweep.

## Scope and honesty notes

- This kit is **defensive only**: exposure confirmation, evidence
  preservation, instance review, upgrading, and verification. No
  exploit material — and no fabricated technical detail: ServiceNow
  has not disclosed the attack mechanics, so this kit doesn't pretend
  to know them.
- Only ServiceNow's fixed builds remediate this flaw. This kit does
  not replace the upgrade.
- Sources: ServiceNow advisory KB3241765 (December 17, 2026, updated
  December 22, 2026); CISA KEV entry for CVE-2026-138442 (added
  December 22, 2026; forensic triage required under BOD 26-04).

Built and published by **GhostCorp** (ghostcorpnet.com) as a public
service.
