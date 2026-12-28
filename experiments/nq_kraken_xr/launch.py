#!/usr/bin/env python3
"""KRAKEN XR: private loopback launcher and key-free public data bridge."""
import argparse
import errno
import json
import ssl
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
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        scheme = self.server.scheme
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if self.server.public_host:
            allowed.add(f"{self.server.public_host}:{port}")
            if port == 443 and scheme == "https":
                allowed.add(self.server.public_host)
        if host not in allowed or (origin and origin != f"{scheme}://{host}"):
            return self.fail(403, "Unrecognized host or origin")
        static = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
                  "/world.html": ("world.html", "text/html"), "/global.js": ("global.js", "application/javascript"),
                  "/ontology.js": ("ontology.js", "application/javascript"), "/cosmos.js": ("cosmos.js", "application/javascript"),
                  "/training.js": ("training.js", "application/javascript"),
                  "/studio.html": ("studio.html", "text/html"), "/studio.js": ("studio.js", "application/javascript"),
                  "/environment.html": ("environment.html", "text/html"),
                  "/environment.js": ("environment.js", "application/javascript")}
        if self.path in static:
            filename, mime = static[self.path]
            data = (Path(__file__).parent / "dist" / filename).read_bytes()
            if mime == "text/html":
                data = data.replace(b"<head>", b'<head><meta name="xunia-local-bridge" content="1">', 1)
            return self.send_bytes(200, data, mime + "; charset=utf-8")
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


QUEST_URL = "https://xunia-kraken-cosmos-xr.almightysonoxo.chatgpt.site"

def create_server(port=8766, host="127.0.0.1", cert=None, key=None, public_host=None):
    if not (bool(cert) == bool(key)):
        raise ValueError("Both --cert and --key are required for TLS")
    if host != "127.0.0.1" and not (cert and key and public_host):
        raise ValueError("LAN access requires a trusted TLS certificate/key and --public-host")
    if public_host and (not public_host.replace(".", "").replace("-", "").isalnum() or len(public_host)>253):
        raise ValueError("Use a DNS name or IPv4 address for --public-host")
    for candidate in ([0] if port == 0 else range(port,min(port+12,65536))):
        try:
            server=ThreadingHTTPServer((host,candidate),Handler)
        except OSError as e:
            if e.errno == errno.EADDRINUSE:
                continue
            raise
        server.scheme="https" if cert else "http"
        server.public_host=public_host
        try:
            if cert:
                ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                ctx.minimum_version=ssl.TLSVersion.TLSv1_2
                ctx.load_cert_chain(cert,key)
                server.socket=ctx.wrap_socket(server.socket,server_side=True)
            return server
        except Exception:
            server.server_close()
            raise
    raise OSError("All candidate ports occupied; choose --port or --port 0")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8766)
    p.add_argument("--no-browser",action="store_true")
    p.add_argument("--studio",action="store_true",help="Launch the cross-platform Internet Studio")
    p.add_argument("--quest",action="store_true",help="Open privately hosted HTTPS version on this computer and print the Quest URL")
    p.add_argument("--host",default="127.0.0.1")
    p.add_argument("--public-host",help="Explicit DNS name or IPv4 address on an operator-controlled trusted LAN")
    p.add_argument("--cert",help="Existing certificate trusted by the Quest browser")
    p.add_argument("--key",help="Existing TLS private key (never uploaded)")
    args=p.parse_args()
    if args.quest and args.studio:
        p.error("--quest and --studio are separate modes")
    if args.quest:
        print(f"KRAKEN XR // PRIVATE QUEST LAUNCH\n{QUEST_URL}\nOpen this URL inside Meta Quest Browser, sign in if prompted, then Enter immersive VR. No hardware session is started by this command.",flush=True)
        if not args.no_browser:
            webbrowser.open(QUEST_URL)
        return
    if not 0<=args.port<=65535:
        p.error("port must be 0-65535")
    try:
        server=create_server(args.port,args.host,args.cert,args.key,args.public_host)
    except (OSError,ValueError) as e:
        p.error(str(e))
    with server:
        authority=args.public_host or "127.0.0.1"
        address=f"{server.scheme}://{authority}:{server.server_port}/" + ("studio.html" if args.studio else "")
        print(f"KRAKEN XR // GLOBAL OPS\n{address}\nCtrl+C stops this instance.\nQuest: {QUEST_URL} (private HTTPS deployment).",flush=True)
        if not args.no_browser:
            threading.Timer(.3,lambda:webbrowser.open(address)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")

if __name__ == "__main__":
    main()
