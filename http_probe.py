#!/usr/bin/env python3
"""HTTP behavior probe: status, timing, selected headers, body snippet. No redirects followed unless asked."""
import sys, time, urllib.request, urllib.error

def fetch(url, follow=False):
    req = urllib.request.Request(url, headers={"User-Agent": "kingkong-field-report-probe/2.0"})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    t = time.time()
    try:
        with opener.open(req, timeout=30) as r:
            body = r.read(200000)
            return r.status, dict(r.headers), body, round(time.time() - t, 3)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read(200000), round(time.time() - t, 3)
    except Exception as e:
        return -1, {}, f"{type(e).__name__}: {e}".encode(), round(time.time() - t, 3)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

KEEP = ["content-type", "content-length", "cache-control", "x-probe", "location",
        "x-vercel-cache", "x-vercel-id", "server", "strict-transport-security",
        "x-content-type-options", "referrer-policy", "age", "etag"]

if __name__ == "__main__":
    base = sys.argv[1].rstrip("/")
    for path in sys.argv[2:]:
        status, headers, body, dur = fetch(base + path)
        shown = {k: v for k, v in headers.items() if k.lower() in KEEP}
        snippet = body[:180].decode(errors="replace").replace("\n", " ")
        print(f"GET {path} -> {status} in {dur}s bytes={len(body)} headers={shown} body[:180]={snippet!r}")
