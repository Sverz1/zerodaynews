#!/usr/bin/env python3
"""Evaluate cached editorial classifications against the manual gold set."""
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_data():
    raw = open(os.path.join(ROOT, "data.js"), encoding="utf-8").read()
    return json.loads(raw[raw.index("{"):raw.rindex("}") + 1])


def macro_f1(pairs):
    labels = sorted(set(y for _, y in pairs) | set(p for p, _ in pairs))
    scores = {}
    for label in labels:
        tp = sum(1 for p, y in pairs if p == label and y == label)
        fp = sum(1 for p, y in pairs if p == label and y != label)
        fn = sum(1 for p, y in pairs if p != label and y == label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        scores[label] = round(f1, 3)
    return round(sum(scores.values()) / len(scores), 3) if scores else 0.0, scores


def main():
    data = load_data()
    gold = json.load(open(os.path.join(ROOT, "editorial", "gold.json"), encoding="utf-8"))["items"]
    by_id = {it["id"]: it for it in data["items"]}
    use_pairs = []
    low_pairs = []
    missing = []
    rows = []
    for entry in gold:
        item = by_id.get(entry["id"])
        if not item or not item.get("editorial"):
            missing.append(entry["id"])
            continue
        ed = item["editorial"]
        pred_use = ed.get("use", "context")
        pred_low = bool(ed.get("low_signal"))
        use_pairs.append((pred_use, entry["use"]))
        low_pairs.append((pred_low, bool(entry["low_signal"])))
        rows.append((entry["id"], entry["use"], pred_use, entry["low_signal"], pred_low, item["title"]))
    use_acc = sum(1 for p, y in use_pairs if p == y) / len(use_pairs) if use_pairs else 0
    low_acc = sum(1 for p, y in low_pairs if p == y) / len(low_pairs) if low_pairs else 0
    use_f1, per_use = macro_f1(use_pairs)
    report = {
        "gold_items": len(gold),
        "evaluated": len(use_pairs),
        "missing": missing,
        "use_accuracy": round(use_acc, 4),
        "use_macro_f1": use_f1,
        "per_use_f1": per_use,
        "low_signal_accuracy": round(low_acc, 4),
        "confusion": {f"{y}->{p}": n for (p, y), n in Counter(use_pairs).items()},
    }
    out_json = os.path.join(ROOT, "editorial", "evaluation.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    md = ["# 0DayNews · Editorial classifier evaluation", "",
          f"- Gold items: {len(gold)}",
          f"- Evaluated: {len(use_pairs)}",
          f"- Use accuracy: {use_acc:.1%}",
          f"- Use macro-F1: {use_f1:.3f}",
          f"- Low-signal accuracy: {low_acc:.1%}",
          f"- Per-use F1: {json.dumps(per_use, ensure_ascii=False)}", "",
          "| ID | Expected | Predicted | Low expected | Low predicted | Title |",
          "| --- | --- | --- | --- | --- | --- |"]
    for row in rows:
        md.append("| " + " | ".join(str(x) for x in row) + " |")
    os.makedirs(os.path.join(ROOT, "archive"), exist_ok=True)
    open(os.path.join(ROOT, "archive", "editorial-eval.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
