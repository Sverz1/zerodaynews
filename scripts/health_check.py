#!/usr/bin/env python3
"""Controlli automatici sulla versione pubblicata di 0DayNews.

Verifica freschezza dei dati, integrità dei PoC archiviati e disponibilità
del bucket Worker. Esce con codice 1 se qualcosa richiede un aggiornamento.
"""
from __future__ import annotations
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

SITE_URL = os.environ.get("SITE_URL", "https://sverz1.github.io/zerodaynews/").rstrip("/") + "/"
MAX_AGE_MINUTES = int(os.environ.get("MAX_AGE_MINUTES", "150"))
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"


def get(url, timeout=25, headers=None, limit=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        if limit is None:
            return response.status, response.read()
        return response.status, response.read(limit)


def parse_data(raw):
    text = raw.decode("utf-8", "replace")
    marker = "window.OBS_DATA = "
    if marker not in text:
        raise ValueError("window.OBS_DATA assente")
    payload = text.split(marker, 1)[1].rstrip().rstrip(";")
    return json.loads(payload)


def main():
    errors = []
    warnings = []
    stamp = int(time.time())
    try:
        status, index = get(f"{SITE_URL}?health={stamp}")
        if status != 200 or (b"0dayNews" not in index and b"0DayNews" not in index):
            errors.append(f"homepage non valida (HTTP {status})")
    except Exception as exc:
        errors.append(f"homepage non raggiungibile: {str(exc)[:160]}")

    data = None
    try:
        status, raw = get(f"{SITE_URL}data.js?health={stamp}")
        if status != 200:
            raise ValueError(f"HTTP {status}")
        data = parse_data(raw)
    except Exception as exc:
        errors.append(f"data.js non valido: {str(exc)[:160]}")

    if data:
        items = data.get("items") or []
        pocs = [p for item in items for p in (item.get("pocs") or [])]
        generated = data.get("generatedAt") or ""
        try:
            dt = datetime.datetime.fromisoformat(generated.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            age_min = (datetime.datetime.now(datetime.timezone.utc) - dt).total_seconds() / 60
            if age_min > MAX_AGE_MINUTES:
                errors.append(f"snapshot vecchio: {int(age_min)} min (limite {MAX_AGE_MINUTES})")
            elif age_min < -15:
                errors.append(f"generatedAt nel futuro: {generated}")
        except Exception:
            errors.append(f"generatedAt non valido: {generated!r}")
        if not items:
            errors.append("nessuna notizia nel dataset")
        if pocs:
            missing_local = sum(1 for p in pocs if not p.get("local"))
            missing_archive = sum(1 for p in pocs if not p.get("archive_url"))
            missing_origin = sum(1 for p in pocs if not p.get("origin"))
            if missing_local:
                errors.append(f"{missing_local} righe PoC senza copia locale")
            if missing_archive:
                errors.append(f"{missing_archive} righe PoC senza link bucket")
            if missing_origin:
                warnings.append(f"{missing_origin} righe PoC senza etichetta fonte")
            samples = []
            seen = set()
            for p in pocs:
                url = p.get("archive_url") or ""
                if url and ".workers.dev/p/" in url and url not in seen:
                    seen.add(url)
                    samples.append(url)
                if len(samples) >= 2:
                    break
            for url in samples:
                try:
                    status, body = get(url, timeout=20, limit=16)
                    if status != 200 or not body:
                        errors.append(f"bucket Worker non valido ({status}) per {url[:90]}")
                except urllib.error.HTTPError as exc:
                    if exc.code != 429:
                        errors.append(f"bucket Worker HTTP {exc.code} per {url[:90]}")
                    else:
                        warnings.append("bucket Worker rate-limited (429) durante il controllo")
                except Exception as exc:
                    errors.append(f"bucket Worker non raggiungibile: {str(exc)[:120]}")
        summary = {
            "generatedAt": data.get("generatedAt"),
            "items": len(items),
            "pocRows": len(pocs),
            "uniquePocs": len({p.get("url") for p in pocs if p.get("url")}),
        }
        print("live:", json.dumps(summary, ensure_ascii=False))

    for warning in warnings:
        print("warning:", warning)
    if errors:
        for error in errors:
            print("error:", error, file=sys.stderr)
        return 1
    print("healthy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
