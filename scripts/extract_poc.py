#!/usr/bin/env python3
"""Extract safe textual evidence from a locally archived PoC snapshot."""
from __future__ import annotations
import json, os, sys, zipfile

TEXT_EXT = {
    ".md", ".markdown", ".txt", ".rst", ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx",
    ".go", ".rb", ".php", ".sh", ".bash", ".ps1", ".bat", ".c", ".h", ".cc", ".cpp",
    ".java", ".kt", ".cs", ".rs", ".sql", ".yml", ".yaml", ".json", ".xml", ".html",
    ".htm", ".toml", ".ini", ".conf", ".env", ".dockerfile", ".lua", ".pl", ".zsh",
    ".http", ".rest", ".terraform", ".tf", ".patch", ".diff", ".log", ".csv",
}
MAX_TOTAL = int(os.environ.get("POC_EXCERPT_CHARS", "26000"))
MAX_FILE = int(os.environ.get("POC_FILE_CHARS", "7500"))
MAX_FILES = int(os.environ.get("POC_FILES", "60"))


def priority(name: str) -> tuple:
    low = name.lower()
    base = low.rsplit("/", 1)[-1]
    if base.startswith("readme"):
        return (0, len(low), low)
    if base in ("dockerfile", "docker-compose.yml", "makefile", "requirements.txt", "package.json", "go.mod"):
        return (1, len(low), low)
    if any(k in low for k in ("exploit", "poc", "pwn", "payload", "scan", "check", "verify", "detect", "cve", "patch", "diff", "fix")):
        return (2, len(low), low)
    if low.endswith((".md", ".txt", ".rst")):
        return (3, len(low), low)
    if low.endswith((".sh", ".py", ".js", ".php", ".go", ".rb", ".ps1", ".java", ".c", ".patch", ".diff")):
        return (4, len(low), low)
    return (5, len(low), low)


def decode(data: bytes) -> str:
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", "replace")


def clip(text: str, limit: int) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + "\n...[truncated]"


def extract(path: str) -> dict:
    out = {"path": path, "kind": "unknown", "files_total": 0, "files": [], "excerpt": "", "truncated": False}
    if not path or not os.path.exists(path):
        return out
    if path.endswith(".md"):
        out["kind"] = "markdown"
        text = decode(open(path, "rb").read())
        out["files_total"] = 1
        out["files"] = [os.path.basename(path)]
        out["excerpt"] = clip(text, MAX_TOTAL)
        out["truncated"] = len(text) > MAX_TOTAL
        return out
    if not path.endswith(".zip"):
        return out
    out["kind"] = "zip"
    try:
        with zipfile.ZipFile(path) as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            out["files_total"] = len(infos)
            names = [i.filename for i in infos]
            out["files"] = names[:120]
            readable = []
            for info in infos:
                name = info.filename
                base = name.rsplit("/", 1)[-1].lower()
                ext = os.path.splitext(base)[1]
                if base == "dockerfile" or base == "makefile":
                    ext = ".md"
                if ext not in TEXT_EXT and not base.startswith("readme"):
                    continue
                if info.file_size > 400_000:
                    continue
                readable.append(info)
            readable.sort(key=lambda i: priority(i.filename))
            chunks = []
            used = 0
            for info in readable[:MAX_FILES]:
                if used >= MAX_TOTAL:
                    out["truncated"] = True
                    break
                try:
                    data = zf.read(info)
                except Exception:
                    continue
                text = clip(decode(data), min(MAX_FILE, MAX_TOTAL - used))
                if not text:
                    continue
                block = f"### FILE: {info.filename}\n{text}\n"
                chunks.append(block)
                used += len(block)
                if used >= MAX_TOTAL:
                    out["truncated"] = True
            out["excerpt"] = "\n".join(chunks)[:MAX_TOTAL]
            if len(readable) > MAX_FILES:
                out["truncated"] = True
    except Exception as exc:
        out["error"] = str(exc)[:200]
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "missing path"}))
        sys.exit(2)
    print(json.dumps(extract(sys.argv[1]), ensure_ascii=False))
