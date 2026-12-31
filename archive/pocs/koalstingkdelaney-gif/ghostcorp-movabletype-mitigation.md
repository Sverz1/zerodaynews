# Snapshot locale PoC · koalstingkdelaney-gif/ghostcorp-movabletype-mitigation

- URL originale: https://github.com/koalstingkdelaney-gif/ghostcorp-movabletype-mitigation
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# GhostCorp Movable Type Remediation Kit — CVE-2026-125615 / CVE-2026-139968 / CVE-2026-144980

A free, public remediation kit for three actively exploited
vulnerabilities in Six Apart's **Movable Type** publishing platform:

- **CVE-2026-125615** (CVSS 3.0 **9.8**) — OS command injection in the
  installation wizard, `mt-wizard.cgi`. A remote attacker with no
  account can execute arbitrary OS commands.
- **CVE-2026-139968** (CVSS 3.0 **9.8**) — code injection in the
  Listing Framework used by the admin panel (`mt.cgi`) and the Data
  API (`mt-data-api.cgi`). A remote attacker with no account can
  execute arbitrary Perl code.
- **CVE-2026-144980** (CVSS 4.0 **8.7**) — the Data API returns hidden
  (unpublished) content through its list endpoints to unauthenticated
  callers.

Six Apart has confirmed attacks exploiting **all three**. CISA added
CVE-2026-125615 and CVE-2026-144980 to the Known Exploited
Vulnerabilities (KEV) catalog on **December 23, 2026** (federal due
date December 26), and CVE-2026-139968 on **December 28, 2026**
(federal due date December 31). CISA requires **forensic triage** for
CVE-2026-125615 and CVE-2026-139968 under BOD 26-04: check for
compromise, don't just patch.

## Affected products

| Flaw | Affected | Fixed in |
|---|---|---|
| CVE-2026-125615 (wizard) | Movable Type **3.3** through 9.3.1 / 9.0.11 / 8.8.7 (incl. Advanced); Premium through 2.19; also **PowerCMS** | 9.3.2 / 9.0.12 / 8.8.8 (Dec 1, 2026) |
| CVE-2026-139968 (Listing Framework RCE) | Movable Type **5.1** through 9.3.2 / 9.0.12 / 8.8.8 (incl. Advanced); Premium through 2.20 | 9.3.3 / 9.0.13 / 8.8.9; Premium 9.3.3 / 9.0.13 / **2.21** (Dec 22, 2026) |
| CVE-2026-144980 (Data API disclosure) | Movable Type **5.1** through 9.3.2 / 9.0.12 / 8.8.8; Premium through 2.20 | 9.3.3 / 9.0.13 / 8.8.9; Premium 2.21 (Dec 22, 2026) |

The December 22 releases also fix two further flaws (not KEV-listed):
CVE-2026-154040 (SQL injection via the content-field listing
framework) and CVE-2026-150519 (string injection via Data API
password-reset email).

Not affected: Movable Type Cloud Edition (patched by Six Apart on
December 1, 2026) and MovableType.net.

### ⚠️ The trap version

**9.3.2 / 9.0.12 / 8.8.8 — the December 1, 2026 release — fixes only
the wizard flaw.** It was the current "patched" release for three
weeks, and every install that updated promptly in early December is
**still vulnerable to the Listing Framework RCE and the Data API
disclosure**. If your version reads 9.3.2, 9.0.12, or 8.8.8, you are
not done: only **9.3.3 / 9.0.13 / 8.8.9** (Premium **2.21**) closes
all three exploited flaws.

### ⚠️ End-of-life versions get no fix at all

The wizard flaw reaches back to **Movable Type 3.3** and the other
two to **5.1**. Six Apart ships fixes only for the 9.3 / 9.0 / 8.8
lines (and Premium). Everything older — including the entire 8.0
line, which reached end of life on **November 5, 2026** — will never
be patched. For those installs this kit's mitigation path (delete
the wizard, take the Data API offline, restrict the admin panel) is
not a stopgap; it is the only protection available, alongside a
migration plan. CISA's standing guidance where mitigations are
unavailable is to discontinue use of the product.

## Why this kit exists — what the vendor patch does not do

Six Apart's December 22 releases close the vulnerabilities on
supported versions. They do **not**:

1. **Reach the EOL installed base.** A large share of Movable Type's
   long-lived installs run versions Six Apart no longer patches.
   Those admins get one workaround paragraph, not a procedure.
2. **Remove anything an attacker already planted.** All three flaws
   were exploited before or as they were disclosed. An upgrade does
   not remove a rogue author account, a planted file in the web
   root, or a changed configuration.
3. **Tell you how to check.** CISA requires forensic triage for two
   of the three flaws, but neither Six Apart nor JPCERT/CC has
   published indicators of compromise or a triage procedure. This
   kit's checklist is built from the attack surface itself: the
   wizard, the admin panel, the Data API, the file system, and the
   author account list.
4. **Protect you during the upgrade.** The upgrade restores
   `mt-wizard.cgi` — the wizard ships with the product — so a step
   admins most need (delete it again, everywhere, including old
   directories) is easy to miss.

This kit closes those gaps with an ordered runbook: **restrict the
exposure, copy the evidence, hunt for compromise, patch or mitigate,
then verify.**

## Contents

- **`REMEDIATION.md`** — the full runbook, in the correct order,
  built from Six Apart's December 1 and December 22, 2026 release
  advisories and CISA's KEV entries.
- **`hunt-checklist.md`** — a standalone indicators-of-compromise
  checklist an admin can work through in about an hour.
- **`notify-email.md`** — the notification drafted for JPCERT/CC
  (the CNA and coordinator for these CVEs) offering this kit as a
  free public resource. **Draft only — not sent.**

## Who this is for

Any administrator of a self-hosted Movable Type or PowerCMS install —
especially anyone on the December 1 builds who believes they already
patched, and anyone running an end-of-life version with no patch
coming. No cost, no signup, no strings.

## Scope and honesty notes

- This kit is **defensive only**: containment, evidence preservation,
  compromise hunting, patching/mitigation, and verification. It
  contains no exploit material.
- Only Six Apart's signed releases fix the flaws themselves on
  supported versions. This kit does not replace the vendor patch —
  it covers the versions the patch doesn't reach and makes sure the
  patch leaves you with a clean install.
- Where the vendor has published no indicators of compromise, the
  hunt steps are standard incident-response practice applied to this
  product's attack surface, and are labeled as such — they are not
  vendor-published IoCs.
- Sources: Six Apart release advisories (movabletype.org, December 1
  and December 22, 2026); JVN advisories JVN#73624238 and
  JVN#87281170; JPCERT/CC alert JPCERT-AT-2026-0042; CISA KEV
  entries for CVE-2026-125615, CVE-2026-144980, CVE-2026-139968.

Built and published by **GhostCorp** (ghostcorpnet.com) as a public
service.
