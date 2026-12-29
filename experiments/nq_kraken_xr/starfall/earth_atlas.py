"""Optional Earth atlas. Only explicit requests send simulated coordinates."""
import base64
import io
import json
import math
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageFilter
from park_globe import PORTS, course
from terminal_park import ESC, RESET


def request(host, path, limit):
    conn = HTTPSConnection(host, timeout=12)
    try:
        conn.request("GET", path, headers={"User-Agent":"XuniaStarfall/1.0 (github.com/sonoxo/gpt-doug-llm)"})
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError(res.status)
        data = res.read(limit+1)
        if len(data)>limit:
            raise ValueError("Response too large")
        return data
    finally:
        conn.close()


def xy(center,pos):
    d,a = course(center,pos)
    return d*math.sin(a),d*math.cos(a)


def features(center, data):
    roads, buildings = [], []
    for item in data["elements"][:4500]:
        tags = item.get("tags",{})
        points = [xy(center,(p["lat"],p["lon"])) for p in item.get("geometry",[])[:160]]
        if len(points)<2 or any(not math.isfinite(x+y) or abs(x)+abs(y)>20000 for x,y in points):
            continue
        if "building" in tags and len(points)>=4 and points[0]==points[-1]:
            try:
                height = float(tags["height"]) if "height" in tags else 3.3*float(tags["building:levels"])
            except (KeyError,ValueError,TypeError):
                height = 8+item["id"]%26
            buildings.append((points,max(3,min(550,height))))
        elif "highway" in tags:
            motor = tags["highway"] not in ("footway","steps","pedestrian","cycleway","path","bridleway")
            roads.append((points,motor))
    return roads,buildings


def osm(center):
    radius = "around:650,%.5f,%.5f"%center
    query = f'[out:json][timeout:15];(way["highway"]({radius});way["building"]({radius}););out geom;'
    data = request("overpass-api.de","/api/interpreter?"+urlencode({"data":query}),8000000)
    return features(center,json.loads(data))


def aerial(center, zoom=15, eox=False):
    # Nine adjacent Web Mercator tiles, no background crawling.
    lat,lon = center
    if abs(lat)>=85 or not eox and not (24<lat<50 and -125<lon<-66):
        return None
    n = 2**zoom
    tx = (lon+180)*n/360
    ty = (1-math.asinh(math.tan(math.radians(lat)))/math.pi)*n/2
    canvas = Image.new("RGB",(768,768))
    def fetch(pair):
        x,y = pair
        row,col = min(n-1,max(0,int(ty)+y)),(int(tx)+x)%n
        if eox:
            host = "tiles.maps.eox.at"
            path = f"/wmts/1.0.0/s2cloudless-3857/default/g/{zoom}/{row}/{col}.jpg"
        else:
            host = "basemap.nationalmap.gov"
            path = f"/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{zoom}/{row}/{col}"
        tile = Image.open(io.BytesIO(request(host,path,500000)),formats=["JPEG","PNG"])
        if tile.size!=(256,256):
            raise ValueError("Tile size")
        return x,y,tile.convert("RGB")
    with ThreadPoolExecutor(3) as pool:
        for x,y,tile in pool.map(fetch,[(x,y) for x in range(-1,2) for y in range(-1,2)]):
            canvas.paste(tile,((x+1)*256,(y+1)*256))
    # Feather the near mosaic into the wider landscape at its boundary.
    alpha = Image.new("L",canvas.size,255)
    pen = ImageDraw.Draw(alpha)
    for i in range(32):
        pen.rectangle((i,i,767-i,767-i),outline=i*8)
    canvas.putalpha(alpha)
    return canvas,(1+tx%1)*256,(1+ty%1)*256,40075017*math.cos(math.radians(lat))/(256*n)


def grid(seed):
    rng = random.Random(seed)
    roads,blocks = [],[]
    for a in range(-800,801,80):
        roads.extend([([(a,-900),(a,900)],True),([(-900,a),(900,a)],True)])
        for b in range(-800,801,80):
            for dx in (9,44):
                x,y = a+dx,b+9
                blocks.append(([(x,y),(x+27,y),(x+27,y+58),(x,y+58),(x,y)],rng.randrange(8,115)))
    return roads,blocks


def route(points):
    lengths = [0.]
    for a,b in zip(points,points[1:]):
        lengths.append(lengths[-1]+math.dist(a,b))
    return points,lengths


def travel(track,meters):
    from bisect import bisect_right
    points,lengths = track
    d = lengths[-1]-abs(meters%(2*lengths[-1])-lengths[-1])
    i = min(len(points)-2,bisect_right(lengths,d)-1)
    k = (d-lengths[i])/max(.001,lengths[i+1]-lengths[i])
    return tuple(x+(y-x)*k for x,y in zip(points[i],points[i+1]))


class District:
    def __init__(self,center,roads,blocks,photo=None,mapped=False):
        self.center,self.photo,self.mapped = center,photo,mapped
        self.far = None
        self.eox = False
        self.roads,self.blocks = roads,blocks
        self.tracks = [route(p) for p,motor in roads if motor and math.dist(p[0],p[-1])>25]
        self.walks = [route(p) for p,_ in roads if math.dist(p[0],p[-1])>15]
        self.tracks.sort(key=lambda r:min(x*x+y*y for x,y in r[0]))
        self.walks.sort(key=lambda r:min(x*x+y*y for x,y in r[0]))

    def source(self):
        parts = ["OSM © contributors" if self.mapped else "SIM grid"]
        if self.photo:
            provider = "EOX 2016" if self.eox else "USGS"
            parts = parts+[provider] if self.mapped else [provider+" photo"]
        return " + ".join(parts)


class Atlas:
    def __init__(self,cities):
        self.cities = cities
        self.entry = None
        self.matches = []
        self.name = "Richmond"
        self.center = PORTS[0][1:]
        self.zone = None
        self.pending = False
        self.cooldown = 0
        self.status = "M fetch map"
        self.cache = {}
        self.bins = {}
        for name,(a,b) in cities:
            self.bins.setdefault((math.floor(a),math.floor(b)),[]).append((name,(a,b)))
        self.urban = True

    def search(self,g,key):
        if key=="\x1b":
            self.entry = None
            return
        if key=="\t" and self.matches:
            self.matches.append(self.matches.pop(0))
            return
        if key in ("\r","\n"):
            if self.matches:
                self.name,self.center = self.matches[0]
                g.pos,g.mode,g.auto,g.yaw = self.center,1,False,0.
                self.entry = None
                self.zone = None
                self.urban = True
                g.note = self.name+" / M to load real map"
            return
        if key in ("\b","\x7f"):
            self.entry = self.entry[:-1]
        elif key.isprintable() and len(self.entry)<32:
            self.entry += key
        term = self.entry.casefold().strip()
        self.matches = []
        if term:
            self.matches = [(n,p) for n,p in self.cities if n.casefold().startswith(term)][:30]

    def load(self,pos):
        key = tuple(round(v,5) for v in pos)
        if not self.pending and key in self.cache:
            self.zone = self.cache[key]
            self.status = "Cached"
            return
        if self.pending or time.monotonic()<self.cooldown:
            self.status = "Wait for map cooldown"
            return
        self.pending = True
        self.cooldown = time.monotonic()+30
        self.status = "Loading map"
        def worker():
            try:
                def attempt(fn,*args):
                    try:
                        return fn(*args)
                    except Exception:
                        return None
                with ThreadPoolExecutor(2) as pool:
                    mapping = pool.submit(attempt,osm,key)
                    photo = attempt(aerial,key,16)
                    eox = photo is None
                    if eox:
                        photo = attempt(aerial,key,13,True)
                    far = attempt(aerial,key,10 if eox else 12,eox) if photo else None
                    roads,blocks = mapping.result() or ([],[])
                if roads or blocks or photo:
                    if len(self.cache)>=6:
                        self.cache.pop(next(iter(self.cache)))
                    zone = District(key,roads,blocks,photo,bool(roads or blocks))
                    zone.far,zone.eox = far,eox
                    self.cache[key] = zone
                    self.status = "Map ready"
                else:
                    self.status = "Map unavailable"
            finally:
                self.pending = False
        threading.Thread(target=worker,daemon=True).start()

    def district(self,pos):
        if course(self.center,pos)[0]>(10000 if self.urban else 500):
            a,b = map(math.floor,pos)
            near = [item for i in (-1,0,1) for j in (-1,0,1)
                    for item in self.bins.get((a+i,b+j),[])]
            closest = min(near,key=lambda item:course(pos,item[1])[0],default=None)
            self.urban = bool(closest and course(pos,closest[1])[0]<10000)
            self.name,self.center = closest if self.urban else ("Open terrain",pos)
            self.zone = None
        if not self.pending:
            for zone in reversed(tuple(self.cache.values())):
                if course(zone.center,pos)[0]<480:
                    self.zone = zone
                    return zone
        if self.zone and course(self.zone.center,pos)[0]<480:
            return self.zone
        if not self.urban:
            return None
        self.zone = District(pos,*grid(self.name))
        return self.zone


def scene(zone,g,w,h,t,day,kind,activity,detail):
    """Project ground imagery and extrude local footprints in camera space."""
    ox,oy = xy(zone.center,g.pos)
    sa,ca = math.sin(g.yaw),math.cos(g.yaw)
    cinematic = bool(zone.photo and g.mode and getattr(g,"photo_view",True))
    eye = 150 if g.mode else 2.2
    if g.mode:
        if cinematic and zone.far:
            eye = 260 if not zone.eox else 1000
        ox -= sa*eye*1.62
        oy -= ca*eye*1.62
    f = .82*h
    horizon = int(h*(.14 if g.mode else .49))
    tilt = (h/2-horizon)/f if cinematic else 0
    sec = math.sqrt(1+tilt*tilt)
    blue,gold = ((53,121,184),(255,219,165)) if day else ((7,14,43),(123,78,125))
    if kind!="Clear":
        blue,gold = (59,78,105),(172,184,194)
    image = Image.new("RGB",(w,h))
    draw = ImageDraw.Draw(image)
    for y in range(h):
        k = min(1,y/max(1,horizon))
        col = tuple(round(a+(b-a)*k) for a,b in zip(blue,gold)) if y<=horizon else (
            (102,113,99) if day else (31,41,52))
        draw.line((0,y,w,y),fill=col)
    if day and kind=="Clear":
        sun = int(w*(.5+.38*math.cos(g.yaw)))
        radius = max(2,h//(72 if cinematic else 30))
        draw.ellipse((sun-radius,horizon//2-radius,sun+radius,horizon//2+radius),(255,250,212))
    for layer in (zone.far,zone.photo):
        if layer is None:
            continue
        tile,u,v,scale = layer
        # Pixel offsets relative to the horizon are inversely proportional to depth.
        a = u+(ox-sa*eye*tilt)/scale
        b = v-(oy-ca*eye*tilt)/scale
        m = eye*sec/scale
        coeff = (ca*m,a, a+ (sa*f*sec-ca*w/2)*m,
                 sa*m,b, b- (ca*f*sec+sa*w/2)*m,0,1)
        floor = tile.transform((w,h-horizon-1),Image.Transform.PERSPECTIVE,coeff,
                               Image.Resampling.BILINEAR,fillcolor=(0,0,0,0) if tile.mode=="RGBA" else (114,119,109))
        mask = floor.getchannel("A") if floor.mode=="RGBA" else None
        if not day:
            floor = floor.convert("RGB").point(lambda c:int(c*.34))
        image.paste(floor,(0,horizon+1),mask)

    def local(p):
        x,y = p[0]-ox,p[1]-oy
        return x*ca-y*sa,x*sa+y*ca

    def project(p,z=0):
        depth = p[1]+(eye-z)*tilt
        return (round(w/2+p[0]*f*sec/depth),round(horizon+(eye-z)*f*sec*sec/depth))

    def clip(points):
        out = []
        last = points[-1]
        for p in points:
            if (last[1]<2)!=(p[1]<2):
                out.append((last[0]+(p[0]-last[0])*(2-last[1])/(p[1]-last[1]),2))
            if p[1]>=2:
                out.append(p)
            last = p
        return out

    for road,motor in (() if cinematic else zone.roads):
        points = list(map(local,road))
        for a,b in zip(points,points[1:]):
            line = clip([a,b])
            if len(line)<2:
                continue
            size = max(1,min(w//4,int(f*(9 if motor else 3)/max(3,(a[1]+b[1])/2))))
            # Width must depend on visible depth, not the original segment endpoints.
            if min(a[1],b[1])<2:
                size = 2
            ends = list(map(project,line))
            draw.line(ends,(71,76,82) if day else (26,29,44),size)
            if size>3 and motor:
                draw.line(ends,(220,190,126),1)
    objects = []
    for idx,(ring,z) in enumerate(() if cinematic else zone.blocks):
        poly = clip(list(map(local,ring)))
        if len(poly)<3:
            continue
        d = sum(p[1] for p in poly)/len(poly)
        if d<10 or d>1250 or abs(poly[0][0])>d*w/(2*f)+120:
            continue
        objects.append((d,idx,poly,z))
        if day and d>30:
            shadow = [(x-z*.42,y+z*.22) for x,y in poly]
            draw.polygon([project(p) for p in shadow],(61,68,78))
    for group,tracks in enumerate((zone.tracks,zone.walks)):
        for i in range(min(len(tracks)*3,activity+detail*12)):
            p = local(travel(tracks[i%len(tracks)],i*76.3+t*(1.3 if group else 7+i%6)))
            if p[1]>2:
                objects.append((p[1],i,None,(p,group)))
    for d,idx,poly,z in sorted(objects,key=lambda o:-o[0]):
        if poly is None:
            point,person = z
            x,y = project(point)
            r = max(1,int(f/d))
            if person:
                draw.line((x,y,x,y-2*r),(72,213,194),max(1,r//2))
                draw.ellipse((x-r//3,y-2*r,x+r//3,y-r),(241,190,146))
            else:
                draw.rectangle((x-r,y-r,x+r,y+r),[(245,173,63),(226,231,235),(188,52,48)][idx%3])
                draw.point((x,y),(255,255,218))
            continue
        base = [project(p) for p in poly]
        roof = [project(p,z) for p in poly]
        if min(y for _,y in roof)>h:
            continue
        shade = (120+idx%48) if day else 45+idx%22
        for i in sorted(range(len(poly)),key=lambda i:-poly[i][1]-poly[i-1][1]):
            c = shade if poly[i][0]>poly[i-1][0] else int(shade*.66)
            draw.polygon((base[i-1],base[i],roof[i],roof[i-1]),(c,c+6,c+13))
            if detail and 12<d<240 and z>7:
                for floor in range(3,int(z),5):
                    draw.line((project(poly[i-1],floor),project(poly[i],floor)),
                              (81,96,108) if day else (210,158,89),1)
        if z<eye:
            c = min(230,shade+48)
            draw.polygon(roof,(c,c-5,c-13),outline=(shade,shade,shade))
    mist = Image.new("L",(1,h))
    for y in range(h):
        opacity = (182 if kind=="Clear" else 224)*math.exp(-abs(y-horizon)/(h*.16))
        if cinematic:
            depth = abs(y-horizon)/h
            opacity = 255*math.exp(-depth*(10 if kind=="Clear" else 6))
        mist.putpixel((0,y),round(opacity))
    image.paste(gold,(0,0,w,h),mist.resize((w,h)))
    if cinematic and day and kind=="Clear":
        # Soft, directional sunlight on the distant ground and sky.
        glow = Image.radial_gradient("L").point(lambda c:round(124*(1-c/255)**3))
        radius = max(1,h//4)
        image.paste((255,241,198),(sun-radius*2,horizon-radius,sun+radius*2,horizon+radius),
                    glow.resize((radius*4,radius*2)))
    if g.mode and day and not cinematic:
        # Sunlit cloud banks drift past the lens.
        clouds = Image.new("L",(max(1,w//4),max(1,h//4)))
        brush = ImageDraw.Draw(clouds)
        rng = random.Random(42)
        for i in range(9):
            x = ((rng.random()+t*.003+g.yaw/math.tau)%1)*w/4
            y = (rng.random()*.48+.1)*h/4
            for _ in range(14):
                u = x+rng.uniform(-.08,.08)*w/4
                r = rng.uniform(.008,.057)*h/4
                brush.ellipse((u-r,y-r*1.6,u+r,y+r),rng.randrange(60,170))
        image.paste((255,239,217),(0,0,w,h),clouds.filter(ImageFilter.GaussianBlur(max(1,h/180))).resize((w,h)))
    draw = ImageDraw.Draw(image)
    if kind in ("Rain","Snow"):
        for i in range(w):
            x,y = (i*73)%w,(i*109+int(t*h))%h
            draw.line((x,y,x+1,y+(4 if kind=="Rain" else 1)),(220,230,239))
    return image


def display(image,w,h,inline):
    if inline:
        out = io.BytesIO()
        image.save(out,format="JPEG",quality=91)
        data = base64.b64encode(out.getvalue()).decode("ascii")
        return [f"{ESC}2;1H\033]1337;File=inline=1;width={w};height={h};preserveAspectRatio=0:{data}\a"]
    pix = image.resize((w,h*2),Image.Resampling.BILINEAR).load()
    import os
    basic = os.getenv("TERM_PROGRAM")=="Apple_Terminal"
    rows = []
    for y in range(0,2*h,2):
        parts = []
        last = None
        for x in range(w):
            pair = pix[x,y]+pix[x,y+1]
            if pair!=last:
                if basic:
                    a,b,c,d,e,f = (round(n/51) for n in pair)
                    parts.append(f"{ESC}38;5;{16+36*a+6*b+c};48;5;{16+36*d+6*e+f}m")
                else:
                    parts.append("\033[38;2;%d;%d;%d;48;2;%d;%d;%dm"%pair)
                last = pair
            parts.append("▀")
        rows.append("".join(parts)+RESET)
    return rows


def catalog():
    import geonamescache
    places = geonamescache.GeonamesCache(min_city_population=1000).get_cities()
    result = [(n,(a,b)) for n,a,b in PORTS]
    for city in sorted(places.values(),key=lambda c:-c["population"]):
        name = city["name"]
        if name and name.isprintable():
            result.append((name+" "+city["countrycode"],(city["latitude"],city["longitude"])))
    return result
