# Snapshot locale PoC · 3j27/sl0pra1n

- URL originale: https://github.com/3j27/sl0pra1n
- Preso il: 2026-12-29
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# sl0pra1n - iOS 27.0 exploit chain

Safari → fakeobj/addrof → arbitrary r/w → IA/0/0 x0-x5 native calls

Tested primarily on iOS 27.0 (24A437) on an iPhone Air (A19 Pro, iPhone18,4),
and also on vPhone using 27.0/24A437/iPhone18,2 and 27.0.1/24A446/iPhone99,11.

Bugs used:

- **CVE-2026-112615** — WebKit `Style::Scope::createOrFindSharedShadowTreeResolver`
  UAF (WebKit Bugzilla 324735, fixed in iOS/Safari 27.2): the font-promise
  re-entry trigger, fake `JSTouch` leak, aimed `Style::Resolver` free,
  `PointerEvent` reclaim, and `addrof`.
  Credit: **OpenAI Codex Security - Amy Burnett, Euntae Jang, Chris Rohlf
  with Anthropic Research** (Apple Safari 27.2 advisory).
- **CVE-2026-111497** — Brotli block-switch OOB write in `libcompression` 1.0.9,
  reachable in WebContent through `DecompressionStream('brotli')`: the
  chosen-address byte-write engine used to build the fake DOM
  node/StringImpl/JSArray and arbitrary read/write.
  Credit: **OpenAI Codex Security - Khai Tran and Sylvie Mayer** (Google CNA
  CVE record; Apple's iOS 27.2.1 advisory lists no researcher credit).

Optionally:

- **CVE-2026-114015** - "boringfail" (fixed in 27.3.1), used as a setup-only
  TLS helper. Uses `07151129.xyz` for resolving link-local (169.254) addresses
  in order to reach the iPhone USB over HTTPS. DNS-only; the server is not
  contacted. If you don't want to use realssl, or it fails, you can disable it
  with `--no-boringfail` and install your own CA root certificate instead; see
  `serve-ca-profile.py`.
  Credit: **Substrate**, with subsequent reports from **OpenAI Codex Security
  (Jeffrey Crowell, Tyler Nighswander with Anthropic Research, Katherine Joan
  Leaver)** (Apple advisory).
- **CVE-2026-113897** - 0x0c01 PropagateDragAndDrop WebKit Process Model,
  WebKit Bugzilla 328129, fixed in iOS/Safari 27.2. Exercised by the File
  Browser/CoreIPC grant helper, as a limited sandbox escape (narrow known-path
  reads only).
  Credit: **Mohit Negi (RootXLabs.ai), Stan S, Luke Francis, Jackson Kuja**
  (Apple advisory credit; fixed by Sihui Liu in WebKit commit
  `612064aca387`).
- **CVE-2026-132470** — Compression (`libcompression` LZFSE/LZVN via
  `com.apple.decmpfs` / `AppleFSCompressionTypeZlib.kext`, fixed in iOS 27.3;
  iOS 27.0/24A437 is in range): the freed-page kernel KASLR disclosure
  reachable from WebContent (`./pwn kaslr`, `sys.kaslr`, Halfboard Kernel lab).
  This release is a proof of concept for the KASLR leak only; it does not
  include a kernel read/write primitive. A truncated LZFSE `bvxn` stream is
  reported as fully decoded, so a compressed-file read returns pages the
  decompressor never initialized, exposing freed kernel stacks for frame-chain
  voting.
  Apple advisory impact: **“An app may be able to disclose kernel memory”**;
  description: **“A memory initialization issue was addressed with improved
  memory handling.”**
  Credit: Apple's iOS 27.3 advisory credits **Apple, an anonymous researcher**.
  **@ecc521** published the PoC for this bug.
- **CVE-2026-113910** — Compression (`AppleFSCompressionTypeZlib.kext`
  LZBITMAP via `com.apple.decmpfs`, fixed in iOS 27.2; iOS 27.0/24A437 is in
  range): the opt-in `--bug lzbitmap` mode of `./pwn kaslr`, `sys.kaslr`, and
  the Halfboard Kernel lab. The LZBITMAP fast path does not validate copy
  periods below 8; period 0 copies uninitialized UPL page bytes onto
  themselves, exposing stale kernel pages. Also a kernel memory disclosure
  only; no kernel read/write. Credit: **@ecc521** (public "Self-Copy" PoC and
  writeup).

<img src="sl0pra1n.gif" width="320" alt="Chain log completing, CHAIN COMPLETED flash, and launcher home appearing (short demo)">

**Complete demo video on X: [https://x.com/\_\_jeff_________/status/2136572527702847776](https://x.com/__jeff_________/status/2136572527702847776)**

## Overview

`./pwn` is the single entry point. It starts an in-process HTTPS listener,
serves the chain page, drives Safari on a supported device, and waits for the
page to report its stages through `/beacon/*`.

1. `server.py` serves the chain page and assets over HTTPS/HTTP and appends
   every `/beacon/*` request to `data/beacons.log`.
2. The page (`w18-gcquiet4-gck-quiet2-pq.html`) loads `prims-portable-15.js`,
   `chainframe.html` (via `/nolldb/` or `/frames/`), and — with `?nc=1` — the
   generated `nc-native.js`.
3. The 112615 UAF leaks a live `Node*` and provides `addrof`; the 111497 Brotli
   writes build fake objects and retarget a JSArray butterfly for arbitrary
   read/write.
4. The native-call stage plants a live `UText`/`UTextFuncs` provider table and
   dispatches an already `IA/0/0`-signed cache slot with controlled integer
   arguments (x0–x3 at invoke; the two-call setter → dispatcher composition
   gives x0,x2,x3,x4,x5 at the final target while x1 remains the signed callee
   qword).
5. The Python pwn drives Safari (fresh renderer per roll), tails beacons, gates
   on `/pl/install`, `/pl/selftest`, and `/pl/phasec`, and holds the tab.

Clean-checkout setup and host/device prerequisites are in [Setup](#setup)
below. [`RESEARCH.md`](RESEARCH.md) entry 3.5.1 records the tested
host/tool versions, legal IPSW/DSC hashes, offset provenance, the single
supported path, and the manual live gate.

## Prerequisites

- **Tested live host:** macOS is the tested live host (CoreDevice HID via
  `pymobiledevice3`, `networksetup`/`ifconfig`, `trust-ca.sh`). Linux can run the
  offline test suite and the Python pwn/server; `server.py` has a portable
  IPv4 fallback (`ip -4 -o addr show` / UDP-route probe), and `./pwn --check`
  fails with an actionable message when only loopback is available.
- **Python host tools:** Python 3.10+ (tested 3.14.9), `openssl` (required
  for local TLS minting and boringfail validation), and
  [`uv`](https://docs.astral.sh/uv/getting-started/installation/). Run with
  `uv run --with-requirements requirements.txt ./pwn`; uv installs the pinned
  `pymobiledevice3==11.75.0` automatically (see [Setup](#setup)).
- **HID helper:** the Python `./pwn` recovery path (HID open), `--no-automation`,
  `--unlock`, and `tools/trust-ca.sh` use `pymobiledevice3` CoreDevice HID
  (`developer core-device hid` / `universal-hid-service`).
- **Supported device:** an iPhone on iOS 27.0 or 27.0.1 connected over USB
  (tested primarily on iPhone Air, 24A437; `native-call/target_gate.py`
  refuses other builds before any page load). Trust the computer on the
  phone, enable **Safari → Advanced → Web Inspector** and **Remote
  Automation**, and for HID also enable Developer Mode, mount the
  Developer Disk Image, and keep the screen unlocked. Select a device with
  `--udid` / `W18_UDID` when more than one is attached.
- **Link-local reachability:** the phone must be able to reach the host over
  the USB link-local network (`169.254.x.x`) or the hotspot LAN. Confirm the
  host has a non-loopback IPv4 address on the device-facing interface and
  that Safari on the phone can load the server URL before trying to run the
  chain.
- **HTTPS:** the chain page is served over HTTPS because plain HTTP to a
  non-loopback address selects WebContent `EnhancedSecurity` with a
  different/slower TZone process name. There are two ways to get a trusted
  certificate:
  1. **Default — CVE-2026-114015 ("boringfail"):** no device profile is
     needed. The server uses a malformed leaf plus a genuine public wildcard
     chain for the third-party DNS suffix `wnemaa4u.07151129.xyz`, which
     resolves the dashed IPv4 link-local host name. The suffix is DNS/SNI
     only; the server is never contacted. `openssl` is required to validate/
     load the chain. The runtime is strictly offline and the embedded chain
     expires `2027-03-05T03:18:38Z` (see `boringfail_embedded.py`). Disable
     with `--no-boringfail` / `W18_BORINGFAIL=0` if you prefer not to use it.
  2. **Your own CA:** run `./serve-ca-profile.py --create`, install
     `data/ca.mobileconfig` on the phone and enable full trust for
     `w18 Air Test CA`, then run with `--no-boringfail`. The server signs
     `data/server.pem` with `data/ca.pem`/`data/ca.key`; you can also pin an
     existing leaf with `W18_CERT`/`W18_KEY`. `tools/trust-ca.sh` (macOS)
     plus the OCR helpers can automate/verify the trust prompt; full trust is
     a user-only decision and cannot be silently automated.
- **Manual device setup:** unlock the phone, install/trust the CA profile if
  you are not using boringfail, and enable Web Inspector and Remote
  Automation in Safari settings. Those steps are manual; the pwn can
  open/force-quit Safari but cannot click through certificate or settings
  prompts.

## Setup

### 1. Host prerequisites

- **Live host:** macOS is the tested live host. Linux is supported for the
  offline test suite and Python server/pwn, with portable IPv4 discovery in
  `server.py`; the macOS-only `tools/trust-ca.sh` automation and CoreDevice
  HID steps are not available there. `./pwn --check` reports a
  loopback-only host as a failure with guidance.
- **Python:** 3.10+ (tested 3.14.9).
- **OpenSSL:** `openssl` on `PATH` (or `/usr/bin/openssl`). It is **required**
  for the Python `./pwn`/`server.py` local TLS certificate minting and
  boringfail validation/loading.
- **`uv`:** install uv from
  <https://docs.astral.sh/uv/getting-started/installation/>. `uv` installs the
  pinned `pymobiledevice3==11.75.0` (CLI + module) automatically.
- **Device HID:** the Python HID open path uses the pinned `pymobiledevice3`
  package's CoreDevice HID (`developer core-device hid` and
  `universal-hid-service`).

### 2. Install uv and run

Install `uv` from <https://docs.astral.sh/uv/getting-started/installation/>,
then from the checkout:

```sh
uv run --with-requirements requirements.txt ./pwn --check
uv run --with-requirements requirements.txt ./pwn
```

`uv` installs the pinned dependencies in `requirements.txt` automatically and
runs `./pwn` in the same environment.

### 3. Device prerequisites

- Connect the iPhone over USB and **Trust** the computer on the device.
- Enable **Settings → Apps → Safari → Advanced → Web Inspector** and
  **Remote Automation** (both ON).
- For HID paths (bare `./pwn` recovery, `--no-automation`,
  `--unlock`): enable **Developer Mode**, mount the Developer Disk Image
  (DDI), and keep the screen unlocked.
- With more than one device attached, choose one with `--udid <UDID>` or
  `W18_UDID=<UDID>` (one attached device is used automatically; several with
  none named are listed and exit 2).

### 4. TLS: boringfail (default) or local CA

**Default — boringfail (no device profile):** `./pwn` uses CVE-2026-114015
by default; it needs `openssl` but no installed profile. The embedded chain
expires `2027-03-05T03:18:38Z`; renewal is manual/offline (see [Devices,
targets, and runtime data](#devices-targets-and-runtime-data)).

**Local CA alternative:**

```sh
./serve-ca-profile.py --create       # writes data/ca.pem, data/ca.key (0600),
                                     # data/ca.mobileconfig (root profile)
./serve-ca-profile.py --port 8080    # serve the profile over plain HTTP
```

1. On the phone, open `http://<host-ip>:8080/ca.mobileconfig` in Safari and
   allow the profile download.
2. Within ~8 minutes: **Settings → Profile Downloaded → w18 Air Test CA →
   Install** (passcode may be required).
3. **Mandatory:** **Settings → General → About → Certificate Trust Settings →
   enable full trust** for `w18 Air Test CA` → Continue.
4. Run with `./pwn --no-boringfail` (or `W18_BORINGFAIL=0`).

`./serve-ca-profile.py --create` reuses an existing `data/ca.pem`/`ca.key`
pair so device trust is preserved; pass `--force` to regenerate it (the phone
must trust the new root again). The server mints `data/server.pem` +
`data/server.key` signed by that CA (override paths with
`W18_CA_PEM`/`W18_CA_KEY`), or serves a pinned pair verbatim with
`W18_CERT`/`W18_KEY`. `W18_CA_PROFILE` overrides the profile path. On macOS,
`tools/trust-ca.sh --udid <UDID>` can automate/verify the install + trust
stages; on Linux install the profile manually. Trust is a user-only decision.

### 5. Verify the installation

```sh
./pwn --check                                     # offline pre-flight: pmd CLI+module
                                                  # version, openssl, support,
                                                  # non-loopback IPv4, data dir, port
python3 native-call/target_gate.py devices        # attached devices + support verdicts
python3 native-call/target_gate.py check --udid <UDID>
python3 native-call/target_gate.py automation --udid <UDID>
python3 native-call/target_gate.py inspector --udid <UDID>
```

Listener smoke (no device driven; exits after 2 s):

```sh
./pwn --rolls 0 --port 9443 --data tmp/datafg --serve-for 2
# in another shell:
curl -sk https://127.0.0.1:9443/params/levers
```

`./pwn --check` exits 0 only when every check passes and prints a structured
`check: N ok, M failed` summary with install hints on failure (rc 2).

**Bare `./pwn` recovery path:** bare `./pwn` is `./pwn recover`, which opens
Safari through the **HID** path using `pymobiledevice3` CoreDevice HID (not a
WebDriver session) and therefore requires Developer Mode/DDI/unlocked screen.
`--no-automation` and `--unlock` also use pymobiledevice3 CoreDevice HID.

## Quickstart

To run the chain, attach an iOS device and execute:

```sh
./pwn
```

Bare `./pwn` is the self-contained recovery command: it starts its own
in-process HTTPS listener and drives the following loop.

1. **Full-chain-first (no probeD boot gate).** Recovery always runs the full
   chain. The old probe-first gate (confirm-2/settle/reroll loop) was removed:
   a probe is ~75 s vs ~101 s for a full pass and repeats the same FQ/HID-open
   overhead, so it is no longer cheaper than the roll it was protecting.
   `/probeD` (`?probe=1&skippool=1`) remains in the code as an explicit tool
   (`./pwn preflight` / `./pwn reroll`).
2. **Repeated-miss reboot (unbounded).** After 3 consecutive draw-shaped
   full-chain misses (`D_ZERO`, `D_HIGH`, `D_HIGH_PROBE`, `D_BAD`,
   `A_PHASE_DIE`, `STAGE_BAD`) with no normal landing, the driver reboots the
   iPhone only (`pymobiledevice3 diagnostics restart`) and tries the full
   chain again. Recovery does not run probeD; reboots are unbounded by default
   (`--no-reroll` disables, positive `--reroll-max` is an opt-in bound). A
   normal landing/HOLD_OK resets the streak and writes/refreshes the GOOD boot
   lock.
3. **Full-chain rolls (separate lottery).** The pwn loads the full chain page,
   drives Safari, tails `/beacon/*`, and gates on `/pl/install`,
   `/pl/selftest`, and `/pl/phasec`. The full-roll landing geometry is a
   separate draw from probeD, so this may take a few rolls. The protocol is
   tagless: one active page at a time, with fixed frame ids (`f1/f2/f3`) and
   success recognized globally from the beacon log (including a restored tab
   or page loaded before the current open). `D=0x0` gets a bounded grace window
   plus one same-URL reload before it counts as a miss. On a miss,
   `no-fake`/`done`, or early death, the pwn force-quits and relaunches Safari
   and retries on the **same boot** (no reboot). A successful pass typically
   takes on the order of a minute or two; the zero-tail pool phase is roughly
   ~11 s on Air.
4. **Hold and launcher.** When the gates pass, the run reaches `HOLD_OK` and
   keeps the listener and held tab live until Ctrl-C/SIGINT/SIGTERM (or
   `--hold-for SECS`). The page's `sl0pra1n` launcher/interface can then be
   used; see [Capabilities and primitives](#capabilities-and-primitives) for
   what the held page exposes. A `HOLD_OK` marker blocks further device
   actions: do not reboot, reload, navigate, or send HID input to a held
   device; `--clear-hold` is the explicit operator-approval way to remove a
   marker. `./pwn holdcheck` runs the read-only post-hold proof.

### What to expect while it runs

- **Expect reboots during the boot gate and retries during rolls.** The pwn
  handles both automatically; `tail -f data/logs/pwn-<target>.log` shows one
  line per roll/gate/end, and `./pwn status` shows the current run, port, and
  data directory.
- **Expect failures to be classified, not guessed.** Bad boots, `D_ZERO`,
  `D_HIGH`, landing misses, and crashes are recorded under
  `data/runs/pass-<N>/` (recovery) or `data/runs/run-<NNNN>/` (legacy
  foreground) and `data/crashes.tsv`; the supervisor retries rolls on the same
  boot and only reboots the iPhone after 3 consecutive draw-shaped full-chain
  misses (or when explicitly asked).
- **Do not disturb a held page.** Once `HOLD_OK` is reached, leave the phone
  and the Safari tab alone; the listener serves the launcher and eval channel
  until you stop the process. If you need to stop, use Ctrl-C (or
  `kill $(cat data/state/pwn.pid)`) and expect the next run to start from the
  boot gate again.

## Commands

| Command | What it does |
|---|---|
| `./pwn --check` | Offline pre-flight (pmd CLI/module 11.75.0, openssl, support, IPv4, data dir, port); exits without touching a device. |
| `./pwn` | Self-contained recovery (same as `./pwn recover`): in-process HTTPS server + empirical boot gate + rolls + hold. |
| `./pwn recover [--dry-run\|--verify-only]` | Read-only recovery checks; `--hold-for SECS` bounds the hold, `--no-probe` is a compatibility no-op (always full-chain-first), `--clear-hold` removes a valid HOLD-OK marker with explicit operator approval. |
| `./pwn go [--no-automation] [--confirm-probes 2] [--settle 20]` | Preflight draw probe → reboot-until-good on BAD-DRAW only → supervised roll → hold. |
| `./pwn --udid <UDID> --rolls 12` | Legacy explicit foreground sweep (requires explicit flags). |
| `./pwn status` / `./pwn hold` / `./pwn defuse` | Local status, hold proof, and defuse all-clear checks. |
| `./pwn eval '<js>'` | Eval channel on a held page (socket CLI also in `tools/ncctl.py`). |
| `./pwn kaslr [--plan\|--overnight\|--no-hold\|--bug lzfse\|lzbitmap\|...]` | CVE-2026-132470 (LZFSE, default) or CVE-2026-113910 (LZBITMAP) WebContent KASLR leak PoC: current-boot hold → fresh-file capture → host vote → verified publish/hold. See [`KASLR.md`](KASLR.md). |
| `./pwn preflight [--reroll]` / `./pwn reroll` / `./pwn reboot` | Fast TZone draw gate, reboot-until-good, or one iPhone reboot. |
| `./pwn serve [--guide]` | Serve-only manual guided mode (`/g`); no device driven. |
| `./pwn holdcheck` | Read-only post-HOLD proof (script-verified vs eval-verified). |
| `./pwn --attach-server URL` | Use an external listener instead of the built-in one (`W18_BASE_URL` also works). |

Other useful flags: `--visualize` shows the live beacon TUI; `--log PATH` /
`--no-log` / `--tee` control the stream log; `--http` requires
`--no-boringfail`. `./pwn recover` supports `--dry-run` and `--verify-only`
(read-only). See [`RESEARCH.md`](RESEARCH.md) entry 3.2.1 for exit codes,
recovery states, and actions that remain manual.

### Devices, targets, and runtime data

Two phones can be attached at once; resolve the device once with `--udid` /
`W18_UDID` (one attached device is used automatically; several attached with
none named lists them and exits 2). `W18_TARGET` selects the target name
(defaults to the configured target in `pwn_foreground.py`).
`W18_DATA` (default `<repo>/data`) and `W18_PORT` (default 8443, slides to the
next free unless explicitly named) make separate instances possible; a device
is claimed by one live instance. Use a dedicated directory for `W18_DATA`,
not the repository root. `W18_CERT`/`W18_KEY` pin an existing leaf; otherwise
`data/server.pem` + `data/server.key` are minted/reused and never committed.
`data/` and `.git/` are never served.

Environment knobs (CLI flags win where both exist):

| Variable | Meaning |
|---|---|
| `W18_UDID` / `--udid` | Device to drive when more than one is attached. |
| `W18_DATA` / `--data` | Data tree (default `<repo>/data`; disposable/git-ignored). |
| `W18_PORT` / `--port` | Listener port (default 8443; unasked slides to next free). |
| `W18_BASE_URL` / `--attach-server` | Use an external listener origin instead of binding one. |
| `W18_BORINGFAIL` / `--[no-]boringfail` | Default ON; `0`/`--no-boringfail` selects the local-CA path. |
| `W18_CERT` / `W18_KEY` | Pin an existing TLS leaf/key pair verbatim. |
| `W18_CA_PEM` / `W18_CA_KEY` | Override the local CA pair paths (default `data/ca.pem`, `data/ca.key`). |
| `W18_CA_PROFILE` | Override the CA root profile path (default `data/ca.mobileconfig`). |

The **vPhone** is a second target with the same ledger/classifier but is not
wired into `./pwn` on `main`. The vPhone support scripts are shipped:
`vphone_lib.py` (VM transport/RPC/beacon stream), `vphone-driver.py` (one
roll), and `vphone-ws.py` (non-interactive wshub operator CLI). They are
stdlib-only and configured with `W18_VPHONE_*` environment variables
(`W18_VPHONE_SSH`, `W18_VPHONE_VM`, `W18_VPHONE_BEACON`, etc.); see
`python3 vphone_lib.py --help` and `python3 vphone-driver.py --help`. VMs run
on a separate host; supported VM builds include 27.0.1/24A446 and
27.0/24A437. Note the per-VM one-writer lock, the VM screen-unlock keepalive,
and the 25-report crash store limit (`RESEARCH.md §3.4.4`).

`data/` is disposable and git-ignored: `beacons.log` (one append-only stream
per instance), `w18-events.jsonl`, `crashes.tsv`, `logs/pwn-<target>.log`,
`state/` (pid ledger, sweep-watch, boot/crash baselines), `runs/pass-<N>/`
(recovery; `run.log`, `state.json`, snapshots, crash diffs), legacy
`runs/run-<NNNN>/` (foreground driver), and `tls/`. There are no per-run tags:
one active run at a time, with anomaly bundles named `...-pass-<N>` and the
eval socket under `<run>/eval/ctl.sock`. Keep `data/` and `tmp/` out of git.

## Capabilities and primitives

### Native-call stage

The native-call stage is an **IA/0/0 invoke with controlled arguments**:
it reuses existing signed cache slots (pointer reuse, not a PAC signing
oracle). The invoke dispatch controls `x0–x3`; a two-call setter →
MediaToolbox dispatcher composition extends this to `x0, x2, x3, x4, x5`
with `x1` fixed to the signed callee qword. A second composition
(libwebrtc setter → CoreGraphics B2 primary, exposed by
`native-call/sys_extras.js`) exposes true `x0–x5` including chosen `x1`; it
was live-proven on vPhone Lemon 24A446 (memset + 6-arg `_mmap`, return
capture; `RESEARCH.md §1.2.8`). On physical Air 24A437, the standalone
MediaToolbox composition's live gates/T1/T2/T2b remain unrun/blocked by the
unaligned `read64Any` gate reader, so Air `x3/x5` independent live proof and
Air B2 remain open. `x6/x7` are not controlled, `x8` is a constrained chunk
control pointer, `x19/x20` are seeded, and the chain has no `SP`/`LR`/FP
(`v0–v7`) control.

The **retcap** gadget writes a 64-bit native return value back into the
chunk and is live-confirmed on the physical target and vPhone VM
(`native-call/retcap_final.js`; `RESEARCH.md §1.3`).

Details: `RESEARCH.md §1.2` (register control and compositions), §1.2.3
(final addresses/gates), §1.2.4 (`x6/x7` limits), §1.2.6 (prior-art
comparison), §1.3 (retcap).

### `window.sys` / page primitives

`window.sys` (aliased `window.NCSYS`) is a gated syscall battery over the
24A437 slots (41 libc slots on the physical target; `status()` reports
`bad`/`jscBad`), plus chain helpers `addrof`, `read64Any`, `write64Any`,
`fakeobj`, `NCX`, and `__pg`.

- **Live/libc surface:** identity (`geteuid`, `getuid`, `getgid`, `getegid`),
  `stat64`/`fstat64`/`lstat64`, `getcwd`, `access`, `probe`, file I/O
  (`open`/`close`/`read`/`write`/`lseek`/`writev`), guarded mutators
  (`unlink`/`rmdir`/`mkdir`/`chmod`/`fchmod`/`ftruncate`/`rename`/`mkpath`/
  `symlink`/`fsctl`/`fsync`/`umask`/`fcntl`), `readlink`, `mkstemp`/`mkdtemp`,
  `urandom`, `hosts`, `statfs`/`fstatfs`/`mounts`, `dup`, notifications,
  directory helpers (`opendir`/`readdir`/`closedir`/`listdir`/`readdirFd`/
  `parseDirents`), `repair`, and `adoptFd`. Writes are sandbox-bounded to the
  WebContent PluginKit container tmp; the renderer runs as uid/gid 501.
- **Memory operations:** `memset` and `memmove` are live-confirmed on the
  physical target with exact readback and commpage reads
  (`RESEARCH.md §1.3.5`, §1.5.1). `mapPage`/`mmap`/`mmapFixed` map one fixed
  anonymous RW 16 KB page via the signed SpotlightIndex wrapper, snapshotting
  and restoring the registry state; success requires `flag===1` and
  `restored===true`. This is **not a general mmap**: exec/JIT/shared-cache/
  file/tag mappings are refused, and TPRO/shared-cache/permanent targets can
  be left damaged (`RESEARCH.md §1.5.2`).
- **`munmap`:** tracked `sys.munmap` is allow-listed and protected-range
  checked. The syscall return is discarded and no existing channel verifies
  unmapping, so a clean call proves **call completion only** (`removed:false`,
  `verification:"unverified"`); repeats fail closed and untracked addresses
  are refused (`RESEARCH.md §1.5.3`, §1.5.2).

### Launcher and on-device tools

- **Launcher** (`tools/halfboard.html` + `tools/halfboard_inject.js`):
  a post-chain Springboard-style launcher with **9 visible apps** — Native
  Files, Log, Console, Memory, Syscalls, Browser, CoreIPC, Settings, Kernel —
  dock shortcuts, live/demo mode, and a `parent.__halfHost` adapter. It is injected
  automatically at QEND by the page glue (default ON; `?halfauto=0` /
  `?sysextras=0` opt out). Live-confirmed on a physical-target HOLD_OK. Manual
  eval injection and live iframe refresh are also supported.
  - **Browser app:** resolves URLs safely and never navigates the held page;
    same-origin pages use a sandboxed iframe (heavy documents excepted),
    cross-origin URLs use the validated `withUniversalAccess` fetch (restored
    immediately), capped at 1 MB and rendered script-free or as text.
  - **CoreIPC app:** user-clicked side-effect messages through the
    whitelisted `parent.__halfHost.coreipcCall` adapter (Set URL, Set Title,
    Clipboard String/URL, explicit raw `send`/`sendRaw`; no memory writes);
    `file:` URLs are refused. Sends are disabled until
    `native-call/sys_extras.js` is loaded (`window.sys.coreipc`).
  - Memory/SOP/String Lab/Syscall honestly report "primitives not available"
    when the chain is absent.
- **File Browser** (`tools/filebrowser.html` + `tools/fb_inject.js`): browses
  through `window.sys` (stat/open/read/listdir/statfs; writes guarded to
  PluginKit tmp). Its optional CoreIPC explicit-grant helper uses the 0x0c01
  `PropagateDragAndDrop` path (CVE-2026-113897) via `sys.coreipc`; live tests
  obtained only narrow `/System/Library` read tokens, not arbitrary
  outside-sandbox access. The **Read via Blob** action registers an internal
  file-backed blob and public blob URL, then fetches known exact paths (capped
  at 1 MiB); it does not enumerate directories or bypass DAC/data protection.
- **Other tools:** `tools/demo.html` + `demo_inject.js` (interactive demo
  overlay), `tools/browser-demo.html`, `tools/ncctl.py` (eval socket CLI),
  `tools/chain_reliability_stats.py` (reliability stats helper), and
  `tools/trust-ca.sh` + `ocr-boxes.swift` + `pixels.swift` +
  `probe-ca-trust.py` (local-CA provisioning/verification).

### Live / public APIs

| API / surface | role in the chain | status |
|---|---|---|
| `DecompressionStream('brotli')` | CVE-2026-111497 chosen-address byte writer | CONFIRMED reachable in WebContent; chain engine |
| `Intl.Segmenter` / `UText` / `UTextFuncs` | native-call provider dispatch target | CONFIRMED live gates/recipe; **not an ICU bug** |
| `Touch`/`PointerEvent`/`RenderButton`/`WebAssembly.Module`/TZone | 112615 reclaim/leak primitives | CONFIRMED live/reliability-dependent; not separate CVEs |
| `PublicKeyCredential.signalUnknownCredential` | WebAuthn `rpId` pointer gate toward `mapHostName` | API live-present; gate/lazy-init confirmed; JSC `__got` page remap refused (vPhone VM Foundation L2a anomaly; see limitations) |
| `WebGL2` / ANGLE Metal | struct-sampler OOB write candidate | live GPU crashes on physical target / vPhone VM 24A437; bounded all-zero leak test, public 27.2 fix; see limitations |
| `AudioDecoder` / `EncodedAudioChunk` | soft-link trigger for dyld/PCM path | live G1 trigger confirmed on physical target; `InterposeTupleAll` empty on physical target, count=5/cap=16 on a vPhone VM (TPRO writes blocked) |
| WebInspector automation/eval + HTTPS beacons | pwn/device control and evidence | CONFIRMED live via `pymobiledevice3`/WebInspector |
| `window.sys`/`NCSYS`, `NCX`, `addrof`, `read64Any`, `write64Any`, `fakeobj`, `__pg` | in-page exploitation API | CONFIRMED live on physical-target holds |

## Limitations

The main chain is userspace only (WebContent sandbox). `./pwn kaslr` adds the
CVE-2026-132470 (LZFSE, default) or CVE-2026-113910 (LZBITMAP, opt-in
`--bug lzbitmap`) kernel KASLR disclosure only; it does not provide kernel
read/write.

## What is not a bug / scope caveats

- **CVE-2026-132470 and CVE-2026-113910 are KASLR leak only:** the
  `./pwn kaslr` PoC demonstrates a WebContent-reachable kernel memory
  disclosure; it does not include kernel read/write or a separate kernel R/W
  exploit chain.
- **ICU** (`Intl.Segmenter`/`UText`) is the final indirect-call target, not a
  CVE; it operates on memory the exploit already corrupted.
- **Touch/PointerEvent/RenderButton/WebAssembly/TZone** are 112615
  leak/reclaim/allocator mechanics, not separate vulnerabilities.
- **JSC `addrof`/`fakeobj`/arbitrary R/W** is self-inflicted post-UAF/Brotli
  corruption, not a third JSC bug.
- **PAC bypass is not used:** the native rung reuses live IA/0/0-signed slots
  after a live qword gate; prior-art PAC bugs (CVE-2024-27834,
  CVE-2026-20700) are fixed on 27.0.1.
- **Reader/translate sampler crashes** and the `remove()` walk SIGSEGV are
  collateral from the poisoned DOM, not exploited vulnerabilities.
- Neighbouring WebKit CVEs (CVE-2026-112697, CVE-2026-28955, CVE-2026-43715)
  are not the bug used here.
- Scope: native-call is **WebContent-level**; "chain complete"/stage-chain
  walked does not mean kernel or out-of-process code execution. See
  `RESEARCH.md §3.5.3`.

## Tests

The `tests/` tree and `native-call/test_*.py` are included for offline
validation without a device; they are not needed for the live run.

- **Python:** 19 `tests/test_*.py` suites and 7 `native-call/test_*.py`
  suites (26 total). Run with `python3 <test.py>`.
- **JS/Node:** 37 runnable JS tests (`tests/test_*.js` plus
  `tests/halfboard_validate.js`) and the shared harness
  `tests/nc124_world.js` (38 `tests/*.js` files total; the harness is loaded
  by the JS tests, not run on its own). Run with `node <test.js>`.
- The full candidate-data checks in `tests/test_kaslr_ui.js` need the
  git-ignored cache `data/kaslr_slide_data.js`; generate it with
  `python3 tools/gen_kaslr_slide_data.py` (it resolves/auto-fetches the pinned
  24A437 kernelcache). Without the cache, that suite skips the candidate-data
  block and still runs the static/browser checks.
- **Test requirements:** `node` for the JS suites, `openssl` for the TLS/CA
  tests (`tests/test_boringfail*.py`, `tests/test_setup.py`), and Chromium
  for the seven browser suites (`tests/halfboard_validate.js`,
  `tests/test_fb_embed.js`, `tests/test_filebrowser_coreipc.js`,
  `tests/test_filebrowser_listdir.js`, `tests/test_filebrowser_mounts.js`,
  `tests/test_object_browser.js`, `tests/test_kaslr_ui.js`). Chromium is
  looked up at `/usr/bin/chromium` by default; set `CHROMIUM=/path/to/chromium`
  to override. Install Chromium to run those seven browser suites.
- Run the full offline suite from a clean release tree:

```sh
for t in tests/test_*.py native-call/test_*.py; do python3 "$t" || exit 1; done
for t in tests/test_*.js tests/halfboard_validate.js; do node "$t" || exit 1; done
```

The minimal pwn/server path is Python 3 with `requirements.txt`; the
server/pwn core is stdlib-only. Optional host tools used by helpers:
`qrencode` (terminal QR), `ssh` (vPhone path), and `node` (JS checks).
`openssl` and `pymobiledevice3==11.75.0` are required for the live path
(see [Setup](#setup)).

## Essential files

The user-facing inventory below covers what is needed to run the chain and
experience the launcher/Browser, plus the offline validation suite. The full
manifest is described in [`RESEARCH.md`](RESEARCH.md) entry 3.5.2.

### 1. Minimum live path — run the chain

| File | Role |
|---|---|
| `pwn` | Single user entry point; bare `./pwn` runs recovery. |
| `pwn_foreground.py` | Foreground/integrated recovery process. |
| `pwn_cli.py` | Recovery state machine, boot gate, geometry reroll, hold proof, commands. |
| `pwn_driver.py` | Roll driver, beacon parsing, gate verdicts, clean-start/transaction logic. |
| `pwn_backend_air.py` | Physical-target backend: device IO, Safari/FQ, WebInspector/HID, crash pull. |
| `pwn_stream.py` | Beacon stream/tail and log teeing. |
| `pwn_phase.py` | Roll phase tracking. |
| `pwn_pagestate.py` | Page-state/reload tracking. |
| `pwn_preflight.py` | Tagless ProbeD draw gate, probe URL helpers, and parse utilities. |
| `pwn_reroll.py` | Boot lock, geometry reroll, USB wait/rebind. |
| `pwn_supervisor.py` | Supervisor/retry/crash-store orchestration. |
| `arroll.py` | Fast-abort roll path used by the pwn driver. |
| `c8classify.py` | Roll/beacon classification helpers. |
| `server.py` | In-process HTTPS/HTTP server, static page/asset serving, tagless beacon/event sink, `/status`, `/params`, `/r` short alias, manual guide. |
| `boringfail.py` | Setup-only CVE-2026-114015 TLS helper (default HTTPS path). |
| `boringfail_embedded.py` | Offline pinned public wildcard chain/root material for boringfail; no private key. |
| `serve-ca-profile.py` | Local-CA alternative setup helper: `--create` writes `data/ca.pem`, `data/ca.key` (0600), `data/ca.mobileconfig` (`com.apple.security.root`); serves the profile over plain HTTP. |
| `pwn_pmd.py` | Shared `pymobiledevice3` resolver, version checks, and install hints. |
| `requirements.txt` | Pinned Python dependencies: `pymobiledevice3==11.75.0` required live; `websockets` only `native-call/pwn.py`; `capstone` offline tools only. Core server/pwn is stdlib-only. |
| `w18-gcquiet4-gck-quiet2-pq.html` | Canonical chain page: 112615 UAF, 111497 Brotli R/W, native-call, zero-tail N=4 wide pool. |
| `prims-portable-15.js` | Page-side primitives and carrier/install/selftest/phaseC implementation. |
| `chainframe.html` | Aim/release/reclaim frame asset served via `/nolldb/` or `/frames/`. |
| `nc-native.js` | Generated native-call/page glue injected with `?nc=1`; keep in sync with `native-call/airpage.py`. |
| `guide.html` | Manual guided-mode page served at `/g`. |
| `index.html`, `favicon.ico`, `favicon.svg` | Landing/branding assets served by the server. |

`nc-native.js` is generated; do not hand-edit it. Verify or regenerate with:

```sh
python3 native-call/airpage.py --check      # verify nc-native.js is in sync (writes nothing)
python3 native-call/airpage.py --out nc-native.js
```

### 2. Operator tools and native-call runtime support

| File | Role |
|---|---|
| `vphone_lib.py`, `vphone-driver.py`, `vphone-ws.py` | vPhone transport, one-roll driver, and non-interactive wshub operator CLI (stdlib-only; not wired into `./pwn`). |
| `tools/ncctl.py` | Eval-socket CLI for a held roll. |
| `KASLR.md` | Operator notes for the CVE-2026-132470 (LZFSE) and CVE-2026-113910 (LZBITMAP, `--bug lzbitmap`) WebContent KASLR leak PoC (`./pwn kaslr`); includes limits, kernelcache fetch, host vote, and publish gates. |
| `tools/overnight_kaslr.py`, `tools/kaslr_fresh_exp.js`, `tools/w18eval.py`, `tools/w18eval_poll.py` | KASLR PoC orchestrator (LZFSE default or LZBITMAP via `--bug`), in-page fresh-file capture harness, and repo-local single-shot/persistent WebInspector helpers. |
| `tools/kaslr_slide_host.py`, `tools/gen_kaslr_slide_data.py` | Host KASLR voter and candidate-cache generator; writes git-ignored `data/kaslr_slide_data.js` (served at `/kaslr_slide_data.js`). |
| `tools/kernelcache_fetch.py` | Pinned iPhone18,4 24A437 kernelcache resolver/cache (auto-fetches only the ~23.5 MB ZIP64 member from Apple's IPSW and verifies SHA-256/UUID). |
| `tools/chain_reliability_stats.py` | Reliability statistics helper. |
| `tools/trust-ca.sh`, `tools/probe-ca-trust.py`, `tools/ocr-boxes.swift`, `tools/pixels.swift` | Optional local-CA provisioning/verification path when not using boringfail. |
| `native-call/airpage.py` | Generator/source for `nc-native.js`; also contains page glue/helpers. |
| `native-call/offsets.json`, `native-call/offsets.py` | Device/build-keyed slot tables and resolver. |
| `native-call/target_gate.py` | Refuses unsupported builds before page load. |
| `native-call/prims.py`, `sitea.py`, `emit.py`, `marker.py`, `pwn.py`, `timefmt.py`, `bulk.py`, `audit_caps.py` | Native-call helpers/emitters/probes used by the chain and offline tooling. |
| `native-call/x05_final.js`, `native-call/retcap_final.js`, `native-call/g1_invoke_probe.js` | In-page native-call helpers/probes. |
| `native-call/sys_extras.js`, `native-call/readdir_ext.js`, `native-call/readdir_probe.js`, `native-call/statfs_probe.js` | Optional syscall/extras extensions loaded by the launcher/tools. |

### 3. Full experience — launcher and Browser

| File | Role |
|---|---|
| `tools/halfboard.html` | Post-chain **sl0pra1n launcher** (9 visible apps: Native Files, Log, Console, Memory, Syscalls, Browser, CoreIPC, Settings, Kernel; internal `halfboard*` naming retained). |
| `tools/halfboard_inject.js` | Launcher overlay injector / `parent.__halfHost` adapter / QEND auto-mount. |
| `tools/filebrowser.html`, `tools/fb_inject.js` | File Browser UI and injector; uses `window.sys`; optional CoreIPC 0x0c01 grant helper and 0x026d/0x0269 blob-read action. |
| `tools/sys_extras_inject.js` | Loads `native-call/sys_extras.js` into `window.sys` without reloading the held page. |
| `tools/demo.html`, `tools/demo_inject.js`, `tools/browser-demo.html` | Interactive demo/Browser demo assets. |

Launcher auto-load is driven by the page glue at QEND (`?halfauto=0` /
`?sysextras=0` opt out); manual eval injection and live iframe refresh are
also supported.

### 4. Tests

The `tests/` tree and `native-call/test_*.py` are shipped for offline
validation; see [Tests](#tests) above.

## Research notes

Additional details are available in [`RESEARCH.md`](RESEARCH.md).
