# Snapshot locale PoC · banshpalharsh/emacs-ses-etags-rce-poc

- URL originale: https://github.com/banshpalharsh/emacs-ses-etags-rce-poc
- Preso il: 2026-12-25
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# CVE-2026-155801 and CVE-2026-155802 PoC: GNU Emacs arbitrary code execution exploit

Proof of concept (PoC) exploits for **CVE-2026-155801** (code execution when opening a crafted SES file) and **CVE-2026-155802** (command injection through file names in etags-regen) in GNU Emacs, found and reported by [Harsh Banshpal](https://github.com/banshpalharsh).

| CVE | Component | Trigger | Affected | Fix |
|---|---|---|---|---|
| [CVE-2026-155801](CVE-2026-155801-ses/) | SES spreadsheets (`ses.el`) | Opening a file | Probably 25.2 and newer¹ | [`f1fee829`](https://github.com/emacs-mirror/emacs/commit/f1fee8291127b090046e3c2f3b442ecd15334ae8) |
| [CVE-2026-155802](CVE-2026-155802-etags-regen/) | `etags-regen.el` | Pressing `M-.` in a crafted repository | 30.1 and newer | [`25a99b0a`](https://github.com/emacs-mirror/emacs/commit/25a99b0a22335e7b66263a0fb64f353e4dbb1b8e) |

¹ Range as given in the [oss-security announcement](https://www.openwall.com/lists/oss-security/2026/12/22/21), which notes it is not rigorously confirmed. I tested 29.3, 30.2, 31.1 and master.

> [!WARNING]
> Use this only on systems you own, preferably in a throwaway VM. Opening `budget.ses` in a vulnerable Emacs runs its payload. The payloads are harmless: they only write the output of `id` (and `date`) to a file.

## PoC example

**Full walkthrough with a screenshot for every step: [poc-example/README.md](poc-example/README.md)**

### CVE-2026-155801: open a file, code runs

```bash
emacs -Q -nw CVE-2026-155801-ses/budget.ses
```

No key was pressed. The mode line shows the payload's text, and a second terminal shows the output of `id`:

![SES exploit](poc-example/ses/step-3-result.png)

### CVE-2026-155802: press `M-.`, code runs

```bash
./CVE-2026-155802-etags-regen/make_repo.sh /tmp/etags-regen-poc
emacs -Q -nw /tmp/etags-regen-poc/victim/main.c
```

Put the cursor on `helper` in line 3 and press `M-.`. The shell runs parts of the file name as commands:

![etags-regen exploit](poc-example/etags-regen/step-3-after-M-dot.png)

The command's output is now in a new file:

![etags-regen result](poc-example/etags-regen/step-4-result.png)

## Quick check

Linux only. Needs `bash`, `git`, `emacs`, `etags`, and `script` from util-linux.

```bash
./CVE-2026-155801-ses/check.sh
./CVE-2026-155802-etags-regen/check.sh
```

To test another build:

```bash
EMACS=/path/to/emacs ./CVE-2026-155801-ses/check.sh
```

Each script prints `VULNERABLE` or `NOT VULNERABLE`, or `INCONCLUSIVE` if the test itself did not work. The root cause of each bug is explained in its CVE folder.

## Test results

| Emacs | CVE-2026-155801 | CVE-2026-155802 |
|---|---|---|
| 29.3 (Ubuntu 24.04 package) | Vulnerable | Not affected (feature not present) |
| 30.2 | Vulnerable | Vulnerable |
| 31.1 | Vulnerable | Vulnerable |
| master before the fix (`8539588b0d8a`) | Vulnerable | Vulnerable |
| `emacs-31` branch with both fixes (`f1fee829`) | Fixed | Fixed |

Both checks on the fixed build. It reports itself as 31.2 because it was built from the `emacs-31` branch, ahead of the release:

![Fixed build](poc-example/fixed-version-check.png)

## What to do

- Update to Emacs 31.2 once it is released. `31.2-rc1` was tagged before the fixes and does **not** contain them.
- Or install your distribution's security update, or apply the two commits linked above.

## Timeline (2026)

| Date | Event |
|---|---|
| 14 Dec | Reported privately to the Emacs maintainers, who replied the same day |
| 15 Dec | etags-regen patch by Dmitry Gutov |
| 18 Dec | SES patch by Sean Whitton, both issues sent to the private distros list |
| 19 Dec | CVE IDs assigned by Red Hat |
| 22 Dec | Fixes pushed and [announced on oss-security](https://www.openwall.com/lists/oss-security/2026/12/22/21) |

## References

| | CVE-2026-155801 | CVE-2026-155802 |
|---|---|---|
| Red Hat advisory | [Important, CVSS 7.8](https://access.redhat.com/security/cve/cve-2026-155801) | [Important, CVSS 7.8](https://access.redhat.com/security/cve/cve-2026-155802) |
| CVE record | [cve.org](https://www.cve.org/CVERecord?id=CVE-2026-155801) | [cve.org](https://www.cve.org/CVERecord?id=CVE-2026-155802) |
| Fix commit | [`f1fee829`](https://github.com/emacs-mirror/emacs/commit/f1fee8291127b090046e3c2f3b442ecd15334ae8) | [`25a99b0a`](https://github.com/emacs-mirror/emacs/commit/25a99b0a22335e7b66263a0fb64f353e4dbb1b8e) |

Announcement for both: [oss-security, 22 December 2026](https://www.openwall.com/lists/oss-security/2026/12/22/21)

## Credits

- **Discovery:** Harsh Banshpal
- **Fixes:** Sean Whitton (SES), Dmitry Gutov (etags-regen)
- **CVE assignment:** Red Hat Product Security
