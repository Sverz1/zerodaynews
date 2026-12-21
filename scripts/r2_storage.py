#!/usr/bin/env python3
"""Minimal Cloudflare R2 S3 client using only the Python standard library."""
from __future__ import annotations

import datetime
import hashlib
import hmac
import os
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.expanduser("~/.obs-r2.env")


def load_config():
    keys = ("R2_ACCOUNT_ID", "R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
    values = {k: os.environ.get(k, "").strip() for k in keys}
    values["R2_PUBLIC_BASE_URL"] = os.environ.get("R2_PUBLIC_BASE_URL", "").strip().rstrip("/")
    values["R2_ENDPOINT"] = os.environ.get("R2_ENDPOINT", "").strip().rstrip("/")
    if not all(values.get(k) for k in keys) and os.path.exists(ENV_FILE):
        try:
            for line in open(ENV_FILE, encoding="utf-8"):
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                if key in values and not values.get(key):
                    values[key] = value.strip()
        except OSError:
            pass
    account = values.get("R2_ACCOUNT_ID", "")
    if not values.get("R2_ENDPOINT") and account:
        values["R2_ENDPOINT"] = f"https://{account}.r2.cloudflarestorage.com"
    values["configured"] = all(values.get(k) for k in keys) and bool(values.get("R2_ENDPOINT"))
    return values


def _hmac(key, msg):
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _signing_key(secret, date_stamp, region, service):
    k_date = _hmac(("AWS4" + secret).encode("utf-8"), date_stamp)
    k_region = _hmac(k_date, region)
    k_service = _hmac(k_region, service)
    return _hmac(k_service, "aws4_request")


class R2Client:
    def __init__(self, config=None):
        self.config = config or load_config()
        self.account = self.config.get("R2_ACCOUNT_ID", "")
        self.bucket = self.config.get("R2_BUCKET", "")
        self.access = self.config.get("R2_ACCESS_KEY_ID", "")
        self.secret = self.config.get("R2_SECRET_ACCESS_KEY", "")
        self.endpoint = self.config.get("R2_ENDPOINT", "").rstrip("/")
        self.public_base = self.config.get("R2_PUBLIC_BASE_URL", "").rstrip("/")

    @property
    def configured(self):
        return bool(self.config.get("configured") and self.bucket and self.access and self.secret and self.endpoint)

    def public_url(self, key):
        if not self.public_base:
            return ""
        return self.public_base + "/" + urllib.parse.quote(key.lstrip("/"), safe="/._~-")

    def _request(self, method, key="", query=None, data=None, headers=None, timeout=30):
        if not self.configured:
            raise RuntimeError("R2 not configured")
        query = query or {}
        parsed = urllib.parse.urlsplit(self.endpoint)
        host = parsed.netloc
        canonical_uri = "/" + self.bucket + ("/" + key.lstrip("/") if key else "")
        canonical_uri_encoded = urllib.parse.quote(canonical_uri, safe="/~._-")
        canonical_query = "&".join(
            urllib.parse.quote(str(k), safe="~._-") + "=" + urllib.parse.quote(str(v), safe="~._-")
            for k, v in sorted(query.items())
        )
        now = datetime.datetime.now(datetime.timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        payload_hash = hashlib.sha256(data if data is not None else b"").hexdigest()
        send_headers = {k.lower(): str(v) for k, v in (headers or {}).items()}
        send_headers["host"] = host
        send_headers["x-amz-content-sha256"] = payload_hash
        send_headers["x-amz-date"] = amz_date
        signed_headers = ";".join(sorted(send_headers))
        canonical_headers = "".join(f"{k}:{send_headers[k].strip()}\n" for k in sorted(send_headers))
        canonical_request = "\n".join([
            method, canonical_uri_encoded, canonical_query, canonical_headers, signed_headers, payload_hash,
        ])
        scope = f"{date_stamp}/auto/s3/aws4_request"
        string_to_sign = "\n".join([
            "AWS4-HMAC-SHA256", amz_date, scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ])
        signature = hmac.new(_signing_key(self.secret, date_stamp, "auto", "s3"),
                             string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        auth = (f"AWS4-HMAC-SHA256 Credential={self.access}/{scope}, "
                f"SignedHeaders={signed_headers}, Signature={signature}")
        url = f"{self.endpoint}{canonical_uri_encoded}"
        if canonical_query:
            url += "?" + canonical_query
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": auth,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
            **{k: v for k, v in send_headers.items() if k not in ("host", "x-amz-content-sha256", "x-amz-date")},
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as exc:
            body = exc.read()
            return exc.code, body, dict(exc.headers or {})

    def head(self, key):
        status, _, _ = self._request("HEAD", key)
        return status == 200

    def put_file(self, key, path, content_type="application/octet-stream", disposition=True):
        with open(path, "rb") as f:
            data = f.read()
        filename = os.path.basename(key)
        headers = {"content-type": content_type}
        if disposition:
            headers["content-disposition"] = f'attachment; filename="{filename}"'
        status, body, _ = self._request("PUT", key, data=data, headers=headers, timeout=60)
        if status not in (200, 201):
            raise RuntimeError(f"R2 PUT {key} failed: HTTP {status} {body[:160]!r}")
        return hashlib.sha256(data).hexdigest()

    def get_object(self, key):
        status, body, headers = self._request("GET", key)
        if status != 200:
            raise RuntimeError(f"R2 GET {key} failed: HTTP {status}")
        return body, headers

    def delete_object(self, key):
        status, body, _ = self._request("DELETE", key)
        if status not in (200, 204, 404):
            raise RuntimeError(f"R2 DELETE {key} failed: HTTP {status} {body[:160]!r}")
        return status in (200, 204)

    def list_objects(self, prefix=""):
        token = None
        keys = []
        while True:
            query = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
            if token:
                query["continuation-token"] = token
            status, body, _ = self._request("GET", "", query=query)
            if status != 200:
                raise RuntimeError(f"R2 list failed: HTTP {status}")
            import xml.etree.ElementTree as ET
            root = ET.fromstring(body)
            ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
            for el in root.findall(".//s3:Contents/s3:Key", ns):
                if el.text:
                    keys.append(el.text)
            truncated = (root.findtext("s3:IsTruncated", default="false", namespaces=ns) or "").lower() == "true"
            token = root.findtext("s3:NextContinuationToken", default=None, namespaces=ns)
            if not truncated or not token:
                break
        return keys


if __name__ == "__main__":
    import sys
    cfg = load_config()
    if not cfg.get("configured"):
        print("R2 not configured")
        sys.exit(1)
    client = R2Client(cfg)
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        keys = client.list_objects("archive/pocs/")
        print(f"R2 OK bucket={client.bucket} public={client.public_base} objects={len(keys)}")
