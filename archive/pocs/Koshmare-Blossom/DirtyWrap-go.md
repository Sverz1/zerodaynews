# Snapshot locale PoC · Koshmare-Blossom/DirtyWrap-go

- URL originale: https://github.com/Koshmare-Blossom/DirtyWrap-go
- Preso il: 2026-12-26
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# dirtywrap-go

> Hold the record open. Let the cursor fall on the page cache.

Go port of [DirtyWrap](https://github.com/AgusNicco/DirtyWrap) - a page cache corruption bug in the Linux **tls** module. Same primitive, same two routes.

## How it works (tl;dr)

The bug is in `sk_msg_clone()`'s copy-cursor handling on the software-kTLS send path. With a TLS record held open (`MSG_MORE` / `SPLICE_F_MORE`), splicing the target file's page-cache pages into the record and then coalescing an adjacent scatterlist entry leaves the copy cursor pointing at the *stale* file pages. A following `send()` writes attacker bytes straight onto them.

The page is never marked dirty, so the write is not expected to reach disk. It corrupts only the in-memory page cache of a readable file - here `/bin/su`.

**What gets written**

34 bytes of x86-64 shellcode over the ELF entry point: `setuid(0)` then `execve("/bin/sh")`. `/bin/su` is setuid-root, so the next process that runs it begins executing our shellcode as root.

**Two routes, one primitive**

- **deterministic** - kernels ≥ 6.5 (those with `splice_to_socket`). Tried first.
- **race** - older kernels. A helper goroutine, pinned to its own OS thread, interleaves two `send()`s with the splices to land the same coalescing.

Each pass only ever writes within a single page, and re-reads the target to find the first byte not yet correct, so it is self-healing across passes. If the deterministic route makes no progress, it drops to the race route automatically.

## Usage

```bash
go build -o dirtywrap-go .
./dirtywrap-go
```

Run as an **unprivileged** user. On success it `exec()`s `/bin/su`, whose page cache now starts with the shellcode, dropping you into a root shell. For authorized testing only.

The `tls` module is pulled in automatically (a bond interface created in a throwaway user+net namespace autoloads `bonding`, which depends on `tls`).

### Cleanup

The on-disk binary is untouched - page cache only. Evict it:

```bash
echo 3 | tee /proc/sys/vm/drop_caches
```

## Requirements

- Linux - unpatched kernel, software kTLS (`tls` module) reachable
- Unprivileged user namespaces usable (or `aa-exec -p rpm` available on Ubuntu)
- No external Go deps beyond `golang.org/x/sys`

## Files

| file | what |
|---|---|
| `main.go` | constants, shellcode, flow, final `exec` |
| `ktls.go` | loopback self-connect, TLS ULP attach, module autoload, plumbing |
| `overwrite.go` | the page-bounded overwrite loop, both routes, the race helper |

## Credits

- **Juan Agustin Niccolini** - original DirtyWrap PoC (MIT)
