# Snapshot locale PoC · foxcornlab/glpi-scanner

- URL originale: https://github.com/foxcornlab/glpi-scanner
- Preso il: 2027-01-01
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# `glpi-scanner`

Detection-only triage for the two `GLPI` flaws `CISA` put on `KEV` on `29 Dec 2026`, due `1 Jan 2027`, forensic triage required for both. `CVE-2026-52728` (`CVSS 4.0 8.9`) is `PHP` code injection in the `GenericObject` plugin for `GLPI 10`, versions `2.12.0` to `2.14.14`: a user who may update `GenericObject` object types can put `PHP` into a type name, the plugin writes it into a generated `PHP` locale file, and the server runs it. `CISA` says it has been observed chained with a separate authorization weakness for unauthenticated `RCE`. `CVE-2020-15175` (`CVSS 3.1 7.4`) is the old core flaw where an unauthenticated request to `pluginimage.send.php` removes the `.htaccess` guarding the `files` directory, exposing sessions and logs; affected `GLPI 0.70` through `9.5.1`, fixed in `9.5.2`. Nothing here sends a type rename, an `itemtype` request or a `pluginimage` request, and nothing logs in: grading is operator-supplied core and plugin versions plus exposure posture, an optional local install read, an optional single plain `GET` of the exact `URL` you give it, and a local log hunt.

## `What it checks`

| `ID` | `Surface` | `CVSS` | `Flaw` |
| --- | --- | --- | --- |
| `CVE-2026-52728` | `GenericObject` plugin `2.12.0` to `2.14.14` on `GLPI 10` | `4.0 8.9` | Object type name written into a generated `PHP` locale file, code execution; chained for unauthenticated `RCE` in the wild per `CISA` |
| `GHSA-5wjf-f35v-r98r` | `GenericObject 2.14.15` only | `4.0 9.2` | Missing rights check on object type changes, unauthenticated code execution, no `CVE` ID |
| `GHSA-q5rg-ghpp-92cp` | `GenericObject 2.14.15` only | `4.0 8.3` | Unauthenticated `SQL` injection via `itemtype`, no `CVE` ID |
| `CVE-2020-15175` | `GLPI` core `0.70` to `9.5.1`, `pluginimage.send.php` | `3.1 7.4` | Unauthenticated removal of `files/.htaccess`, sessions and logs exposed |

Fixed: `GenericObject 2.14.16` (the clean plugin floor) and `GLPI` core `9.5.2` or later for the `2020` flaw. Supported core branches are `11.0.x` and `12.0.x` only, so an ancient core should land on a supported release, not stop at `9.5.2`.

## `Usage`

```bash
python3 glpi_scanner.py --core-version 10.0.28 --plugin-version 2.14.14 --exposure internet
python3 glpi_scanner.py --core-version 10.0.28 --plugin-version 2.14.15   # the trap build
python3 glpi_scanner.py --core-version 11.0.14 --plugin-version none
python3 glpi_scanner.py --core-version 10.0.28 --plugin-version 2.14.16 --review done
python3 glpi_scanner.py --local-dir /var/www/glpi
python3 glpi_scanner.py --url https://helpdesk.example.com/   # one plain GET only
python3 glpi_scanner.py --core-version 10.0.28 --plugin-version 2.14.16 --logs access.log
python3 glpi_scanner.py --inventory-json fleet.example.json --json
python3 glpi_scanner.py --list
```

Exit codes: `0` patched or not affected, `1` vulnerable or log hit, `2` review-required or patched-without-triage (never read as clean).

## `Traps`

* The `2.14.15` trap, the reason this scanner exists. `2.14.15` fixes `CVE-2026-52728`, so a `CVE`-matching scanner clears it, but `2.14.15` itself carries `GHSA-5wjf-f35v-r98r` (`9.2`) and `GHSA-q5rg-ghpp-92cp` (`8.3`), two unauthenticated flaws with no `CVE` IDs, both fixed only in `2.14.16` (`28 Sep 2026`). Here `2.14.15` grades patched for the `CVE` and vulnerable overall. Install `2.14.16`.
* The lower-bound trap. The `CVE` record starts at `2.12.0` and the project advisory names only `2.14.14`, so sources disagree below that. This scanner never grades a plugin below `2.12.0` (or an unlisted later line) clean on the record alone; it grades `REVIEW_REQUIRED`.
* The `GLPI 11` trap. `GenericObject 3.x` is migration-only: migrate to native custom assets, then uninstall. `GLPI 11`/`12` core is not affected by the plugin `CVE`, and that does not clear a still-installed plugin, so a lingering `3.x` grades review-required, not clean.
* The separate-grades trap. Core `9.5.2`+ is fixed for `CVE-2020-15175` only, never clean overall, and a fixed plugin does not clear an ancient core. Both components are graded on their own.
* The missing-guard trap. `--local-dir` checks `files/.htaccess`, the exact guard `CVE-2020-15175` removes. If it is missing, treat sessions and logs as exposed until proven otherwise, whatever the version says.
* The patched trap. Both `KEV` entries require forensic triage. Installing `2.14.16` closes the flaws; it does not undo code already run or files already read. Fixed versions without `--review done` grade `PATCHED_REVIEW_REQUIRED`, and log review should go back as far as logs reach, since `CISA` gives no exploitation start date.
* The chain trap. `CISA` does not name the authorization weakness chained with `CVE-2026-52728`; `GHSA-5wjf-f35v-r98r` matches the description, but neither `CISA` nor the project has confirmed it is the one, and a `Formcreator` stored `XSS` (`CVE-2026-46422`) is also reported as a chain partner. This scanner reports those as reported chains only and does not grade `Formcreator` without its own fixed-version research.

## `Log hunt`

`--logs` reads a local log file and flags leads: `pluginimage.send.php` requests, `genericobject` and `type.form.php` activity, `itemtype` parameters, and locale `.php` writes. Be clear about the limit: no vendor indicators were published for either `CVE` as of `1 Jan 2027`, so these are generic leads to review by hand, not indicators, and a clean result does not rule out compromise. Check by hand for object types nobody created, generated locale files with odd content, unknown admin accounts, and a missing `files/.htaccess`.

## `Tests`

```bash
python3 -m unittest discover -s tests -v
```

`16` tests: the affected plugin range, the `2.14.15` trap, the clean floor with and without triage, below-record versions never clean, `3.x` migration-only, plugin absent, the `2020` core flaw graded separately, exposure split, unknown never clean, local install read including the missing-guard check, log hunt, inventory mode, and a mock-server probe asserting exactly one plain `GET`.

## `Sources`

* `CISA KEV` (`29 Dec 2026`, due `1 Jan 2027`): both `CVE`s actively exploited, forensic triage required, `CVE-2026-52728` observed chained for unauthenticated `RCE`
* `pluginsGLPI` advisories: `CVE-2026-52728` (`GHSA-6r3j-74pf-v7q5`, `2.12.0` to `2.14.14`, fixed `2.14.15`), `GHSA-5wjf-f35v-r98r` and `GHSA-q5rg-ghpp-92cp` (`16 Nov 2026`, `2.14.15` only, fixed `2.14.16` of `28 Sep 2026`)
* `GLPI` advisory `GHSA-rm52-jx9h-rwcp` and the `9.5.2` release notes (`7 Oct 2020`): `CVE-2020-15175`, `0.70` to `9.5.1`
* `Patronum`, `Ostorlab`, `ForeThreat`, `Search and Shield`, `KyberKit` (`30` to `31 Dec 2026`): corroboration of ranges, the `2.14.15` trap and the timeline

Where sources disagree, this scanner says so. The plugin lower bound is `2.12.0` in the `CVE` record and only `2.14.14` in the project advisory, so below `2.12.0` grades review-required. `CVE-2020-15175` scores `CVSS 3.1 7.4` in the `CVE` record while some trackers show `9.1`; the record is followed. `CVE-2026-52728` is `CVSS 4.0 8.9` in the record and `3.1 7.2` at `NVD`. Several early write-ups told operators to install `2.14.15`; that advice is superseded by the two `GHSA` advisories, install `2.14.16`.

## `Related work`

No `nuclei` template for `CVE-2026-52728` or `CVE-2020-15175` was found on `1 Jan 2027` (code search `0` for both), and no prior `foxcornlab` `GLPI` coverage existed. If a template lands upstream, this stays the standalone counterpart: core, plugin and exposure grading, including the no-`CVE` `2.14.15` flaws a `CVE`-keyed check clears, without ever sending the requests that trigger any of them.

## `Thanks to`

* `pluginsGLPI` and `Teclib` — for the advisories and the fixed releases
* `CISA` — for the `KEV` listings, the chain note and the forensic triage flags
* `Fractlord` — credited on the two `2.14.15` advisories

Educational and defensive use only. This tool detects exposure, it does not exploit anything. If you run `GLPI 10` with `GenericObject`, install `2.14.16` now, confirm core is on a supported branch, then check the server for changes nobody made.

> Research by `Vineeth Kumar` (`foxcornlab`). Found a bug or want a feature, open an `issue`.
