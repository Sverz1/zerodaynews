"""Publication check for the single oss-sec story reviewed by the editors."""
import datetime as dt
import http.client
import json
import urllib.request

RECORD = "CVE-2026-151779"
REGISTRY = "https://cveawg.mitre.org/api/cve-id/" + RECORD
CATALOG = "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=" + RECORD


def _read(url):
    request = urllib.request.Request(url, headers={"Accept": "application/json",
                                                    "Cache-Control": "no-cache"})
    with urllib.request.urlopen(request, timeout=7) as res:
        if res.status != 200 or res.url != url or res.headers.get_content_type() != "application/json":
            raise ValueError("Unexpected catalog response")
        return json.load(res)


def _listed(result):
    # Accept only an explicit zero or an exact single-record match.
    if not isinstance(result, dict):
        return None
    count, entries = result.get("totalResults"), result.get("vulnerabilities")
    if (result.get("format") != "NVD_CVE" or result.get("version") != "2.0" or
            result.get("startIndex") != 0 or type(count) is not int or
            not isinstance(entries, list) or len(entries) != count):
        return None
    if count == 0:
        return False
    if count == 1 and isinstance(entries[0], dict):
        entry = entries[0].get("cve")
        if isinstance(entry, dict) and entry.get("id") == RECORD:
            return True
    return None


def refresh_status(data, previous, read=_read):
    """Keep only presence and date. Missing scores never imply catalog absence."""
    row = data.get("cves", {}).get(RECORD)
    if not isinstance(row, dict):
        return
    last = previous.get("cves", {}).get(RECORD, {}).get("listing")
    if isinstance(last, dict) and type(last.get("nvd")) is bool and last.get("published") is True and last.get("checkedAt"):
        row["listing"] = last
        if last["nvd"]:
            return  # The pending listing has been resolved.
    try:
        meta = read(REGISTRY)
        if not isinstance(meta, dict) or meta.get("cve_id") != RECORD or meta.get("state") != "PUBLISHED":
            return
        listed = _listed(read(CATALOG))
    except (OSError, ValueError, http.client.HTTPException):
        return
    if listed is not None:
        checked = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        row["listing"] = {"published": True, "nvd": listed, "checkedAt": checked}

