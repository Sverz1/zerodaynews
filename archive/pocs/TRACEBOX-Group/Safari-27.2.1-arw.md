# Snapshot locale PoC · TRACEBOX-Group/Safari-27.2.1-arw

- URL originale: https://github.com/TRACEBOX-Group/Safari-27.2.1-arw
- Preso il: 2027-01-02
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# Safari 27.2.1 — ARW CVE-2026-132519  (Fixed in Safari 27.3)

Tested on **iOS 27.2.1 (build 24B156)**, proven on an iPhone 16 Pro, Macbook M5 Pro (MTE) and Macbook M4 (27.2.1)

It can be tested on all Safari 27 versions

1. **ARW.js** — CVE-2026-132519 (WebKit BZ 328108): an FTL `for-in`
   EnumeratorPutByVal lane confusion in JavaScriptCore yields `addrof` and
   check-free `read64` / `write64` over the whole address space (a wasm
   portable-binding alias), then disables the GC for stability.
2. **index.html** — runs the exploit in a Worker and streams the log.
3. **server.js** — serves the page over HTTPS (self-signed) and collects
   telemetry. (WebcontentEnhancedSecurity requires HTTPS)
4. **generate_cert.py** — generates the self-signed certificate
   (`certs/cert.pem` + `certs/key.pem`) on first run.

> **Note:** this public build runs the **ARW stage only** (CVE-2026-132519). No Pacbypass is demonstrated

## Run

```bash
node server.js               # 0.0.0.0:8093, generates certs/ on first run
```

The server runs `python3 generate_cert.py` automatically when `certs/` is
missing. To (re)generate manually:

```bash
python3 generate_cert.py    # uses `cryptography` if installed, else openssl
```

On the phone's Safari (same Wi-Fi): open `https://<mac-ip>:8093/`, then accept
the certificate warning ("Show Details" → "visit website").

**Why HTTPS:** iOS 26+ disables the JavaScript JIT on insecure http pages,
and the FTL lane confusion needs the JIT. A secure context — any certificate
the user accepts — gives the exploit a JIT-enabled WebContent process. When
Safari silently falls back to plaintext HTTP on the same port (its
https-upgrade probe rejects self-signed certs), the server answers with a
301 back to HTTPS. If the page ever logs `LANE-DIED`, the JIT is off in
that context.

`certs/` and `server.log` are generated locally for your testing.


For authorized security research only.
