# Snapshot locale PoC · luckythandel/archivist-vm

- URL originale: https://github.com/luckythandel/archivist-vm
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# Archivist — Vulnerable VM (Hard)

**Archivist** is a deliberately vulnerable virtual machine, built as a Hard-difficulty
attack-chain lab. It was originally developed for the OffSec UGC (User Generated Content)
program, and is published here openly for the community to practice on.

> **Type:** Chain · CVE-based · Attack · Hard
> **CVE:** CVE-2026-109619
> **Flags:** 2 — `local.txt` (user, Intermediate) and `proof.txt` (root, Hard)

---

## Scenario

Fictional document-archival firm **Nordvale Records Management** left its archival
server — *Archivist* — in a post-incident state. An attacker who begins with nothing
but anonymous FTP access can walk the chain all the way to root.

- **Guest OS:** Debian 13
- **Services:** Apache (corp site `:80`, HR portal `:8080`), vsftpd (read-only
  anonymous `:21`), rsyncd (`:873`), OpenSSH (`:22`, key-only `dev`)
- **PHP:** pinned to the unpatched Debian pool build `8.4.24-1~deb13u1`
  (fixed upstream in `8.4.27`)

The full spoiler walkthrough is in [`walkthrough.pdf`](walkthrough.pdf), and a
write-up with screenshots lives in [`writeup/`](writeup/).

## Files in this repository

| Path | Description |
|---|---|
| `autopwn.sh` | Automated exploitation script — full chain, both flags, 5 steps |
| `build-guide.md` | Step-by-step guide to rebuild the VM from scratch |
| `walkthrough.pdf` | Complete spoiler walkthrough |
| `writeup/` | Markdown + HTML write-up with screenshots |
| `mitre_mapping.md` | MITRE ATT&CK mapping of every technique used in the lab |
| `exploit/` | Individual exploit scripts (session-RCE PoC, pivot, payload generator) |
| `verify/` | Chain verification scripts used during testing |

The VM disk image (`Archivist.ova`) is distributed via
[Releases](../../releases) — it is too large for the git repository.

> `credentials.txt` (flag values and intended credentials) is **not** published,
> so players can't spoil the lab with a quick search. Lab operators can derive
> everything from `build-guide.md`.

## Running the VM

1. Download `Archivist.ova` from the latest release.
2. Import into VirtualBox (or VMware): *File → Import Appliance*.
3. Use a host-only or NAT network.
4. Boot, find the VM's IP, and start enumerating. Good luck.

## Verifying with autopwn

After importing, you can sanity-check the machine end-to-end:

```bash
chmod +x autopwn.sh
./autopwn.sh <target-ip>
```

All 5 steps should PASS and both flags should be recovered.

## Build it yourself

See [`build-guide.md`](build-guide.md) for the complete provisioning recipe.

## Disclaimer

This machine is provided **for educational purposes and authorized practice only**.
Run it only in an isolated lab network. Do not deploy it on any network you do not own,
and do not use the techniques demonstrated here against systems you are not
explicitly authorized to test.

## Background

Archivist was prepared for the OffSec UGC program but could not be submitted:
the Q4 2026 quota for Attack chain labs (shared across all UGC authors) filled up
before submission. Rather than let it sit on a disk, it is released here for the
community. Feedback, issues, and write-ups are welcome.
