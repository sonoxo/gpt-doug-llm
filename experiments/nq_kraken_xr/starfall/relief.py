"""Loopback-only tile transport for Jetstream. No credentials or user URLs."""
import json
import re
import secrets
import threading
import webbrowser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def endpoint(key):
    match = re.fullmatch(r'(us|earth|dem)/(\d{1,2})/(\d{1,6})/(\d{1,6})', key)
    if match:
        kind = match[1]
        z, x, y = map(int, match.groups()[1:])
        if not (z in {'us':(15,), 'earth':(13,12), 'dem':(12,)}[kind] and x < 2**z and y < 2**z):
            raise ValueError
        return {
            'us':f'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}',
            'earth':f'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-3857/default/g/{z}/{y}/{x}.jpg',
            'dem':f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',
        }[kind]
    match = re.fullmatch(r'osm/(-?\d{1,2}\.\d{5})/(-?\d{1,3}\.\d{5})', key)
    if not match or abs(float(match[1]))>=85 or abs(float(match[2]))>180:
        raise ValueError
    ring = f'(around:780,{match[1]},{match[2]})'
    query = f'[out:json][timeout:15];(way["highway"]{ring};way["building"]{ring};);out geom;'
    return 'https://overpass-api.de/api/interpreter?' + urlencode({'data':query})

slots = threading.BoundedSemaphore(5)

def download(key):
    url = endpoint(key)
    osm = key.startswith('osm/')
    cap = 8000000 if osm else 600000
    with slots, build_opener(NoRedirect).open(Request(url, headers={'User-Agent':'XUNIA-Jetstream/2 (github.com/sonoxo/gpt-doug-llm)'}),timeout=19 if osm else 9) as r:
        body = r.read(cap+1)
    if len(body)>cap:
        raise ValueError
    if osm:
        obj = json.loads(body)
        if not isinstance(obj,dict) or not isinstance(obj.get('elements'),list) or obj.get('remark'):
            raise ValueError
        return 'application/json', body
    if body.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png', body
    if body.startswith(b'\xff\xd8\xff') and not key.startswith('dem/'):
        return 'image/jpeg', body
    raise ValueError

images = lru_cache(96)(download)
districts = lru_cache(4)(download)

def server(page):
    token = secrets.token_urlsafe(20)
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}' or self.headers.get('Sec-Fetch-Site')=='cross-site':
                return self.send_error(403)
            if self.path=='/'+token+'/':
                mime,body='text/html; charset=utf-8',page.replace('/*LOCAL_MAP*/false','true').encode()
            elif self.path.startswith('/'+token+'/map/'):
                key=self.path.split('/',3)[3]
                try:
                    mime,body=(districts if key.startswith('osm/') else images)(key)
                except HTTPError as ex:
                    return self.send_error(ex.code if 400<=ex.code<=599 else 502)
                except (OSError,ValueError):
                    return self.send_error(502)
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type',mime)
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self,*args):
            pass
    http = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    return http,f'http://127.0.0.1:{http.server_port}/{token}/'

def run(page):
    http,url=server(page)
    print('Richmond • requesting USGS, EOX, Mapzen and OSM game data. Ctrl-C stops the local server.',url,flush=True)
    with http:
        webbrowser.open(url+'#richmond')
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
