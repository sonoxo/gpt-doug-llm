#!/usr/bin/env python3
"""Local, key-free read-only API bridge for XUNIA COSMOS."""
import argparse
import json
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

QUERY = ("select top 30 pl_name,hostname,disc_year,discoverymethod,sy_dist,"
         "pl_rade from pscomppars order by disc_year desc,pl_name asc")
ENDPOINTS = {
    "iss": ("https://api.wheretheiss.at/v1/satellites/25544", 30),
    "kp": ("https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json", 60),
    "events": ("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=12", 120),
    "exo": ("https://exoplanetarchive.ipac.caltech.edu/TAP/sync?" +
            urllib.parse.urlencode({"query": QUERY, "format": "json"}), 300),
}
MAX = 3 * 1024 * 1024
CACHE = {}
LOCK = threading.Lock()


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if new.scheme != "https" or new.netloc != old.netloc:
            raise ValueError("Unexpected upstream redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def resolve(path):
    parts = urllib.parse.urlsplit(path)
    q = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
    key = parts.path.removeprefix("/api/")
    if parts.path == "/api/weather" and set(q) == {"area"} and len(q["area"]) == 1 and q["area"][0] in {"VA", "CA", "TX", "FL", "WA", "CO"}:
        return ("https://api.weather.gov/alerts/active?" + urllib.parse.urlencode({"area": q["area"][0]}), 60)
    if parts.path == "/api/media" and set(q) == {"q"} and len(q["q"]) == 1:
        term = q["q"][0].strip()
        if 0 < len(term) <= 100:
            return ("https://images-api.nasa.gov/search?" +
                    urllib.parse.urlencode({"q": term, "media_type": "image",
                                             "page": 1, "page_size": 8}), 60)
    if parts.path.startswith("/api/") and key in ENDPOINTS and not parts.query:
        return ENDPOINTS[key]
    raise ValueError("Unknown API route or invalid query")


def fetch(url, ttl):
    with LOCK:
        hit = CACHE.get(url)
        if hit and time.monotonic() - hit[0] < ttl:
            return hit[1]
    req = urllib.request.Request(url, headers={"User-Agent": "XUNIA-IX-USA/1.0 (https://github.com/sonoxo/gpt-doug-llm)",
                                              "Accept": "application/geo+json" if url.startswith("https://api.weather.gov/") else "application/json"})
    with urllib.request.build_opener(SafeRedirect()).open(req, timeout=10) as resp:
        data = resp.read(MAX + 1)
        if len(data) > MAX:
            raise ValueError("Upstream response exceeded limit")
    json.loads(data)
    with LOCK:
        if len(CACHE) >= 64:
            CACHE.pop(next(iter(CACHE)))
        CACHE[url] = (time.monotonic(), data)
    return data


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def fail(self, status, msg):
        self.send_bytes(status, json.dumps({"error": msg}).encode(), "application/json")

    def do_GET(self):
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        if host not in allowed or (origin and origin != f"http://{host}"):
            return self.fail(403, "Local access only")
        static = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
                  "/global.html": ("global.html", "text/html"), "/global.js": ("global.js", "application/javascript"),
                  "/ontology.js": ("ontology.js", "application/javascript")}
        if self.path in static:
            filename, mime = static[self.path]
            return self.send_bytes(200, (Path(__file__).parent / filename).read_bytes(),
                                   mime + "; charset=utf-8")
        try:
            url, ttl = resolve(self.path)
        except ValueError as e:
            return self.fail(404, str(e))
        try:
            data = fetch(url, ttl)
        except Exception as e:
            print(f"Feed unavailable: {type(e).__name__}: {e}", flush=True)
            return self.fail(502, "Public upstream unavailable")
        self.send_bytes(200, data, "application/json")

    def log_message(self, fmt, *args):
        print(fmt % args, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8766)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(f"XUNIA COSMOS LIVE: {address}\nCtrl+C stops the local bridge.", flush=True)
        if not args.no_browser:
            threading.Timer(0.3, lambda: webbrowser.open(address)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
