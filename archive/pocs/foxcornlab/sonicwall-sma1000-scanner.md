# Snapshot locale PoC · foxcornlab/sonicwall-sma1000-scanner

- URL originale: https://github.com/foxcornlab/sonicwall-sma1000-scanner
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# `sonicwall-sma1000-scanner`

Detection-only triage for `CVE-2026-152654`, the authentication bypass in the `SonicWall SMA 1000` management console `REST API` (`CWE-288`, `CVSS 9.8`). Anyone who can reach the management interface can read the appliance configuration and change security settings without signing in, and where `SSH` is reachable that can extend to control of the underlying operating system. Affected: models `6210`, `7210` and `8200v` on firmware `12.4.3-03670` (`platform-hotfix`) and older `12.4.x` builds. Fixed: `12.4.3-04052` (`platform-hotfix`) and higher. The `12.5.x` line and the `SMA 100` series are not affected. `SonicWall` published advisory `SNWLID-2026-0024` on `17 Dec 2026` speaking of suspected exploitation attempts with customer compromise unconfirmed; `CISA` added the flaw to `KEV` on `28 Dec 2026` on evidence of active exploitation, due `31 Dec 2026` with forensic triage required. Nothing here calls the management `REST API`, tries the bypass, or logs in: grading is operator-supplied model and firmware plus management and `SSH` exposure posture, an optional single plain `GET` of the exact `URL` you give it, and a local log hunt.

## `What it checks`

| `CVE` | `Surface` | `CVSS` | `Flaw` |
| --- | --- | --- | --- |
| `CVE-2026-152654` | Management console `REST API` (`TCP 8443`) | `9.8` | Authentication bypass using an alternate path or channel (`CWE-288`): unauthenticated configuration read and security-setting changes, extending to `OS` takeover where `SSH` (`TCP 22`) is reachable |

Fixed: `12.4.3-04052` (`platform-hotfix`) and higher on `6210` / `7210` / `8200v`. Not affected: the whole `12.5.x` line (including `12.5.0-03082`) and the `SMA 100` series. This is not the `SonicOS` firewall line; `foxcornlab/sonicwall-sonicos-scanner` covers that separately and does not grade `SMA 1000` appliances.

## `Usage`

```bash
python3 sonicwall_sma1000_scanner.py --model 6210 --version 12.4.3-03670 --mgmt-exposure internet --ssh-exposure internet
python3 sonicwall_sma1000_scanner.py --model 8200v --version 12.5.0-03082   # not affected line
python3 sonicwall_sma1000_scanner.py --model 7210 --version 12.4.3-04052 --review done
python3 sonicwall_sma1000_scanner.py --url https://sma.example.com:8443/   # one plain GET only
python3 sonicwall_sma1000_scanner.py --model 6210 --version 12.4.3-04052 --logs appliance.log
python3 sonicwall_sma1000_scanner.py --inventory-json fleet.example.json --json
python3 sonicwall_sma1000_scanner.py --list
```

Exit codes: `0` patched or not affected, `1` vulnerable or log hit, `2` mitigated/review-required/unknown (never read as clean).

## `Traps`

* The `03670` trap. `12.4.3-03670` was itself the fix in an earlier `SonicWall` advisory, and the `NVD` product range stopped just below it, so a version scanner keyed on `NVD` clears exactly the build `SonicWall` lists as affected. This scanner follows `SonicWall`: `03670` and older `12.4.x` builds grade vulnerable.
* The in-between trap. Builds between `03670` and `04052`, a bare `12.4.3` with no build number, and lines outside `12.4.x` / `12.5.x` are neither listed affected nor listed fixed, so they grade `REVIEW_REQUIRED`, never safe. Confirm the exact build against `SNWLID-2026-0024` before trusting any of them.
* The `12.5` trap, both ways. `12.5.x` is not affected, so do not emergency-patch it for this `CVE`; equally, do not read a `12.4.x` appliance as covered because a `12.5` release exists. The fix on the `12.4` line is the `04052` platform hotfix.
* The mitigation trap. Restricting management `TCP 8443` to trusted administrative networks at an upstream firewall grades `MITIGATED`, never patched. `SonicWall` is explicit that the workaround reduces exposure and does not fix the flaw, and it does nothing against an attacker already on the management network.
* The `SSH` trap. Do not rely on the appliance's own `SSH` settings: the bypass lets an attacker change them. Block inbound `TCP 22` upstream, or allow it only from specific administrator addresses there. `--ssh-exposure internet` carries that warning into the verdict.
* The patched trap. `CISA` marks forensic triage required for this entry. Installing `04052` closes the bypass; it does not undo configuration changes, new accounts or `SSH` keys an attacker already left. A fixed version without `--review done` grades `PATCHED_REVIEW_REQUIRED`, especially if management was ever reachable from untrusted networks.

## `Log hunt`

`--logs` reads a local log file and flags leads: management `API` / `8443` activity and `SSH`-setting or `authorized_keys` changes. Be clear about the limit: `SonicWall` published no attacker addresses or hashes for this `CVE` as of `31 Dec 2026`, so these are generic leads to review by hand, not vendor indicators, and a clean result does not rule out compromise. Check by hand for configuration changes nobody made, unknown administrator accounts, and changed `SSH` settings or keys, going back to before `17 Dec 2026` if management was ever exposed.

## `Tests`

```bash
python3 -m unittest discover -s tests -v
```

`16` tests: the `03670` trap, older `12.4.x`, fixed-without-review, `12.5.x` and `SMA 100` not-affected, in-between and bare-version `REVIEW_REQUIRED`, unlisted lines never safe, management exposure split, `SSH` note, platform-hotfix suffix parsing, a mock-server probe asserting exactly one plain `GET` with no `API` path, log hunt, and inventory mode.

## `Sources`

* `SonicWall` advisory `SNWLID-2026-0024` (`17 Dec 2026`): affected `6210` / `7210` / `8200v` on `12.4.3-03670` and older, fixed `12.4.3-04052` and higher, `12.5.x` not affected, restrict `TCP 8443` and `TCP 22` upstream as a workaround only, suspected exploitation attempts, customer compromise unconfirmed
* `CISA KEV` (`28 Dec 2026`, due `31 Dec 2026`): active exploitation, forensic triage required, `CVSS 3.1 9.8`
* `Ostorlab`, `CVEwire`, `Qualys ThreatPROTECT`, `KyberKit` (`29 Dec 2026`): corroboration of models, builds, workaround and timeline; `NVD` range stopping below `03670`

Where sources disagree, this scanner says so: `SonicWall`'s advisory still speaks of suspected attempts and unconfirmed customer compromise, while `CISA` lists the flaw as actively exploited, so the `KEV` listing is followed for exploitation and the vendor table for builds. `SonicWall` scores the flaw `CVSS 3.0 9.8`; `CISA` records `3.1 9.8`; the score is the same either way. The advisory workaround text still says to install the fixed firmware "once it is released" while its own fixed-software section already lists `04052`; install `04052`.

## `Related work`

No `nuclei` template for `CVE-2026-152654` was found on `31 Dec 2026` (code search `0`), and no prior `foxcornlab` `SMA 1000` coverage existed; the existing `sonicwall-sonicos-scanner` covers the `SonicOS` firewall line, a different product. If a template lands upstream, this stays the standalone counterpart: model, build and exposure grading without ever calling the management `API`.

## `Thanks to`

* `SonicWall PSIRT` — for the advisory, the fixed hotfix and the plain workaround limits
* `CISA` — for the `KEV` listing and the forensic triage flag

Educational and defensive use only. This tool detects exposure, it does not exploit anything. If you run an `SMA 1000` on `12.4.x`, restrict `TCP 8443` and `TCP 22` upstream now, install `12.4.3-04052`, then check the appliance for changes nobody made.

> Research by `Vineeth Kumar` (`foxcornlab`). Found a bug or want a feature, open an `issue`.
