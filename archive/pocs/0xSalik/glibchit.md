# Snapshot locale PoC · 0xSalik/glibchit

- URL originale: https://github.com/0xSalik/glibchit
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# CVE-2026-136270 ("glibchit"): Local Privilege Escalation PoC

[![CVE](https://img.shields.io/badge/CVE-2026--136270-critical)](https://www.cve.org/CVERecord?id=CVE-2026-136270)
[![Advisory](https://img.shields.io/badge/advisory-GLIBC--SA--2026--0033-red)](https://glibchit.com/)
[![Platform](https://img.shields.io/badge/platform-Ubuntu%2022.04%20%7C%20aarch64-orange)](#prerequisites)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](#prerequisites)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Proof-of-concept and technical analysis for **CVE-2026-136270**
(**GLIBC-SA-2026-0033**, "glibchit"): a format-string vulnerability in glibc's
translated-message handling that can be triggered through the
`OUTPUT_CHARSET` environment variable in setuid programs.

This repository contains a working local root exploit for util-linux `su` on
**Ubuntu 22.04 LTS (jammy), aarch64**, tested against glibc
`2.35-0ubuntu3.15` and util-linux `2.37.2-4ubuntu3.6`.

> **Use only on systems you own or have explicit permission to test.** The
> code is published for defensive research, validation, and security
> education.

## Repository Layout

| File | Purpose |
|---|---|
| `oneclick.py` | Self-contained, no-argument proof that runs a command as uid 0 and prints the output in a `ROOT PROOF` banner. |
| `exploit.py` | Full PoC with a probe-only mode, configurable target and command, concurrency, timeouts, and attempt budget. |
| `WRITEUP.md` | Technical writeup covering prerequisites, the 1-click exploit, root cause, heap and stack layout, format-string construction, ASLR brute force, and remediation. |
| `README.md` | Overview, prerequisites, usage, validation results, troubleshooting, and scope. |
| `LICENSE` | MIT license. |

## Prerequisites

The PoC targets one specific setuid build. Heap and stack offsets are
calibrated for the versions below, and the layout probe stops before the write
stage if the target does not match.

- **Target OS / architecture:** Ubuntu 22.04 LTS (jammy), aarch64.
- **Vulnerable glibc:** `2.35-0ubuntu3.15` (unpatched). Ubuntu fixed this in
  `2.35-0ubuntu3.19` and later; `2.35-0ubuntu3.20` was the available update
  during testing.
- **Target binary:** setuid-root `/usr/bin/su` from util-linux
  `2.37.2-4ubuntu3.6`, SHA-256:
  `ff137a28462dcb543ba5ab1c11bad8dc573eee58eca65fd56412e988c22ddd89`.
- **German translation catalog:** required by this `su` path. On Ubuntu 22.04
  it is provided by `language-pack-de`, which installs `language-pack-de-base`
  with `/usr/share/locale-langpack/de/LC_MESSAGES/util-linux.mo`.
- **PAM service:** `/etc/pam.d/runuser-l` must exist (stock Ubuntu 22.04
  supplies it).
- **Local access:** an unprivileged local user account. `oneclick.py` refuses
  euid 0 so the proof starts from an unprivileged process.
- **Python:** Python 3.10+ with the standard library only. Python 3.10.12
  (Ubuntu 22.04's system Python) was used for testing.

> **Lab use only.** Updated Ubuntu 22.04 packages include the fix. Reproducing
> this PoC requires a test system with the vulnerable glibc build. Do not
> downgrade production systems.

Install the translation catalog on the test system:

```sh
sudo apt-get update
sudo apt-get install -y language-pack-de
```

Verify the target build:

```sh
ls -l /usr/bin/su                  # must be setuid root (mode 4755)
sha256sum /usr/bin/su
dpkg-query -W -f='${Package} ${Version}\n' libc6 util-linux language-pack-de
```

## 1-Click Exploit

From the repository root, as an unprivileged user:

```sh
python3 ./oneclick.py
```

No arguments are required. The script:

1. Refuses to run as root and verifies that `/usr/bin/su` is setuid root.
2. Checks for the German util-linux catalog.
3. Verifies the `OUTPUT_CHARSET` leak and expected stack layout with a benign
   positional format-string probe.
4. Brute-forces the 12 randomized stack-pointer bits using bounded, parallel
   `su` executions (up to 96 in flight by default).
5. Runs the default command as root and prints the output in a `ROOT PROOF`
   banner:

```sh
id; test -r /etc/shadow && echo SHADOW_READABLE
```

Sample output from the calibrated Ubuntu 22.04.5 aarch64 test system
(4 vCPU):

```text
==================================================================
 CVE-2026-136270 / GLIBC-SA-2026-0033 (glibchit) one-click root proof
==================================================================
[*] Target: /usr/bin/su (sha256 ff137a28462dcb54...)
[*] Checking the OUTPUT_CHARSET leak and stack layout...
[+] Preflight OK: leak confirmed at expected stack offsets (0xd0, 0x100, 0x420).
[*] Running as an unprivileged user; waiting for root (workers=96, max_attempts=40000, timeout=0.20s)...
[*] Command to run as root: id; test -r /etc/shadow && echo SHADOW_READABLE

==================================================================
 ROOT PROOF: command executed as uid 0
==================================================================
uid=0(root) gid=0(root) groups=0(root)
SHADOW_READABLE
==================================================================
[+] Root obtained after 1985 attempts in 7.18s (winning SP low16=0x2870, marker latency=29.7 ms)
```

Pass a custom root command with `-c`:

```sh
python3 ./oneclick.py -c 'id; whoami'
```

Optional flags:

| Flag | Default | Description |
|---|---|---|
| `-c`, `--command` | `id; test -r /etc/shadow && echo SHADOW_READABLE` | Command executed as root |
| `--workers` | `0` (auto) | Maximum concurrent `su` executions; auto selects up to 96 based on CPU count |
| `--attempts` | `40000` | Maximum total executions before giving up |
| `--timeout` | `0.2` | Per-attempt timeout in seconds |

Runs typically finish within about 30 seconds on the 4-vCPU test system.
Throughput was about 280 to 300 `su` executions per second. Exit status is `0`
when the root marker is observed, `1` if the attempt budget is exhausted, `2`
for prerequisite or preflight failures or invocation as root, and `130` if
interrupted. On success or interrupt, the runner kills and reaps competing
child processes.

## Full Exploit (`exploit.py`)

`exploit.py` provides the full PoC with a probe-only mode, configurable target
and command, and output collection controls:

```sh
python3 ./exploit.py --probe-only
python3 ./exploit.py
python3 ./exploit.py -c 'id; test -r /etc/shadow && echo SHADOW_READABLE'
python3 ./exploit.py --workers 96 --attempts 40000 --timeout 0.2
```

| Option | Default | Description |
|---|---|---|
| `-c`, `--command` | `id` | Command passed to `su -l -p -c` and executed as root |
| `--target` | `/usr/bin/su` | Setuid target binary |
| `--probe-only` | off | Only verify the leak and stack offsets; no writes |
| `--workers` | `96` | Maximum concurrent `su` executions |
| `--attempts` | `40000` | Maximum total executions before giving up |
| `--timeout` | `0.2` | Per-attempt timeout in seconds |
| `--post-timeout` | `1.0` | Output drain window after the root marker appears |

`--probe-only` runs a read-only positional leak probe,
`PROBE:%26$p:%34$p:%40$p:END`, and checks the three stack offsets against the
calibrated values. It does not write memory. On a patched glibc, the malicious
`OUTPUT_CHARSET` value is ignored in `AT_SECURE` mode and the probe is expected
to fail.

`exploit.py` prints the probe result, progress, the winning attempt, and the
root command output. Exit codes are `0` for success (or a passing probe-only
run), `1` when the attempt budget is exhausted, `2` for preflight or layout
failure, and `130` when interrupted.

## Validation Summary

Tested on Ubuntu 22.04.5 LTS, aarch64, kernel `5.15.0-191-generic`, 4 vCPU:

| Component | Version / value |
|---|---|
| glibc | `2.35-0ubuntu3.15` (vulnerable) |
| util-linux | `2.37.2-4ubuntu3.6` |
| `/usr/bin/su` SHA-256 | `ff137a28462dcb543ba5ab1c11bad8dc573eee58eca65fd56412e988c22ddd89` |
| Catalog | `language-pack-de-base` (`/usr/share/locale-langpack/de/LC_MESSAGES/util-linux.mo`) |
| Python | 3.10.12, standard library only |

Successful runs as an unprivileged local user:

| Script | Command | Attempts | Elapsed | Winning SP low16 | Marker latency |
|---|---|---:|---:|---|---:|
| `oneclick.py` | default proof command | 1985 | 7.18 s | `0x2870` | 29.7 ms |
| `oneclick.py` | `id; test -r /etc/shadow && echo ROOT_ONLY_FILE_OK` | 3018 | 10.92 s | `0x39b0` | 53.7 ms |
| `oneclick.py` (final validation) | default proof command | 6475 | 21.94 s | `0xc5b0` | 46.5 ms |
| `exploit.py` | `id` | 3896 | 13.58 s | `0x0fa0` | 34.3 ms |
| `exploit.py` | `id; test -r /etc/shadow && echo SHADOW_READABLE` | 4546 | 16.17 s | `0xf8c0` | 41.0 ms |
| `exploit.py` | `id` | 2678 | 9.48 s | `0xe750` | 36.1 ms |

The default `oneclick.py` runs printed
`uid=0(root) gid=0(root) groups=0(root)` and `SHADOW_READABLE`. The custom
one-click run printed `ROOT_ONLY_FILE_OK`. Throughput was about 280 to 300
`su` executions per second. The final validation run exited with status `0`
and left no `su` children or zombies.

The failure path (`exploit.py --attempts 200 --workers 32 --timeout 0.05`)
exited with status `1` and left no `su` children or zombies. Running
`oneclick.py` with `sudo` exits with status `2` before the probe or brute
force stage, since starting as root would not prove privilege escalation.

Attempt counts vary between runs because each `su` execution is independently
randomized. The default 40,000-attempt cap leaves a failure probability of about
`5.9e-5` (effective per-execution success probability is about `1 / 4105`).

## How It Works

1. **AT_SECURE environment leak.** glibc's `get_output_charset()` reads
   `OUTPUT_CHARSET` with `getenv()` in setuid programs, so an unprivileged
   caller controls the target charset used for translated messages.
2. **Unterminated UTF-7 conversion.** Converting the German `su` warning to
   UTF-7 emits the terminating NUL as `+AA` without the final stateful flush.
   The converted output has no NUL terminator.
3. **Stale heap reuse.** The gettext conversion buffer reuses freed memory that
   still contains a copy of `OUTPUT_CHARSET`. The attacker's payload follows
   the 76-byte converted warning at offset 4572 and becomes the format string
   passed to `warnx()`.
4. **Self-modifying format string.** On aarch64, a non-positional format string
   first rewrites a future argument slot so it points at `struct su_context`'s
   packed bitfield word, then overwrites it from `0x0810` to `0x0011`
   (`runuser=1`, `simulate_login=1`, `restricted=0`). `su` sets
   `change_environment` immediately afterwards, leaving `0x0031`.
5. **PAM bypass.** `supam_authenticate()` takes the `runuser` branch and returns
   without calling `pam_authenticate()`. `su` executes the command as uid 0.
6. **ASLR brute force.** Only 12 bits of the stack pointer vary (16-byte
   alignment). Each `su` execution re-randomizes them. The PoC tests one guess
   per execution in parallel, with an effective success probability of about
   `1 / 4105` per attempt.

See [`WRITEUP.md`](WRITEUP.md) for the full analysis, heap-allocation trace,
stack layout, format-string arithmetic, UTF-7 behavior, and build calibration.

## Scope and Limitations

- **Single calibrated target.** Heap and stack offsets depend on the exact
  glibc, `su`, architecture, and localization data. Other Ubuntu releases,
  architectures, or `su` builds require independent calibration.
- **Brute-force step.** Twelve bits of stack ASLR are guessed by re-executing
  `su`. Runtime is probabilistic. The default 40,000-attempt cap leaves a
  failure probability of about `5.9e-5`.
- **Catalog dependency.** The German util-linux catalog must be installed. The
  chain uses that specific translated warning as its unterminated prefix.
- **No persistence.** The PoC runs only the caller-specified command as uid 0
  and prints its output. It does not modify system files or install a backdoor.
- **Fixed upstream.** Systems with glibc containing commit
  `360590d3b2339f1418e82806c334a3dffc7313e7` are not vulnerable to this
  trigger.

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `layout probe FAILED` / `Prerequisite check failed` | Patched glibc, wrong `su` build, missing catalog, or wrong architecture. Compare the versions and hashes in [Prerequisites](#prerequisites). |
| `Missing German util-linux translation catalog` | Install it: `sudo apt-get install -y language-pack-de`. |
| `must be setuid root` | `/usr/bin/su` is missing mode `4755` or root ownership. Restore it as an administrator in your lab environment. |
| `Run this as a normal unprivileged user, not as root` | Do not invoke `oneclick.py` with `sudo`; the proof must start unprivileged. |
| `No root after 40000 attempts` | Unlucky run (about `0.006%` chance). Retry or raise `--attempts`; confirm `--probe-only` passes. |
| `differs from the calibrated build` warning | The probe decides compatibility and fails on incompatible binaries. The stock calibrated build matches this hash. |

## Remediation

Upgrade glibc to a build containing upstream commit
`360590d3b2339f1418e82806c334a3dffc7313e7`. The fix adds `OUTPUT_CHARSET` to
`UNSECURE_ENVVARS` and switches the lookup to `__libc_secure_getenv()`, so
`AT_SECURE` processes ignore attacker-controlled values.

- **Ubuntu 22.04:** fixed in `2.35-0ubuntu3.19` or later (`2.35-0ubuntu3.20`
  was available during testing).
- After upgrading, re-run `python3 ./exploit.py --probe-only`; expect the probe
  to fail because `OUTPUT_CHARSET` is ignored in `AT_SECURE` mode.

If you pinned `libc6` to a vulnerable version in a lab environment, restore the
patched packages with:

```sh
sudo apt-mark unhold libc6 libc6-dbg libc-bin
sudo apt-get update
sudo apt-get install --only-upgrade libc6 libc6-dbg libc-bin
```

Optional cleanup of research tooling and the German catalog:

```sh
sudo apt-get remove language-pack-de gdb ltrace util-linux-locales
sudo apt-get autoremove
```

Keep the German language pack installed while reproducing the PoC; the probe
fails without the `util-linux.mo` catalog.

## References

- glibchit: CVE-2026-136270 / GLIBC-SA-2026-0033, <https://glibchit.com/>
- Upstream glibc fix, commit `360590d3b2339f1418e82806c334a3dffc7313e7`:
  <https://sourceware.org/git/?p=glibc.git;a=commit;h=360590d3b2339f1418e82806c334a3dffc7313e7>
- CVE record: <https://www.cve.org/CVERecord?id=CVE-2026-136270>
- Detailed analysis in this repository: [`WRITEUP.md`](WRITEUP.md)

## License

Released under the [MIT License](LICENSE).
