# Snapshot locale PoC · foxcornlab/catdv-scanner

- URL originale: https://github.com/foxcornlab/catdv-scanner
- Preso il: 2026-12-23
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# `catdv-scanner`

Detection-only triage for `Quantum CatDV Server` `CVE-2026-156441` (`CVSS 3.1 9.1`, `CWE-306` missing authentication for account creation) and `CVE-2026-156442` (`CVSS 3.1 7.7`, `CWE-89` SQL injection). Both records were published `2026-12-21` by `MITRE` as `CNA`, both are marked exploited in the wild in December `2026`, and every `CatDV Server` release before `10.8.1` is affected. `Quantum` confirmed one customer incident on `10.8.0` where attackers created unauthorized administrator accounts and used them for authenticated access, and calls the `10.8.1` update mandatory, internet-facing servers first. Neither `CVE` was in `CISA KEV` as of `2026-12-22` checks, and no public `PoC` was found. Nothing here creates an account, submits credentials, injects `SQL`, or logs in.

## `What it checks`

* `CVE-2026-156441` — the front door. An unauthenticated remote attacker creates arbitrary accounts, including administrator, then logs in as that user. No privileges, no user interaction.
* `CVE-2026-156442` — not a second front door. It needs an authenticated, high-privilege session and high attack complexity, and hits confidentiality and integrity of the database. Graded separately, per `CVE`, in every output.
* The chain question, stated plainly: some secondary sources say the two were chained in the confirmed incident, `Quantum` itself has not said whether they were. Either way, a rogue admin minted through `CVE-2026-156441` satisfies the high-privilege precondition `CVE-2026-156442` needs, so on a pre-`10.8.1` internet-facing box the `7.7` is not a theoretical second flaw. This scanner reports the chain as reported-but-unconfirmed by `Quantum` and never inflates the incident past the one confirmed customer.

| `Version` | `CVE-2026-156441` | `CVE-2026-156442` | `Verdict` |
| --- | --- | --- | --- |
| `< 10.8.1` (no lower bound, incl. `9.x` and the old `Square Box` lineage) | `VULNERABLE` | `VULNERABLE` | `VULNERABLE` / `VULNERABLE_EXPOSED` |
| `>= 10.8.1`, rogue-admin audit not declared done | `FIXED` | `FIXED` | `FIXED_AUDIT_REQUIRED` |
| `>= 10.8.1`, `--rogue-audit done` | `FIXED` | `FIXED` | `FIXED` |
| unknown / client component | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` |

## `Usage`

```bash
# grade a version plus the posture that decides urgency
python3 catdv_scanner.py --version 10.8.0 --internet-facing yes   # VULNERABLE_EXPOSED
python3 catdv_scanner.py --version 9.3.3 --internet-facing no     # VULNERABLE, never safe
python3 catdv_scanner.py --version 10.8.1                          # FIXED_AUDIT_REQUIRED
python3 catdv_scanner.py --version 10.8.1 --rogue-audit done       # FIXED

# read the version out of a local file, surface account-creation log lines
python3 catdv_scanner.py --local version.txt --internet-facing unknown
python3 catdv_scanner.py --version 10.8.0 --internet-facing yes --logs catdv.log

# a live host: one plain GET, markers only, version stays UNKNOWN
python3 catdv_scanner.py --url https://catdv.example.com

# a whole fleet at once, machine output, the grading table
python3 catdv_scanner.py --inventory-json fleet.example.json
python3 catdv_scanner.py --version 10.8.0 --internet-facing yes --json
python3 catdv_scanner.py --list
```

`--url` does one plain `GET` and reports product markers only. There is no verified remote version endpoint in the public sources, so remote mode says `UNKNOWN` instead of inventing one, and it never tests the flaw by creating an account. `--logs` surfaces account-creation-looking lines for a human to review; a hit is a lead, not proof, and no hits prove nothing. `--product client` grades `UNKNOWN`: the records cover `CatDV Server`, and a client version says nothing about the server it talks to.

Exit codes: `0` fixed with audit done, `1` vulnerable or fixed-but-audit-required, `2` unknown, `3` usage error.

Self-hosted `CatDV Server` often sits behind a proxy with an internal certificate, so `--url` skips `TLS` verification. It never sends credentials over that channel — it never sends any.

## `Traps`

* The patch-is-not-enough trap, the reason this scanner exists. `10.8.1` closes the account-creation path; an admin account minted before the upgrade survives it and still logs in. A patched version grades `FIXED_AUDIT_REQUIRED` until the operator declares the user list audited for unknown admins created in December `2026` and admin credentials rotated. Version alone never reads as clean.
* The `10.8.0` trap. The August `2026` `10.8.0` release fixed three earlier critical flaws, but `10.8.0` is the exact version in the confirmed incident. Never grade it safe on the strength of the August fixes.
* The no-fixed-`9.x` trap. `Quantum` still offers `9.3.3` and no `9.x` build is identified as fixing these `CVE`s. `9.x` grades `VULNERABLE` with no in-branch fix; the upgrade path is `10.8.1`, not a `9.x` patch.
* The internal-only trap. `--internet-facing no` lowers reach, it does not patch anything, so the verdict stays `VULNERABLE`. `Quantum` calls the update mandatory and says internet-facing first, not internet-facing only.
* The second-flaw trap, in both directions. `CVE-2026-156442` is not unauthenticated, so it never gets sold as a second front door; and it is not theoretical on an exposed pre-`10.8.1` box, because `CVE-2026-156441` hands the attacker the high-privilege session it needs.
* The fix-date trap. `10.8.1` shipped `2026-12-04`, seventeen days before the `CVE` records published. A server patched in that window without an account audit is exactly the `FIXED_AUDIT_REQUIRED` case.
* The `KEV` trap. Neither `CVE` is in `CISA KEV` as of `2026-12-22`, while both records say exploited in the wild. Absence from `KEV` is catalog lag here, not evidence of safety.

## `Sources`

* `Quantum` security bulletin, December `2026` — zero-day allowing unauthorized administrator account creation, one confirmed customer incident on `10.8.0`, mandatory `10.8.1` update (via secondary coverage quoting it)
* `CVE` records for `CVE-2026-156441` and `CVE-2026-156442` (`MITRE` `CNA`, published `2026-12-21`: `9.1`/`CWE-306` and `7.7`/`CWE-89`, affected `< 10.8.1`, both exploited in December `2026`)
* `SecurityOnline`, `ForeThreat`, `Rescana` (`2026-12-21`) — both scores, `10.8.1` fix, one-customer incident, no `KEV`, no public `PoC`
* `Uptycs` threat bulletin (`2026-12-21`) — claims both flaws were chained in the incident
* `Anonhaven` (`2026-12-21`) — `Quantum` has not said whether the two were chained; `10.8.1` shipped `2026-12-04`; August `10.8.0` fixed an earlier zero-day set

Where sources disagree, this scanner follows the `CVE` records and `Quantum`'s own wording and says so. Live disagreements carried, not resolved by guessing: chaining (claimed by `Uptycs` and `Rescana`, unconfirmed by `Quantum` — reported that way above); record dates (some trackers show the evening of `2026-12-20` US time, others `2026-12-21` — same publication, timezone presentation); and `CISA KEV` (neither `CVE` listed as of `2026-12-22` despite the exploited marking in both records).

## `Related work`

No template for either `CVE` existed in `projectdiscovery/nuclei-templates` as of `2026-12-22` (checked live, code search `0`), no existing `foxcornlab` repo covered `CatDV`, and a repository search for a `CatDV` scanner returned `0`. A safe remote check is hard to write honestly here: the only direct test is creating an administrator account, which is the exploit. This scanner is the defensive half: per-`CVE` version grading, the rogue-admin audit gate on a patched grade, the `10.8.0` and `9.x` traps named, and log lines surfaced for triage. It sends no exploit traffic.

## `Thanks to`

* `Quantum` — for the bulletin and the mandatory-update call
* `MITRE` — for the `CVE` records
* `SecurityOnline`, `ForeThreat`, `Rescana`, `Uptycs`, `Anonhaven` — for the December coverage this grading was checked against

## `Disclaimer`

For educational and defensive use only. Run it against systems you own or are authorised to assess.

> Research by `Vineeth Kumar` (`foxcornlab`). Found a bug or want a feature, open an `issue`.
