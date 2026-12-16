#!/usr/bin/env python3
"""XUNIA COSMOS: local-only public science feeds, NQ features, bounded RSI."""
import argparse
import datetime as dt
import hashlib
import json
import math
import random
import threading
import time
import urllib.request
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UTC = dt.timezone.utc
SOURCES = {
    "nasa": ("NASA EONET", "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit=100", 300),
    "jpl": ("JPL CNEOS", "https://ssd-api.jpl.nasa.gov/cad.api?date-min=now&date-max=%2B7&dist-max=0.05&limit=100", 3600),
    "catalog": ("NASA Exoplanet Archive", "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?" + urllib.parse.urlencode({"query": "select top 180 pl_name,hostname,ra,dec,sy_dist,disc_year from pscomppars where sy_dist is not null and ra is not null and dec is not null order by sy_dist", "format": "json"}), 86400),
    "osiris_space": ("OSIRIS / space weather", "https://osirisai.live/api/space-weather", 300),
    "osiris_earth": ("OSIRIS / earthquakes", "https://osirisai.live/api/earthquakes", 300),
}
def now():
    return dt.datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")

def num(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (ValueError, TypeError, OverflowError):
        return None

def label(v, limit=180):
    return str(v if v is not None else "")[:limit]

def items(data, *keys):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in keys:
            if isinstance(data.get(key), list):
                return data[key]
        for key in ("data", "result", "response"):
            if isinstance(data.get(key), dict):
                found = items(data[key], *keys)
                if found:
                    return found
    return []

def record(source, kind, ident, name, observed=None, **kwargs):
    result = dict(id=source+":"+label(ident), source=source, kind=kind,
                  name=label(name), observed=label(observed) or None)
    result.update(kwargs)
    return result

def coords(lon, lat):
    lon, lat = num(lon), num(lat)
    return dict(lon=lon, lat=lat) if lon is not None and lat is not None and -180 <= lon <= 180 and -90 <= lat <= 90 else {}

def normalize(source, data):
    out = []
    if source == "nasa":
        if not isinstance(data, dict) or not isinstance(data.get("events"), list):
            raise ValueError("unexpected EONET schema")
        for e in data["events"][:100]:
            if not isinstance(e, dict) or not e.get("id"):
                continue
            geo = [g for g in e.get("geometry", []) if isinstance(g, dict) and g.get("type") == "Point" and isinstance(g.get("coordinates"), list) and len(g["coordinates"]) >= 2]
            g = max(geo, key=lambda g: str(g.get("date", "")), default={})
            cat = [label(c.get("title")) for c in e.get("categories", []) if isinstance(c, dict)]
            ll = coords(*g.get("coordinates", [None, None])[:2])
            out.append(record(source, "earth event", e["id"], e.get("title", e["id"]), g.get("date"),
                              category=", ".join(cat), **ll))
    elif source == "jpl":
        if not isinstance(data, dict) or ("data" not in data and str(data.get("count")) != "0"):
            raise ValueError("unexpected CNEOS schema")
        for row in data.get("data") or []:
            d = dict(zip(data.get("fields", []), row))
            if not d.get("des"):
                continue
            out.append(record(source, "close approach forecast", str(d["des"])+":"+str(d.get("jd")), d["des"],
                              d.get("cd"), distance_au=num(d.get("dist")), velocity_kms=num(d.get("v_rel")), time_basis="predicted closest approach"))
    elif source == "catalog":
        if not isinstance(data, list):
            raise ValueError("unexpected TAP schema")
        for d in data[:180]:
            if not isinstance(d, dict) or not d.get("pl_name"):
                continue
            out.append(record(source, "exoplanet catalog", d["pl_name"], d["pl_name"],
                              host=label(d.get("hostname")), ra=num(d.get("ra")), dec=num(d.get("dec")),
                              distance_pc=num(d.get("sy_dist")), discovery_year=num(d.get("disc_year"))))
    elif source == "osiris_earth":
        rows = items(data, "features", "earthquakes", "quakes", "events", "data", "results")
        for d in rows[:100]:
            if not isinstance(d, dict):
                continue
            p = d.get("properties") if isinstance(d.get("properties"), dict) else d
            geo = d.get("geometry") if isinstance(d.get("geometry"), dict) else {}
            c = geo.get("coordinates")
            ll = coords(*c[:2]) if isinstance(c, list) and len(c) >= 2 and geo.get("type") == "Point" else coords(p.get("longitude", p.get("lon", p.get("lng"))), p.get("latitude", p.get("lat")))
            observed = p.get("time", p.get("timestamp", p.get("date")))
            if isinstance(observed, (int, float)):
                try:
                    observed = dt.datetime.fromtimestamp(observed/1000 if observed > 10000000000 else observed, UTC).isoformat()
                except (OverflowError, ValueError, OSError):
                    observed = None
            ident = d.get("id") or p.get("id") or hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:20]
            out.append(record(source, "earthquake", ident, p.get("title", p.get("place", "Earthquake")), observed,
                              magnitude=num(p.get("mag", p.get("magnitude"))), **ll))
        if not rows and not (isinstance(data, list) or isinstance(data, dict) and any(isinstance(data.get(k), list) for k in ("features","earthquakes","quakes","events","data","results"))):
            raise ValueError("unrecognized earthquake schema")
    elif source == "osiris_space":
        # Preserve provider field names and time; no guessed units or synthetic measurements.
        if not isinstance(data, (dict, list)):
            raise ValueError("unexpected space weather schema")
        ignored = {"status", "success", "error", "message", "source", "id", "count", "timestamp", "time", "date", "updated", "updatedAt", "fetchedAt", "ttl"}
        def walk(obj, path="", depth=0, observed=None):
            if len(out) >= 60 or depth > 4:
                return
            if isinstance(obj, dict):
                observed = obj.get("timestamp", obj.get("time", obj.get("date", observed)))
                for k, v in obj.items():
                    if k in ignored:
                        continue
                    key = path+"."+str(k) if path else str(k)
                    if isinstance(v, (dict, list)):
                        walk(v, key, depth+1, observed)
                    elif isinstance(v, (int, float)) and not isinstance(v, bool) and num(v) is not None:
                        out.append(record(source, "space weather field", key, key, observed, value=num(v)))
            elif isinstance(obj, list):
                for i, v in enumerate(obj[:12]):
                    if isinstance(v, dict):
                        walk(v, path+"["+str(i)+"]", depth+1, observed)
        walk(data)
        if not out:
            raise ValueError("no supported numeric space-weather fields")
    if isinstance(data, dict) and (data.get("error") or data.get("success") is False):
        raise ValueError("provider returned an error")
    return out[:180]

def nq_features(r):
    # N: engineered feature vector, not a learned latent language.
    x = (r.get("lat") or 0)/90
    y = (r.get("lon") or 0)/180
    d = r.get("distance_au")
    if d is None:
        d = r.get("distance_pc")
    scalar = r.get("magnitude")
    if scalar is None:
        scalar = r.get("value")
    if scalar is None:
        scalar = math.log1p(max(0, d)) if d is not None else 0
    z = math.tanh(scalar/10)
    angle = math.pi*(z+1)/2
    # Q: exact classical simulation of RY(angle) on |00>, then CNOT.
    a, b = math.cos(angle/2), math.sin(angle/2)
    return {"n":[round(x,6),round(y,6),round(z,6)],
            "q":[round(a*a,6),0,0,round(b*b,6)]}

def dedup(rows, indexed):
    seen = set() if indexed else []
    out, checks = [], 0
    for r in rows:
        key = r["id"]
        if indexed:
            checks += 1
            if key in seen:
                continue
            seen.add(key)
        else:
            found = False
            for k in seen:
                checks += 1
                if key == k:
                    found = True
                    break
            if found:
                continue
            seen.append(key)
        out.append(r)
    return out, checks

def evaluate_rsi(rows):
    # Holdout fixture is separate from live rows; promote only for identical output.
    rng = random.Random(9044)
    sample = [{"id":"fixture:"+str(rng.randrange(320))} for _ in range(500)]
    a, n = dedup(sample, False)
    b, m = dedup(sample, True)
    base, live_n = dedup(rows, False)
    candidate, live_m = dedup(rows, True)
    accept = a == b and m < n and base == candidate and live_m <= live_n
    return (candidate if accept else base), dict(policy="hash-index" if accept else "linear",
        holdout_equivalent=a==b, holdout_linear_checks=n, holdout_indexed_checks=m,
        batch_equivalent=base==candidate, batch_linear_checks=live_n, batch_indexed_checks=live_m,
        promoted=accept, metric="key checks, not runtime; synthetic holdout")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Hub:
    def __init__(self, offline=False):
        self.offline = offline
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.feeds = {k: dict(records=[], fetched=None, at=0., error=None, next=0., failures=0) for k in SOURCES}
    def fetch(self, k):
        name, url, ttl = SOURCES[k]
        try:
            req = urllib.request.Request(url, headers={"Accept":"application/json", "User-Agent":"XUNIA-COSMOS/1.0 (public science dashboard)"})
            with urllib.request.build_opener(NoRedirect()).open(req, timeout=12) as res:
                raw = res.read(4_000_001)
            if len(raw)>4_000_000:
                raise ValueError("response exceeds 4 MB limit")
            records = normalize(k, json.loads(raw))
            with self.lock:
                self.feeds[k].update(records=records, fetched=now(), at=time.time(), error=None, next=time.monotonic()+ttl, failures=0)
        except Exception as exc:
            with self.lock:
                f = self.feeds[k]
                f["failures"] += 1
                f.update(error=label(exc), next=time.monotonic()+min(3600,max(60,ttl/4)*2**min(4,f["failures"]-1)))
    def worker(self):
        while not self.stop.is_set():
            for k in SOURCES:
                if self.stop.is_set():
                    return
                if not self.offline and time.monotonic() >= self.feeds[k]["next"]:
                    self.fetch(k)
            self.stop.wait(3)
    def snapshot(self):
        with self.lock:
            sources, allrows = [], []
            for k, (name,url,ttl) in SOURCES.items():
                f=self.feeds[k]
                age=max(0,int(time.time()-f["at"])) if f["fetched"] else None
                status=("offline" if self.offline else "stale" if f["fetched"] and (f["error"] or age>2*ttl) else
                        "fresh" if f["fetched"] else "unavailable" if f["error"] else "pending")
                sources.append(dict(id=k, name=name, url=url, status=status, fetched=f["fetched"], age_seconds=age,
                                    count=len(f["records"]), interval_seconds=ttl, error=f["error"]))
                for r in f["records"]:
                    allrows.append(dict(r, fetched=f["fetched"], freshness=status, nq=nq_features(r)))
        rows, rsi=evaluate_rsi(allrows)
        return dict(generated=now(), sources=sources, records=rows, rsi=rsi, offline=self.offline,
                    ontology={"roles":["observer","normalizer","validator","ontology linker","NQ encoder"],"links":["source -> record","record -> observation or forecast or catalog entry","record -> NQ feature vector"],"execution":"local deterministic workers; no LLM or quantum hardware"})

def make_handler(hub):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path=urllib.parse.urlsplit(self.path).path
            if path=="/api/snapshot":
                content=json.dumps(hub.snapshot(), allow_nan=False).encode()
                mime="application/json"
            elif path in ("/", "/cosmos", "/nq_cosmos.html", "/nq_recon.html", "/nq_kraken.html"):
                filename={"/":"nq_cosmos_live.html", "/cosmos":"nq_cosmos.html"}.get(path,path[1:])
                try:
                    content=(ROOT/filename).read_bytes()
                except OSError:
                    self.send_error(404)
                    return
                mime="text/html; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type",mime)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Length",str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        def log_message(self, fmt, *args):
            pass
    return Handler

def self_test():
    nasa=normalize("nasa",{"events":[{"id":"fixture-1","title":"Example","geometry":[{"type":"Point","coordinates":[-77,37],"date":"2026-12-01"}]}]})
    assert nasa[0]["lat"]==37 and nasa[0]["lon"]==-77
    cad=normalize("jpl",{"fields":["des","cd","dist","v_rel"],"data":[["TEST","2026-Dec-16","0.03","12.5"]]})
    assert cad[0]["distance_au"]==.03 and cad[0]["time_basis"]=="predicted closest approach"
    cat=normalize("catalog",[{"pl_name":"fixture-planet","ra":12,"dec":-20,"sy_dist":3}])
    assert cat[0]["ra"]==12
    eq=normalize("osiris_earth",{"features":[{"id":"test","properties":{"mag":4,"place":"Fixture event","time":1700000000000},"geometry":{"type":"Point","coordinates":[-122,40,5]}}]})
    assert eq[0]["magnitude"]==4 and eq[0]["lon"]==-122
    sw=normalize("osiris_space",{"data":{"kp":3,"timestamp":"2026-12-16"}})
    assert sw[0]["value"]==3
    rows, rsi=evaluate_rsi((nasa+cad+cat+eq+sw)*3)
    assert len(rows)==5 and rsi["promoted"]
    assert abs(sum(nq_features(rows[0])["q"])-1)<1e-5
    hub=Hub(True)
    snapshot=hub.snapshot()
    assert not snapshot["records"] and all(s["status"]=="offline" for s in snapshot["sources"])
    server=ThreadingHTTPServer(("127.0.0.1",0),make_handler(hub))
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    try:
        base="http://127.0.0.1:"+str(server.server_port)
        assert json.load(urllib.request.urlopen(base+"/api/snapshot"))["offline"]
        assert b"XUNIA" in urllib.request.urlopen(base+"/").read()
        assert b"XUNIA" in urllib.request.urlopen(base+"/cosmos").read()
    finally:
        server.shutdown();server.server_close()
    print("PASS: five source fixtures, normalization, provenance, NQ probabilities, RSI equivalence, offline snapshot, local HTTP routes")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--offline",action="store_true")
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--no-open",action="store_true")
    p.add_argument("--port",type=int,default=8765)
    args=p.parse_args()
    if args.self_test:
        self_test();return
    hub=Hub(args.offline)
    server=ThreadingHTTPServer(("127.0.0.1",args.port),make_handler(hub))
    threading.Thread(target=hub.worker,daemon=True).start()
    url="http://127.0.0.1:"+str(args.port)
    print("XUNIA / COSMOS LIVE :: "+url+" | "+("OFFLINE" if args.offline else "PUBLIC FEED MODE")+" | Ctrl+C stops")
    if not args.no_open:
        threading.Timer(.4,lambda:webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        hub.stop.set();server.server_close()

if __name__=="__main__":
    main()
