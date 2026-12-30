# Snapshot locale PoC · arrowv14342492abdoul-ship-it/syzygy-oracle-hardening

- URL originale: https://github.com/arrowv14342492abdoul-ship-it/syzygy-oracle-hardening
- Preso il: 2026-12-30
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# `@syzygy-pqc/oracle-hardening` v3.0.0

<!-- SYZYGY_W87_BADGES_START -->
[![npm version](https://img.shields.io/npm/v/%40syzygy-pqc%2Foracle-hardening?color=06b6d4&label=npm)](https://www.npmjs.com/package/@syzygy-pqc/oracle-hardening)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-10b981.svg)](./LICENSE)
[![Node.js >=22](https://img.shields.io/badge/node-%3E%3D22-3b82f6.svg)](https://nodejs.org)
[![Commercial Pro & x402](https://img.shields.io/badge/SYZYGY%20Pro%20%26%20x402-syzygy--pqc.eu-8b5cf6.svg)](https://syzygy-pqc.eu/?dealroom=commercial&pkg=oracle-hardening&cliff=cnsa2-cra-nis2-jan1&sku=syz-oracle-pqc-starter-mo)
<!-- SYZYGY_W87_BADGES_END -->

**Zero-Dependency Post-Quantum, Multi-Cloud & AI Oracle Database (`11g`–`26ai`) Security CLI, Live Wire Prober, 5-Tier Privilege Attack-Path Min-Cut Solver, Cross-Topology Parity & Residency Firewall, AWS RDS Custom 2027 Migration Compiler, ZDLRA DORA Clean-Room Prover, SARIF 2.1.0 & CycloneDX 1.6 DB-CBOM Engine.**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](./LICENSE)
[![Node.js >= 18](https://img.shields.io/badge/node-%3E%3D18.0.0-brightgreen.svg)](https://nodejs.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-success.svg)](./package.json)
[![Rules: 179](https://img.shields.io/badge/rules-179-blue.svg)](#17-canonical-cli-subcommands)
[![Topologies: 20](https://img.shields.io/badge/topologies-20-teal.svg)](#7-version-x-20-topology-capability--safety-matrix)
[![SARIF 2.1.0](https://img.shields.io/badge/SARIF-2.1.0-purple.svg)](https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html)
[![CycloneDX 1.6 CBOM](https://img.shields.io/badge/CycloneDX-1.6%20CBOM-orange.svg)](https://cyclonedx.org/capabilities/cbom/)

---

## What's New in v3.0.0

- **7 Versions × 20 Production Topologies (140 `TOPO-GUARD` cells):** Added `globally-distributed-raft`, `true-cache`, `goldengate-xstream`, `exadb-cc-opctl`, `zdlra-cyber-vault`, `cman-dmz-proxy`, `iceberg-vector-lakehouse`, and `oci-basedb-ocvs-ec2` alongside all 12 v2.0 topologies.
- **179 Deterministic Rules across 12 Categories** (`69` v2.0 `ORCL-*` + `110` v3.0 rules: `PQC-HNDL-*`, `WIRE-*`, `EZTLS-*`, `XDB-*`, `WALLET-*`, `TRUST-*`, `CMAN-*`, `PATH-*`, `CBAC-*`, `DEEPSEC-*`, `VEC-*`, `GRAPHRAG-*`, `ICEBERG-*`, `SQLFW-*`, `MLE-*`, `SIDECHAN-*`, `TOPO-*`, `PARITY-*`, `GROVER-*`, `FENCE-*`, `ZDLRA-*`, `RDS27-*`, `CTRL-*`, `BLAST-*`).
- **16 First-Class Tracked Oracle CVEs (Dec 2026 CSPU Ready):** Tracks `CVE-2026-127506` (CVSS **9.9** Oracle Text over Oracle Net), `CVE-2026-127507` (CVSS **9.8** *Oracle24Shell* XDB pre-auth RCE), `CVE-2026-75803` (**9.8** RDBMS OpenSSL), `CVE-2026-101521` (**9.8** APEX), `CVE-2026-127505` (**9.1** ADBS Docker Image), `CVE-2026-91403` (**9.1** eMudhra Intermediate CA), `CVE-2026-114820` (**8.1** eMudhra Root CA), `CVE-2026-114857` (**8.8** ORDS), `CVE-2026-91517` (**8.0** EM GoldenGate Pack), `CVE-2026-101452` / `CVE-2026-101478` (**7.8** AHF/TFA), `CVE-2026-2332` (**7.5** GoldenGate Jetty), plus `CVE-2026-71100`, `CVE-2025-12383`, `CVE-2025-9230`, and `CVE-2012-1675`.
- **14 Global Compliance Frameworks:** Added `CIS-ORACLE-26AI-1.0.0`, `OWASP-LLM09-2026`, `OWASP-AGENTIC-2026`, and `EU-CRA-2027` to the 10 v2.0 frameworks.
- **Triple-Mode Architecture:** Offline Static / Snapshot Auditing + Live Non-Destructive Wire Prober (`probe` — raw RFC 8446 empty-`key_share` ML-KEM HRR, 2-segment MSS blackhole, `ezTLS`, safe `(SESSION=RAW)` XDB & ORDS/APEX/MCP) + Cross-Topology Parity / Sovereign Residency Fencing (`parity`).
- **Enterprise-Safe Defaults & Zero Destructive DDL:** Official Oracle `TLS_KEY_EXCHANGE_GROUPS=(hybrid,ml-kem)` / `(ml-kem)` category tokens, `V$ENCRYPTION_WALLET` gated OFF by default (prevents auto-opening closed external keystores), `CIPHERMODE` gated strictly to `>=23ai`, single-region AWS KMS default (`multi_region = false`), and zero `DROP TABLE` / `TRUNCATE TABLE` / broad `DELETE` statements anywhere.

---

## 17 Canonical CLI Subcommands

Requires **Node.js >= 18** (`"dependencies": {}`, 100% Apache-2.0 free forever).

```bash
# Install globally (or run directly via node)
yarn global add @syzygy-pqc/oracle-hardening@3.0.0

# --- Core Audit, Generation & Reporting (7) ---
syzygy-oracle-hardening audit ./oracle-configs --version 26ai --format sarif --out report.sarif --fail-on critical
syzygy-oracle-hardening pqc-check ./network/admin --version 19c --fail-on high
syzygy-oracle-hardening cbom ./oracle-configs --out oracle-cbom-1.6.json
syzygy-oracle-hardening generate --version 26ai --topology exadb-cc-opctl --pqc-mode hybrid --out ./pack
syzygy-oracle-hardening emergency --version 26ai --topology zdlra-cyber-vault --out ./ir-playbook
syzygy-oracle-hardening collect-sql --version 26ai --topology oci-autonomous --out ./collector_v3.sql
syzygy-oracle-hardening list-rules

# --- v3.0 Pillar Engines (10) ---
syzygy-oracle-hardening probe db.internal:2484 --tls-pqc --mtu --tns --xdb-safe --service FREE
syzygy-oracle-hardening airbag --legacy-version 11g --mode cman --target-host db11g.internal --out ./cman-bridge
syzygy-oracle-hardening trust-scan /u01/app/oracle/product/19c/jdk/jre/lib/security/cacerts
syzygy-oracle-hardening receipt sign ./audit.json --out ./receipt.json --pub-out ./pubkey.json
syzygy-oracle-hardening receipt disclose ./receipt.json --rules XDB-001,TRUST-001 --redact-evidence --out ./proof.json
syzygy-oracle-hardening receipt verify-disclosure ./proof.json --pubkey ./pubkey.json
syzygy-oracle-hardening attack-path ./snapshot.json --max-k 5 --format mermaid --emit-sql ./mincut.sql
syzygy-oracle-hardening ai-shield ./snapshot.json --module all --experimental-policy-sat
syzygy-oracle-hardening parity ./coupled-estate --policy ./sovereignty-policy.json --simulate-n1-failover
syzygy-oracle-hardening migrate-rds-custom ./rds-custom-src.json --target oracle-db-at-aws-exadb --edition ee --vcpus 16 --out ./mig-pack
syzygy-oracle-hardening ransom-audit ./zdlra-snapshot.json --topology zdlra-cyber-vault --dora-proof
syzygy-oracle-hardening simulate ./snapshot.json --apps ./app-repo --emit-canary-waves ./canary-pack
```

Thin compatibility aliases are also supported: `wallet-audit`, `sign-receipt`, `verify-receipt`, `disclose`, `verify-disclosure`, `cbac-audit`, `sqlfw-forge`, `mle-audit`, `policy-sat`, `tde-lineage`, `fence`, and `pqc-interop`.

---

## 7-Version x 20-Topology Capability & Safety Matrix

### Supported Oracle Database Versions (7)

| Version | Minimum Safe Baseline (Dec 2026) | Unified Audit | `DBMS_SQL_FIREWALL` & AI Vector | Native TLS 1.3 PQC (`TLS_KEY_EXCHANGE_GROUPS`) | `CIPHERMODE` Column | TDE SQL Token |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`11g`** | `11.2.0.4` + `LEGACY-AIRBAG` Bridge | No | No | Bridge Required | No | `AES256` |
| **`12c`** | `12.2.0.1` + `LEGACY-AIRBAG` Bridge | Yes | No | Bridge Required | No | `AES256` |
| **`18c`** | `18c` + `LEGACY-AIRBAG` Bridge | Yes | No | Bridge Required | No | `AES256` |
| **`19c`** | **`19.33+Dec2026CSPU`** (MOS `KB942841`) | Yes | No | **`(hybrid,ml-kem)` / `(ml-kem)`** | No | `AES256` |
| **`21c`** | **`21.24+Dec2026CSPU`** + Bridge | Yes | No | Bridge Required | No | `AES256` |
| **`23ai`** | **`23.26.4+Dec2026CSPU`** | Yes | **Yes** | **`(hybrid,ml-kem)` / `(ml-kem)`** | **Yes** | `AES256` (XTS) |
| **`26ai`** | **`23.26.4+Dec2026CSPU`** | Yes | **Yes** | **`(hybrid,ml-kem)` / `(ml-kem)`** | **Yes** | `AES256` (XTS) |

### Supported Production Deployment Topologies (20)

`onprem-linux` · `onprem-windows` · `rac-cluster` · `dataguard-adg` · `exadata-exascale` · `oci-autonomous` · `aws-rds-oracle` · `oracle-db-at-aws` · `oracle-db-at-azure` · `oracle-db-at-gcp` · `kubernetes-oraoperator` (`OraOperator v2.3+`: `SingleInstanceDatabase` v4, `OrdsSrvs`, `PrivateAi` v4) · `hybrid-scif-hsm` *(Air-Gapped Sovereign HSM / FIPS 140-3 Level 4 Enclave)* · `globally-distributed-raft` · `true-cache` · `goldengate-xstream` · `exadb-cc-opctl` · `zdlra-cyber-vault` · `cman-dmz-proxy` · `iceberg-vector-lakehouse` · `oci-basedb-ocvs-ec2`.

---

## Mapped Compliance Frameworks (14)

`CIS-ORACLE-19C-2.0.0` · `CIS-ORACLE-26AI-1.0.0` · `CIS-OCI-3.1.0` · `DISA-STIG-ORACLE` · `NSA-CNSA-2.0` · `EU-DORA` · `EU-NIS2` · `EU-CRA-2027` · `GDPR-ART-32` · `OWASP-LLM09-2026` · `OWASP-AGENTIC-2026` · `PCI-DSS-4.0` · `HIPAA` · `SOX`.

---

## License & Maintainers

Licensed under the **[Apache License, Version 2.0](./LICENSE)** (`€0` Free Forever, zero runtime dependencies, 100% air-gap compatible).

Authored and maintained by **Syzygy Holdings B.V. (Standalone EU Entity)** & **Syzygy Defense, Inc. (Standalone US Entity)**.

<!-- SYZYGY_W87_PLG_START -->
---

## Commercial Pro, Enterprise Fleet & Autonomous `x402` API

This CLI is **€0 Forever (Apache-2.0)** for local and CI/CD verification. Need continuous multi-cluster automation, offline FIPS 204 ML-DSA-87 compliance certificates (`.syzygy-lic.json`), or pay-per-call AI agent verification?

| Tier | Deployment & Capabilities | Pricing | Action |
| :--- | :--- | :--- | :--- |
| **Apache-2.0 Open-Core** | Local CLI, GitHub Actions, SARIF / CycloneDX CBOM | **€0 Forever** | `yarn add @syzygy-pqc/oracle-hardening` |
| **Pro Starter (Self-Serve Card / SEPA)** | 14-day business-email trial or instant `.syzygy-lic.json` ML-DSA-87 license (`--license`) | **From €399/mo** | [Start Pro / 14d Trial](https://syzygy-pqc.eu/?dealroom=commercial&pkg=oracle-hardening&cliff=cnsa2-cra-nis2-jan1&sku=syz-oracle-pqc-starter-mo) |
| **Enterprise Suite (`SYZ-ORACLE-SHIELD Fleet`)** | Multi-cluster SLA, DORA Art. 28 exit escrow, PEPPOL BIS 3.0 PO / SEPA Instant (-1% rebate) | **Fixed-Firm Commercial** | [Commercial Deal-Room](https://syzygy-pqc.eu/?dealroom=commercial&pkg=oracle-hardening&cliff=cnsa2-cra-nis2-jan1&sku=syz-oracle-pqc-starter-mo) |
| **Autonomous `x402` v2 API** | Pay-per-call Base Mainnet EURC/USDC or prepaid credits (`POST /api/x402/invoke/oracle-cbom-audit`) | **Micro-metered** | [`oracle-cbom-audit`](https://syzygy-pqc.eu/api/x402/invoke/oracle-cbom-audit) |

- **Offline License Verification:** Pass `--license ./org.syzygy-lic.json` (or `SYZYGY_LICENSE`) for offline FIPS 204 ML-DSA-87 attestation badges in CI logs.
- **Sovereign Portal & Security Contact:** [https://syzygy-pqc.eu](https://syzygy-pqc.eu/?dealroom=commercial) · `security@syzygy-pqc.eu` · Maintained by **Syzygy Holdings B.V.** (Netherlands · Standalone EU Entity).
<!-- SYZYGY_W87_PLG_END -->
