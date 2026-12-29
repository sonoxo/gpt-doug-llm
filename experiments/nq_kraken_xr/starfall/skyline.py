"""XUNIA local browser bridge. No directory serving or arbitrary URLs."""
import base64
import io
import json
from park_globe import PORTS
import secrets
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor
from earth_atlas import catalog, aerial, osm

ROOT = "/" + secrets.token_urlsafe(20) + "/"
CITIES = []
lock = threading.Lock()
ready = 0.


def photo(center, zoom, eox):
    try:
        tile, u, v, scale = aerial(center, zoom, eox)
        buf = io.BytesIO()
        tile.save(buf, "PNG")
        return dict(url="data:image/png;base64,"+base64.b64encode(buf.getvalue()).decode(),
                    x=(384-u)*scale,z=(384-v)*scale,size=768*scale)
    except Exception as error:
        print("Image layer unavailable", zoom, error, flush=True)
        return None


def district(index):
    global ready
    center = CITIES[index][1]
    with lock:
        now = time.monotonic()
        if ready > now:
            return dict(error=f"Retry in {int(ready-now)+1}s")
        ready = now+30
    with ThreadPoolExecutor(2) as pool:
        roads = pool.submit(osm,center)
        near = photo(center,16,False)
        eox = near is None
        if eox:
            near = photo(center,13,True)
        far = photo(center,12 if not eox else 10,eox) if near else None
        try:
            paths, blocks = roads.result()
        except Exception as error:
            print("Map unavailable",error,flush=True)
            paths, blocks = [], []
    source = ("EOX 2016" if eox else "USGS") if near else "No imagery"
    print(CITIES[index][0],source,len(paths),"ways",len(blocks),"buildings",flush=True)
    return dict(roads=paths,blocks=blocks,source=source,photos=[p for p in (far,near) if p])


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        url = urlparse(self.path)
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}" or not url.path.startswith(ROOT):
            return self.send_error(404)
        path = url.path[len(ROOT):]
        args = parse_qs(url.query)
        kind = "application/json"
        if path in ("","skyline.js"):
            kind = "application/javascript" if path else "text/html"
            data = Path(__file__).with_name(path or "skyline.html").read_bytes()
        elif path=="favicon.ico":
            return self.send_error(404)
        elif path=="cities":
            q = args.get("q",[""])[0].casefold()[:60]
            data = json.dumps([[i,n] for i,(n,_) in enumerate(CITIES) if n.casefold().startswith(q)][:25]).encode()
        elif path=="map":
            num = args.get("id",[""])[0]
            if not num.isdecimal() or len(num)>7 or int(num)>=len(CITIES):
                return self.send_error(400)
            result = district(int(num))
            data = json.dumps(result,allow_nan=False).encode()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__=="__main__":
    try:
        CITIES = catalog()
    except ImportError:
        CITIES = [(n,(a,b)) for n,a,b in PORTS]
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}{ROOT}"
        print("XUNIA Earth • Open",url,flush=True)
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
