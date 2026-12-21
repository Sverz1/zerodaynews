# Snapshot locale PoC · yakeworld/php2shell

- URL originale: https://github.com/yakeworld/php2shell
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# php2shell — CVE-2026-109619 HTTP-Only Self-Calibration Toolkit

Supplementary artifacts for: *"Clinical Threat Model Calibration for PHP2Shell in Medical Devices"*

## Tools

| File | Description |
|------|-------------|
| `php2shell_auto.py` | 5-phase automated exploit pipeline (Discover → Calibrate → Arm → Consume → Verify) |
| `php2shell_leakfix.py` | Core library: HTTP leak, geometry calibration, forge payload builder |
| `discovery_pipeline.py` | GitHub/Shodan target discovery (48 ranked candidates) |
| `detection_test.py` | Detection rules validator (4/5 remote coverage) |

## Profiles

Binary-specific geometry profiles for leak calibration:
- `profiles/8.4.26-fpm.json` — PHP 8.4.26 single-pool (d_off=0x6d000, k=0x2fe8)
- `profiles/8.0.30-fpm.json` — PHP 8.0.30 (per-binary calibration required)
- `profiles/8.1.31-fpm.json` — PHP 8.1.31

## Usage

```bash
# Full auto pipeline
python3 php2shell_auto.py --url http://target/ --version 8.4.26 --cmd "id"

# Brute-force d_off (unknown geometry)
python3 php2shell_auto.py --url http://target/ --version 8.4.26 --cmd "id" --brute-doff

# Discovery
python3 discovery_pipeline.py --github --output results.json

# Detection validation
python3 detection_test.py --url http://target/ --mode all
```

## Requirements

- Python 3.8+ (stdlib only, no pip dependencies)
- Target: PHP-FPM with `session.upload_progress.enabled = On`
- Authorized testing only

## Ethics

All tools provided for **defensive research and authorized penetration testing**. 
No blind scanning. No exploitation of unowned targets. 
See `CLINICAL_THREAT_MODEL.md` for medical device risk-weighted prioritization framework.

## License

MIT (tools), CC-BY-4.0 (documentation)

## Citation

```bibtex
@misc{yang2026php2shell,
  author = {Yang, Xiaokai},
  title = {php2shell: HTTP-Only Self-Calibration for PHP-FPM Stale-State RCE},
  year = {2026},
  publisher = {GitHub},
  url = {https://github.com/yakeworld/php2shell}
}
```

## Evidence

Selected evidence files (S1–S9) are in [`evidence/`](evidence/README.md):
early-RINIT discriminating experiment, spray-alignment negative results, PHAR negative result,
EOL rfc1867 analysis, CVE-2026-115560 analysis, manifests, and proof records.
The complete SHA-256-verified archive (127+ files) is available from the author on request.
