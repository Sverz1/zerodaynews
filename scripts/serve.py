#!/usr/bin/env python3
"""Server statico minimo per 0DayNews, con proxy AI locale opzionale.

Uso:
    python3 scripts/serve.py [porta] [host]
    PORT=8080 python3 scripts/serve.py

Il proxy /api/prompt usa la chiave OpenRouter del server (OPENROUTER_API_KEY,
~/.strix/keys/openrouter o ~/.pi/agent/auth.json) solo per richieste loopback.
Su GitHub Pages il browser usa invece la chiave configurata in Impostazioni.
"""
import json
import os
import sys
import http.server
import functools
import socketserver
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_BODY = 96 * 1024
MAX_MESSAGES = 6
MAX_CONTENT = 40000
MAX_TOTAL = 80000


def openrouter_key():
    for name in ("OPENROUTER_API_KEY", "OPENROUTER_KEY", "LLM_API_KEY"):
        value = os.environ.get(name, "").strip()
        if value:
            return value
    for path in (Path.home() / ".strix/keys/openrouter",):
        try:
            value = path.read_text(encoding="utf-8").strip()
            if value:
                return value
        except OSError:
            pass
    auth = Path.home() / ".pi/agent/auth.json"
    try:
        data = json.loads(auth.read_text(encoding="utf-8"))
        value = (data.get("openrouter") or {}).get("key", "")
        if isinstance(value, str) and value.strip():
            return value.strip()
    except (OSError, ValueError, AttributeError):
        pass
    return ""


def default_model():
    return (os.environ.get("OPENROUTER_MODEL") or os.environ.get("PI_MODEL") or "openrouter/auto").strip()


def is_loopback(value):
    host = (value or "").strip().lower()
    if host.startswith("["):
        host = host[1:].split("]", 1)[0]
    elif host.count(":") == 1:
        host = host.split(":", 1)[0]
    return host in {"localhost", "127.0.0.1", "::1"}


def validate_payload(data):
    if not isinstance(data, dict):
        raise ValueError("JSON object required")
    messages = data.get("messages")
    if not isinstance(messages, list) or not messages or len(messages) > MAX_MESSAGES:
        raise ValueError("messages must contain 1-%d entries" % MAX_MESSAGES)
    cleaned, total = [], 0
    for message in messages:
        if not isinstance(message, dict) or message.get("role") not in {"system", "user", "assistant"}:
            raise ValueError("invalid message role")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip() or len(content) > MAX_CONTENT:
            raise ValueError("invalid message content")
        total += len(content)
        if total > MAX_TOTAL:
            raise ValueError("messages too large")
        cleaned.append({"role": message["role"], "content": content})
    model = data.get("model", "")
    if model is not None and not isinstance(model, str):
        raise ValueError("invalid model")
    model = (model or "").strip()
    if len(model) > 120 or any(c.isspace() for c in model):
        raise ValueError("invalid model name")
    try:
        max_tokens = int(data.get("max_tokens", 4000))
    except (TypeError, ValueError):
        raise ValueError("invalid max_tokens")
    max_tokens = max(64, min(4000, max_tokens))
    try:
        temperature = float(data.get("temperature", 0.2))
    except (TypeError, ValueError):
        raise ValueError("invalid temperature")
    temperature = max(0.0, min(1.0, temperature))
    return cleaned, model or default_model(), max_tokens, temperature


def call_openrouter(messages, model, max_tokens, temperature):
    key = openrouter_key()
    if not key:
        raise RuntimeError("Chiave OpenRouter non configurata sul server")
    body = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }).encode("utf-8")
    request = urllib.request.Request(
        OPENROUTER_URL,
        data=body,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "HTTP-Referer": "https://sverz1.github.io/zerodaynews/",
            "X-Title": "0DayNews prompt generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = ""
        try:
            parsed = json.loads(error.read().decode("utf-8"))
            detail = (parsed.get("error") or {}).get("message", "")
        except Exception:
            pass
        raise RuntimeError(f"OpenRouter HTTP {error.code}: {detail[:300]}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"OpenRouter non raggiungibile: {error.reason}") from error
    choices = payload.get("choices") or []
    if not choices:
        raise RuntimeError("Risposta OpenRouter vuota")
    content = ((choices[0].get("message") or {}).get("content") or "").strip()
    if not content:
        raise RuntimeError("OpenRouter non ha restituito testo")
    return {"prompt": content, "model": payload.get("model") or model, "usage": payload.get("usage") or {}}


class Handler(http.server.SimpleHTTPRequestHandler):
    server_version = "0DayNewsLocal/1.0"

    def _json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _local_request(self):
        if not is_loopback(self.client_address[0]):
            return False
        host = (self.headers.get("Host") or "").strip()
        if host and not is_loopback(host):
            return False
        origin = (self.headers.get("Origin") or "").strip()
        if origin:
            try:
                parsed = urllib.parse.urlsplit(origin)
                if parsed.scheme != "http" or not is_loopback(parsed.hostname or ""):
                    return False
            except Exception:
                return False
        return True

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/api/ai-status":
            if not self._local_request():
                return self._json(403, {"ok": False, "error": "loopback only"})
            return self._json(200, {
                "ok": True,
                "proxy": True,
                "configured": bool(openrouter_key()),
                "model": default_model(),
            })
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/api/prompt":
            return self._json(404, {"ok": False, "error": "not found"})
        if not self._local_request():
            return self._json(403, {"ok": False, "error": "Il proxy AI locale accetta solo richieste loopback"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            return self._json(413, {"ok": False, "error": "Payload troppo grande o vuoto"})
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            messages, model, max_tokens, temperature = validate_payload(data)
        except (ValueError, UnicodeDecodeError) as error:
            return self._json(400, {"ok": False, "error": str(error)})
        try:
            result = call_openrouter(messages, model, max_tokens, temperature)
        except Exception as error:
            self.log_error("AI proxy error: %s", error)
            return self._json(502, {"ok": False, "error": str(error)})
        return self._json(200, {"ok": True, **result})

    def log_message(self, fmt, *args):
        if self.path.startswith("/api/"):
            return
        super().log_message(fmt, *args)


def main():
    port = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", "4173"))
    host = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("HOST", "0.0.0.0")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    handler = functools.partial(Handler, directory=root)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer((host, port), handler) as httpd:
        print(f"0DayNews in ascolto su http://localhost:{port}/ (root: {root})")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nChiuso.")


if __name__ == "__main__":
    main()
