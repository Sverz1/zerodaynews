#!/usr/bin/env python3
"""Compute per-source editorial quality metrics and write a reviewed audit."""
import datetime
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_data():
    raw = open(os.path.join(ROOT, "data.js"), encoding="utf-8").read()
    return json.loads(raw[raw.index("{"):raw.rindex("}") + 1])


def main():
    data = load_data()
    sources_cfg = json.load(open(os.path.join(ROOT, "config", "sources.json"), encoding="utf-8")).get("sources", {})
    items = data.get("items", [])
    stories = data.get("stories", [])
    story_of = {it["id"]: it.get("story") for it in items}
    story_main = {s["main"]: s["id"] for s in stories}
    metrics = defaultdict(lambda: {"items": 0, "kept": 0, "discarded": 0, "breaking": 0, "hot": 0,
                                    "poc": 0, "cve": 0, "score_sum": 0.0, "primary_stories": 0,
                                    "stories": set(), "languages": set(), "kinds": set()})
    for it in items:
        m = metrics[it["source"]]
        m["items"] += 1
        if it.get("scartata"):
            m["discarded"] += 1
        else:
            m["kept"] += 1
        m["breaking"] += int(bool(it.get("breaking")))
        m["hot"] += int(bool(it.get("hot")))
        m["poc"] += int(bool(it.get("poc", {}).get("available")))
        m["cve"] += int(bool(it.get("cve")))
        m["score_sum"] += float((it.get("editorial") or {}).get("score") or 0)
        if it.get("story"):
            m["stories"].add(it["story"])
        if it["id"] in story_main:
            m["primary_stories"] += 1
    report = {}
    for sid, meta in sorted(sources_cfg.items()):
        m = metrics.get(sid, {"items": 0, "kept": 0, "discarded": 0, "breaking": 0, "hot": 0,
                              "poc": 0, "cve": 0, "score_sum": 0.0, "primary_stories": 0,
                              "stories": set(), "languages": set(), "kinds": set()})
        total = m["items"]
        kept = m["kept"]
        avg = round(m["score_sum"] / total, 1) if total else 0.0
        kept_ratio = round(kept / total, 3) if total else 0.0
        if total == 0:
            status = "unused"
        elif kept == 0:
            status = "probation"
        elif meta.get("kind") == "aggregator":
            status = "discovery"
        elif avg < 45 and kept_ratio < 0.35:
            status = "probation"
        elif meta.get("kind") in ("authority", "official_vendor") or avg >= 65:
            status = "core"
        else:
            status = "supplemental"
        report[sid] = {
            "name": meta.get("name", sid), "kind": meta.get("kind"), "role": meta.get("role"),
            "weight": meta.get("weight"), "status": status,
            "items": total, "kept": kept, "discarded": m["discarded"],
            "kept_ratio": kept_ratio, "breaking": m["breaking"], "hot": m["hot"],
            "poc_items": m["poc"], "cve_items": m["cve"],
            "avg_score": avg, "stories": len(m["stories"]), "primary_stories": m["primary_stories"],
            "commercial_interest": bool(meta.get("commercial_interest")),
        }
    payload = {"version": 1, "generatedAt": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"), "sources": report}
    with open(os.path.join(ROOT, "config", "sources_audit.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
    md = ["# 0DayNews · Source audit", "", f"Generated: {payload['generatedAt']}", "",
          "| Source | Kind | Status | Items | Kept | Discarded | Breaking | HOT | PoC | Avg score | Stories |",
          "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for sid, r in sorted(report.items(), key=lambda kv: (-kv[1]["kept"], kv[0])):
        md.append(f"| {r['name']} ({sid}) | {r['kind']} | {r['status']} | {r['items']} | {r['kept']} | {r['discarded']} | {r['breaking']} | {r['hot']} | {r['poc_items']} | {r['avg_score']} | {r['stories']} |")
    os.makedirs(os.path.join(ROOT, "archive"), exist_ok=True)
    open(os.path.join(ROOT, "archive", "source-audit.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(json.dumps({k: sum(1 for r in report.values() if r["status"] == k) for k in sorted({r["status"] for r in report.values()})}, ensure_ascii=False))
    print("Wrote config/sources_audit.json and archive/source-audit.md")


if __name__ == "__main__":
    main()
