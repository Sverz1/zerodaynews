# Snapshot locale PoC · gewenbo01-debug/modeguard-x402

- URL originale: https://github.com/gewenbo01-debug/modeguard-x402
- Preso il: 2027-01-02
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# ModeGuard x402 · Editor Modeline, File-Open RCE & Untrusted Repo Firewall

Deterministic sub-5ms 10-rule firewall (`MOD-01..MOD-10`) against **CVE-2026-160591 (`GHSA-f7c2-f595-5frh`)** Vim modeline terminal keycode RCE, untrusted `.exrc`/`.nvim.lua` startup scripts, terminal escape smuggling, VS Code `runOn: folderOpen` tasks & workspace binary hijacks, Emacs `eval:` blocks, and Git `.gitattributes` `clean`/`smudge`/`diff` traps — with hardened config synthesis over REST, x402 Base USDC (`$0.01`), Streamable HTTP MCP, and zero-dependency `stdio` CLI.

## Links
- **Live App:** [modeguard.psyverse.fun](https://modeguard.psyverse.fun)
- **Streamable HTTP MCP:** `https://modeguard.psyverse.fun/mcp`
- **Glama Connector:** [glama.ai/mcp/connectors/io.github.gewenbo01-debug/modeguard-x402](https://glama.ai/mcp/connectors/io.github.gewenbo01-debug/modeguard-x402)
- **x402 Catalog:** [/.well-known/x402.json](https://modeguard.psyverse.fun/.well-known/x402.json)
- **OpenAPI:** [/openapi.json](https://modeguard.psyverse.fun/openapi.json)
- **Sovereign AI Hub:** [sovereign-ai.psyverse.fun](https://sovereign-ai.psyverse.fun)

## Local CLI & stdio MCP (Zero External Deps)
```bash
npx -y github:gewenbo01-debug/modeguard-x402 --audit --scenario vim_cve_2026_160591
npx -y github:gewenbo01-debug/modeguard-x402 --scan-dir .
npx -y github:gewenbo01-debug/modeguard-x402 --harden --editor vim
npx -y github:gewenbo01-debug/modeguard-x402 --tco --devs 10
npx -y github:gewenbo01-debug/modeguard-x402 --stdio
```

## Paid x402 Endpoints (Base USDC `eip155:8453`)
- `POST /api/mode/audit` (`$0.01` Base USDC) — 10-rule file-open RCE, modeline keycode & IDE workspace trap audit (`MOD-01..MOD-10`)
- `POST /api/mode/harden` (`$0.01` Base USDC) — Synthesize hardened `.vimrc`, `init.lua`, `.vscode/settings.json` & CI pre-open gate
- `POST /api/mode/tco` (`$0.01` Base USDC) — Annual Snyk/Wiz/Sonar seat savings vs $19 MIT ModeGuard kit
- `GET /api/mode/fixtures` (`$0.01` Base USDC) — Calibrated CVE-2026-160591 modeline, VS Code folderOpen & hardened config fixtures
