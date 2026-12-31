# Snapshot locale PoC · koalstingkdelaney-gif/ghostcorp-halopsa-mitigation

- URL originale: https://github.com/koalstingkdelaney-gif/ghostcorp-halopsa-mitigation
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# GhostCorp HaloPSA Remediation Kit — "Halo2Shell" (CVE-2026-160777 / CVE-2026-160778)

A free, public remediation kit for **Halo2Shell**, the unauthenticated
remote code execution chain against self-hosted **HaloPSA** —
CVE-2026-160777 (CVSS 4.0 **9.3**) and CVE-2026-160778 (CVSS 4.0
**9.2**).

## The vulnerability

On **December 27, 2026**, a working unauthenticated exploit chain for
HaloPSA was published. It starts with a ticket-creation request that
needs no login, and ends — per Huntress's analysis — with code
execution as **SYSTEM** on the Windows server: the chain creates an
all-scope administrator API application, writes files through the
email store, and executes code. Halo confirmed exploitation against
**some unpatched self-hosted instances** on December 28; Huntress's
SOC saw attacks from **08:47 UTC on December 28**, and Lupovis reports
attackers planting cryptocurrency miners through the flaw the same
day.

HaloPSA is the ticketing and PSA platform many MSPs run their business
on. It commonly stores credentials and keys for client systems — one
compromised HaloPSA server can reach many companies.

- **Halo-hosted instances:** Halo patched all of them and brought them
  back online by **06:25 UTC, December 28, 2026**, and reports no
  evidence of compromise there. Hosted customers have nothing to
  patch — this kit is for the self-hosted.
- **Self-hosted instances:** fixed builds are **2.250.115** (stable)
  and **2.264.9** (beta), released December 28; **2.250.116** and
  **2.264.10** followed on December 29.
- Neither CVE was in CISA's KEV catalog as of December 29, 2026;
  VulnCheck lists CVE-2026-160777 in its KEV.

## Affected products

| Deployment | Affected versions | Fixed version |
|---|---|---|
| Self-hosted HaloPSA (stable) | every build before 2.250.115 | **2.250.115** or later (2.250.116 current) |
| Self-hosted HaloPSA (beta) | 2.251.0 – before 2.264.9 | **2.264.9** or later (2.264.10 current) |
| Halo-hosted | — | Patched by Halo, Dec 28, 2026 |

### ⚠️ The trap version

Third-party tracking (RYUSLOG, December 30, 2026) flags unreleased
**2.266.x** builds dated December 15 in Halo's release portal: a
naive "higher number = fixed" check can call 2.266.3 patched even
though it predates the fix by 13 days. **Trust the About screen build
against the fixed-build list, not the size of the number** — and when
in doubt, ask Halo.

## Why this kit exists — what the update does not do

Halo says it plainly in its own checking guide, and this kit is built
around it:

1. **An upgrade does not remove an attacker who already got in.** An
   API application, admin account, or password change created through
   the flaw survives the patch.
2. **The exploit deletes its own files.** Evidence has a short life:
   Halo and Huntress both direct admins to snapshot the server and
   copy the IIS logs **before** upgrading, rebooting, or cleaning up.
3. **HaloPSA is a credential vault.** If the server was compromised,
   every password, API key, and integration secret stored in it —
   Microsoft 365, RMM tools, client systems — must be treated as
   exposed and rotated from a clean machine.

This kit orders the work: **take it offline, copy the evidence, hunt
for compromise, patch, then verify against the pre-patch state.**

## Contents

- **`REMEDIATION.md`** — the full runbook, in the correct order, built
  from Halo's guidance and its "Checking for a Halo2Shell exploit"
  guide (usehalo.com).
- **`hunt-checklist.md`** — a standalone indicators-of-compromise
  checklist built from Halo's, Huntress's, and Lupovis's published
  indicators.

## Scope and honesty notes

- This kit is **defensive only**: containment, evidence preservation,
  compromise hunting, patching, and verification. No exploit material.
- Only Halo's signed updates fix these flaws. This kit does not
  replace them — it makes sure the update leaves you with a clean
  server.
- Indicators are attributed to their publishers in the checklist.
  Halo's own guide is the authoritative source and may be updated;
  check it before relying on any list, including this one.
- Sources: Halo, "Checking for a Halo2Shell exploit" and Halo status
  page (December 27–30, 2026); Huntress analysis (December 27–28,
  2026); NHS England Cyber Alert CC-4931 (December 29, 2026);
  Lupovis reporting via secondary coverage (December 28–30, 2026).

Built and published by **GhostCorp** (ghostcorpnet.com) as a public
service.
