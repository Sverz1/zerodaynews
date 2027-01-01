# Snapshot locale PoC · techdevfun/atsecure

- URL originale: https://github.com/techdevfun/atsecure
- Preso il: 2027-01-01
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# atsecure

Prove the glibc CVE-2026-136270 patch actually landed on a machine or image, instead of assuming the update took. atsecure reads a root filesystem tree offline, inventories the setuid surface and environment inheritance that make the bug reachable, and returns a gate verdict with a receipt you can attach to the change record.

![atsecure demo: replay EXPOSED, patched CLEAR, env_keep REVIEW](demo/atsecure-demo.gif)

The demo above is rendered from real CLI output in [demo/transcript.txt](demo/transcript.txt): a vulnerable synthetic tree verdicts EXPOSED, the same tree with changelog patch evidence verdicts CLEAR, and a patched tree whose sudoers keeps OUTPUT_CHARSET and LD_PRELOAD verdicts REVIEW.

## Why this exists

Advisory GLIBC-SA-2026-0033, published 8 December 2026 at CVSS 7.8, covers CVE-2026-136270: OUTPUT_CHARSET was not sanitized for AT_SECURE (setuid/setgid) programs in glibc 2.2 through 2.44. The upstream fix lands in glibc 2.45, with distribution backports available since 8 December 2026. Wakefield published its analysis on 29 December 2026 showing local root in lab tests, under conditions that include a local account, a reachable setuid program, translation data, and changes made in 2020. No exploitation in the wild was reported in the sources checked on 2026-12-31.

A scanner that matches package versions against a CVE database tells you a fix exists. It does not tell you whether this rootfs took it, which setuid binaries make it reachable, or what environment your privileged services inherit. atsecure answers those three questions from the tree itself, with no network and no database to keep fresh.

atsecure is defensive evidence tooling. It never runs setuid binaries, never sets OUTPUT_CHARSET or any other dangerous variable, never executes scanned code, and never prints environment values, only variable names.

## Install from source

Requires Node.js 20 or newer. There are no runtime dependencies.

```bash
git clone https://github.com/techdevfun/atsecure.git
cd atsecure
npm install
npm run build
node dist/cli.js --help
```

atsecure is not published to the npm registry yet (the name was checked free on 2026-12-31; it is not reserved). Until a registry release exists, install from source as above.

## Five-minute quickstart

```bash
# See the four verdict shapes on synthetic trees (generated locally)
node dist/cli.js replay

# Inventory a rootfs tree: OS, libc evidence, patch-evidence search
# locations, locale, setuid binaries, environment inheritance
node dist/cli.js inventory --root /path/to/rootfs

# Gate it: verdict, findings, receipt JSON for the change record
node dist/cli.js check --root /path/to/rootfs --out receipt.json
echo "exit code: $?"

# Try the bundled examples
node dist/cli.js check --root examples/patched    # CLEAR, exit 0
node dist/cli.js check --root examples/env-keep   # REVIEW, exit 1
```

Point `--root` at an extracted image rootfs, a mounted snapshot, or a live root read-only (`--root /`). If you extracted a rootfs as a non-root user, original file ownership is lost; record it in an owners manifest (`{"usr/bin/su": 0}`) and pass `--owners owners.json`.

## Commands

| Command | What it does |
| --- | --- |
| `inventory --root <dir> [--json]` | OS identity, glibc/musl evidence, changelog search locations with status, locale presence, setuid/setgid binaries, sudo/systemd (units, drop-ins, EnvironmentFile contents)/cron/PAM environment surface, unreadable configuration paths |
| `check --root <dir> [--json] [--sarif f] [--out receipt.json] [--policy p.json] [--baseline receipt.json]` | Verdict plus findings; policy allowlist with expiry; baseline diff; SARIF for code scanning |
| `replay` | Four synthetic rootfs cases: vulnerable, patched, env_keep, musl |
| `explain [cve\|env\|limits]` | Advisory facts, why inheritance matters, honest limits, with sources and checked date |
| `init [--dir <dir>]` | Writes an example policy and a GitHub workflow snippet; refuses to overwrite |
| `playbook` | First-hour operator steps as text; changes nothing |
| `mcp` | Stdio MCP server exposing `inventory`, `check` and `explain` tools |

## Verdicts

| Verdict | Exit | Meaning |
| --- | --- | --- |
| EXPOSED | 2 | glibc in 2.2-2.44, at least one non-empty package changelog was searched and carries no CVE-2026-136270 / GLIBC-SA-2026-0033 mention, no changelog in the candidate set is empty, unreadable or carrying a not-fixed mention, a root-owned setuid binary is present, and locale/translation data is present. A policy allowlist can never suppress this verdict |
| REVIEW | 1 | Patch state unknown (no changelog to search, an empty or unreadable changelog, a changelog mention in a not-fixed context, weak musl name-only evidence, undetectable glibc version, or conflicting glibc version evidence between package and library file), configuration that exists but cannot be read, a directory the setuid walk cannot enter, or an inheritance/surface finding: sudo env_keep, env_check, env_reset off or SETENV, systemd root service, drop-in or EnvironmentFile setting a dangerous variable, cron or PAM setting a dangerous variable, non-root or world-writable setuid, setuid in a world-writable directory, expired or incomplete allowlist entry, unparseable config |
| CLEAR | 0 | glibc 2.45 or newer, glibc below the affected range (reported as an explicit finding), musl with package or loader-file evidence, or patch evidence found, and no REVIEW findings. A policy allowlist can suppress REVIEW findings only, and only with an owner, a rationale and a valid expiry; suppressed findings stay listed in the receipt |

## How patch evidence works

Version-in-range is not proof, in either direction. Distributions backport the fix without bumping the upstream version, so atsecure searches the package changelogs in the tree (`usr/share/doc/libc6/changelog.Debian.gz` and friends, gzip handled) for `CVE-2026-136270` or `GLIBC-SA-2026-0033`, and lists every location it searched with its status: searched, absent, or unreadable.

- Changelog searched, no mention, plus root setuid and locale: EXPOSED, with each precondition named as evidence. EXPOSED requires complete changelog evidence: at least one non-empty changelog actually searched, and no empty, unreadable or negated-mention changelog in the candidate set.
- No changelog to search, an empty changelog, or an unreadable one: REVIEW. Unknown is reported as unknown, never upgraded to EXPOSED and never downgraded to CLEAR.
- Changelog mentions the CVE or the advisory without saying the fix is not in: patch evidence found, even though the version still reads 2.36. A mention in a not-fixed context (for example "NOT fixed in this release, reverted" or "still vulnerable") is not patch evidence; it verdicts REVIEW because patch state is ambiguous.
- dpkg records count only when the Status field says the package is installed. A stanza left behind by a removed package (`deinstall ok config-files`) is ignored as libc evidence and named as ignored in the receipt.
- Version evidence must agree. If dpkg names one glibc version and a library file names another (for example dpkg says 2.45 while `libc-2.36.so` is still in the tree), the conflict is a REVIEW finding and neither CLEAR nor EXPOSED is claimed from one source alone.

The dangerous-variable registry (version 2026-12-31.1) follows the glibc UNSECURE_ENVVARS family, with OUTPUT_CHARSET as the CVE case, plus the LD_*, LC_* and MALLOC_* prefix families. Every entry carries its provenance and a sanitization status that is stated only where a source supports it; unknown stays "unknown".

## How the environment audit works

The audit reads the standard shapes of each surface, and anything it cannot read becomes a REVIEW finding instead of a silent skip:

- sudoers (`etc/sudoers`, `etc/sudoers.d/*`, and `@include` / `@includedir` targets inside the root): `env_keep`, `env_check` and `env_reset` in plain and scoped Defaults (`Defaults:root`, `Defaults@host`, `Defaults!/usr/bin/su`, `Defaults>root`), line continuations, and SETENV tags. Wildcard entries (`LC_*`, `OUTPUT_*`) are matched against the dangerous-variable registry and value patterns (`OUTPUT_CHARSET=UTF-8`) count as keeping that variable; a token in no known shape is REVIEW, never silently dropped. `env_delete` does not cancel `env_keep` or `env_check`: with `env_reset` on (the default) sudo keeps what `env_keep`/`env_check` allow, and `env_delete` is only a blacklist for the `env_reset`-off case, which verdicts REVIEW on its own. A scoped removal or replacement (`Defaults:alice env_keep -= ...`, `Defaults@host env_keep = ...`) only tightens that user, host, command or runas scope in sudo, so it never clears a variable kept for everyone else in this audit. An unscoped `-=` removes entries and an unscoped `=` replaces the list, with one exception: command-scoped entries. sudo applies generic, host, user and runas Defaults in file order first, then command Defaults (`Defaults!/usr/bin/su`) in a second pass once the command is known (sudoers(5)), so a variable kept by a command Defaults line, by `+=` or as an entry of `=`, in `env_keep` or `env_check`, survives an unscoped removal or replacement wherever it appears in the file or include order; the generic operation already ran in the first pass, before the command entry was added. That is the shape of a hardening line that looks like it removed a variable everywhere while one command still keeps it, and this audit verdicts it REVIEW. The other scopes have no second pass: a user, host or runas keep followed by an unscoped removal is removed, in file order, exactly as sudo applies it. Include directives apply at the position where they appear in the including file, a value-pattern entry is a distinct list entry from the plain name (removing `OUTPUT_CHARSET=UTF-8` does not remove a plain `OUTPUT_CHARSET` entry, and the reverse removal is not assumed either), and any `!env_reset` occurrence, scoped or not, verdicts REVIEW even if a later `env_reset` re-enables it in the same file. Drop-in files under `etc/sudoers.d` that no include directive reaches are still audited for kept variables, but their removals and replacements never clear entries, because sudo would not read them at all. The same conservative direction applies inside any `@includedir` directory: sudo skips listing names that contain a `.` or end in `~` (so `zz.bak`, `10-hardening.conf`, `.hidden` and `remove~` are never opened by sudo, per sudoers(5)), so such a file is still audited for kept variables, but its `env_keep`/`env_check` removals and replacements never clear entries kept elsewhere. The skip rule is about the name in the directory listing, not the directory path, and a file named explicitly by `@include` is read by sudo even when its name contains a dot (the sudoers(5) example is `@include /etc/sudoers.local`), so an explicit include removes and replaces normally.
- systemd root services: base units in `etc`, `run`, `usr/lib` and `lib` `systemd/system`, drop-ins in `<unit>.service.d/*.conf` and the generic `service.d/*.conf`, `Environment=`, `PassEnvironment=`, and the contents of referenced `EnvironmentFile=` files resolved inside the root. Only variable names are recorded, never values. A missing required EnvironmentFile, an unreadable one, or a relative/specifier path that cannot be resolved inside the root is REVIEW; a missing optional (`-` prefixed) file is not.
- cron (`etc/crontab`, `etc/cron.d/*`, spool crontabs) and PAM (`etc/security/pam_env.conf`, `etc/environment`, and `envfile=` / `conffile=` targets referenced from `etc/pam.d/*`).
- Any of these files existing but unreadable (for example a root-owned mode-600 sudoers file read as a non-root user), an unparseable file, or a directory the setuid walk cannot enter verdicts REVIEW. Symlinks are resolved with rootfs semantics: an absolute target is interpreted inside the root, never on the host, and a symlink to `/dev/null` is a masked or intentionally empty config.

## GitHub Action

```yaml
name: atsecure
on: [push, pull_request]
permissions:
  contents: read
jobs:
  atsecure:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: techdevfun/atsecure@v0.1.0
        with:
          root: rootfs
          fail-on: review
```

Inputs: `root` (tree to check) and `fail-on` (`review` by default, or `exposed`, or `never`). Outputs: `verdict` and `findings`. The step exits with the verdict code when the verdict meets the fail-on threshold.

## How it compares

Checked 2026-12-31. Sources are listed at the end of this README.

| Capability | atsecure | Trivy / Grype | Lynis | Distribution advisory |
| --- | --- | --- | --- | --- |
| Matches packages against a CVE database | No, by design | Yes, core function | Partial (vulnerable package checks) | Publishes the fix |
| Proves the fix landed in this rootfs (changelog evidence) | Yes | Indirectly, via fixed-version matching | No | No |
| Inventories setuid/setgid surface | Yes | No | General file-permission tests; no setuid inventory receipt | No |
| Audits env inheritance (sudo incl. scoped Defaults and SETENV, systemd units, drop-ins and EnvironmentFile contents, cron, PAM) | Yes | No | Partial hardening checks | No |
| CI gate verdict with receipt and SARIF | Yes | Yes | Report file, no gate receipt | No |
| Works offline with no database | Yes | Database download, cacheable for air-gap | Yes | Web page |
| Covers every CVE, SBOM, secrets, IaC | No | Yes | Broad host hardening | Per-distribution |

### Where rivals beat us

- Trivy and Grype cover the whole CVE landscape across OS and language packages, with EPSS/KEV prioritization in Grype and secret, license and IaC scanning in Trivy. atsecure covers one CVE deeply and nothing else; keep your scanner.
- Lynis audits the whole host (kernel, auth, logging, compliance profiles) with years of tests behind it. atsecure looks at one privilege boundary.
- osquery can collect setuid inventory across a fleet continuously. atsecure is a per-tree, per-change receipt, not fleet telemetry.
- Distribution advisories remain the authority on which package version is fixed for your release. atsecure reads the evidence those packages leave behind; it does not replace the advisory.

## Honest limits

- A rootfs tree is a definition of a machine, not the machine. Running processes may still map an older libc after an on-disk update; restart or reboot, then re-check.
- Changelog absence means unknown patch state, not exposure. Some images strip documentation; those trees verdict REVIEW until you supply better evidence.
- A glibc version inside 2.2-2.44 is not proof of exploitability. The published research needed a local account, a reachable setuid program, translation data, and 2020-era conditions. atsecure reports preconditions, not exploitability.
- musl systems are not affected by this glibc issue and verdict CLEAR on that axis, with the musl evidence shown. An empty or dangling musl loader file name with no package evidence does not prove musl and verdicts REVIEW. glibc below 2.2 is outside the affected range and is reported as an explicit finding, not a silent CLEAR; other issues in a glibc that old are not assessed.
- A policy allowlist can suppress REVIEW findings only, with an owner, a rationale and a valid expiry, and suppressed findings stay listed in the receipt. It can never suppress a critical EXPOSED finding: an entry that matches one is reported and the verdict stands.
- sudoers scope is audited conservatively. A scoped `env_keep`/`env_check` removal or replacement never clears entries in the audit, so a tree whose only kept dangerous variable is fully covered by a scoped removal can still verdict REVIEW; the audit does not model which users, hosts, commands or runas targets a scope covers. Command scope follows sudo's two passes (generic, host, user and runas Defaults in file order first, command Defaults second, per sudoers(5)): a command-scoped keep survives an unscoped removal or replacement and verdicts REVIEW until the command Defaults line itself is removed, while a user, host or runas keep followed by an unscoped removal clears in file order, which is the order sudo applies those scopes in. The same conservative direction applies to a plain-name removal of a value-pattern entry, to any `!env_reset` occurrence that a later `env_reset` re-enables, and to kept variables in files sudo never opens (an unincluded `etc/sudoers.d` drop-in, or an `@includedir` listing name containing a `.` or ending in `~`): those files are audited for kept variables even though sudo skips them, so a dangerous variable kept only in such a file still verdicts REVIEW, while removals in them never clear entries. These are false REVIEWs by design, never silent CLEARs.
- atsecure does not patch anything. Patch through your distribution, then use the receipt to prove it.
- The setuid walk skips proc, sys and dev at the tree top, never follows symlinks, and caps visited entries (truncation is a REVIEW finding, never silent).

## Roadmap

- Publish to the npm registry in a future release (name checked free on 2026-12-31, not published and not reserved). Until then, install from source.
- RPM changelog evidence for RHEL-family trees, alongside the current dpkg path.
- File-capability inventory next to the setuid inventory.

## Sources

- GLIBC-SA-2026-0033 advisory record and glibc fix commit, via sourceware.org, checked 2026-12-31.
- Wakefield analysis of CVE-2026-136270, published 29 December 2026, checked 2026-12-31.
- Trivy and Grype capability summaries, checked 2026-12-31: https://stackradar.io/blog/trivy-vs-grype and https://techloghub.com/compare/trivy-vs-grype
- Lynis test coverage, checked 2026-12-31: https://onlysecurity.com/blog/ksec_worldwide/suid-sgid-and-file-capabilities-a-linux-review-checklist/

## License

MIT. See [LICENSE](LICENSE).
