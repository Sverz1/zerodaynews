# Snapshot locale PoC · koalstingkdelaney-gif/ghostcorp-ui-tars-mitigation

- URL originale: https://github.com/koalstingkdelaney-gif/ghostcorp-ui-tars-mitigation
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# GhostCorp UI-TARS MCP Server Mitigation Kit — CVE-2026-81735

A free, public mitigation and remediation kit for **CVE-2026-81735**
(CVSS 10.0), the unauthenticated remote code execution flaw in the MCP
HTTP servers that ship with ByteDance's **UI-TARS-desktop** project.

## The vulnerability

The shared `mcp-http-server` library behind UI-TARS's MCP servers
listens on **every network interface** (`::`) when no host is supplied,
and the command and filesystem servers built on it apply **no
authentication**. Anyone who can reach the port can call the command
server's `run_command` / `run_script` tools and execute shell commands
with the permissions of the user who started the server (CWE-306:
missing authentication for a critical function). The CLI help text said
the default host was `localhost`. It was not.

- Reported privately to ByteDance by **Pluto Security** on
  **June 8, 2026**.
- ByteDance merged a source fix on **July 1, 2026** (PR #1918, commit
  `c2ad42e3`) changing the default bind to `127.0.0.1` — but published
  **no security advisory**, did not bump the version number, and for
  almost six months did not release the fix to npm.
- The GitHub repository was **archived on November 9, 2026** and is
  read-only (verified via the GitHub API, December 31, 2026). The
  project is unmaintained.
- **VulnCheck added CVE-2026-81735 to its Known Exploited
  Vulnerabilities catalog on December 26, 2026**, after detecting
  exploitation attempts on its canary network. It was **not** in CISA's
  KEV catalog as of December 30, 2026.
- On **December 30, 2026**, npm finally received `mcp-http-server`
  **1.2.5** and the `@agent-infra` servers at **1.2.30**, which default
  to localhost. The same week, every affected package was **deprecated**
  on npm with a warning citing this CVE.

## Why a partial fix is not a fix — the gaps this kit covers

The December 30 npm release changes one default. It does **not** close
the issue:

1. **There is still no authentication.** Any build of these servers, at
   any version, will execute commands for anyone who can reach the port
   if it is started with `--host 0.0.0.0` (or any non-loopback bind).
2. **DNS rebinding is unpatched.** A separate flaw
   (**GHSA-h392-jwjc-v348**, rated 9.6 by Pluto Security) lets a
   malicious website reach a loopback-bound server through the victim's
   browser. Independent checks of the 1.2.5 code found **no Host/Origin
   header validation**, so binding to loopback does not stop it. There
   is no fix for this in any version.
3. **The project is archived.** No maintainer remains to ship further
   fixes. Waiting for a patch is not a plan.
4. **Exposure already happened.** Servers ran with the vulnerable
   default for months while exploitation was attempted in the wild.
   Updating a package does not tell you whether someone already used
   yours.

This kit is the ordered response: **stop the exposure, preserve
evidence, hunt for compromise, mitigate (remove, stdio, or lock down),
then verify.**

## Affected packages

| Package | Affected versions | Status |
|---|---|---|
| `mcp-http-server` (npm) | 1.2.0 – 1.2.4 | 1.2.5 (Dec 30, 2026) changes the default bind to localhost only — no authentication added |
| `@agent-infra/mcp-server-commands` | 1.2.0 – 1.2.29 | 1.2.30 (Dec 30, 2026), same caveat |
| `@agent-infra/mcp-server-filesystem` | 1.2.0 – 1.2.29 | 1.2.30 (Dec 30, 2026), same caveat |
| `@agent-infra/mcp-server-browser` | builds resolving `mcp-http-server` 1.2.4 | Deprecated on npm Dec 30, 2026 |
| UI-TARS-desktop source builds | before commit `c2ad42e3` | Repository archived; no further releases |

You are exposed if one of these servers was ever run **in HTTP mode**
(started with `--port`) bound to a non-loopback address — on a developer
machine, a build host, or a shared dev server. The desktop app alone,
without the MCP servers in HTTP mode, is not the affected configuration.

## Contents

- **`REMEDIATION.md`** — the full runbook, in the correct order.
- **`hunt-checklist.md`** — a standalone indicators-of-compromise
  checklist for any host that ran these servers.

## Scope and honesty notes

- This kit is **defensive only**: containment, evidence preservation,
  compromise hunting, mitigation, and verification. It contains no
  exploit material.
- There is no complete vendor fix for this CVE. The only fully safe
  configurations today are **removing the packages** or running them
  over **stdio transport with no listening port**. This kit says so
  plainly rather than dressing up a partial patch.
- Sources: Pluto Security, "TARS Wars" report (December 28, 2026);
  VulnCheck advisory / KEV entry for CVE-2026-81735 (December 26,
  2026); Ostorlab analysis (December 2026); npm registry state checked
  by Phoenix Security, Corgea, and memmo.dev (December 30–31, 2026);
  GitHub repository state verified December 31, 2026.

Built and published by **GhostCorp** (ghostcorpnet.com) as a public
service.
