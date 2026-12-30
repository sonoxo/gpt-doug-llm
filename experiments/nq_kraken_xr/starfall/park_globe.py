"""XUNIA Earth. Spherical travel, local terrain and persistent outposts."""
import json
import os
import earth_life
import threading
import time
from bisect import bisect
from functools import lru_cache
from http.client import HTTPSConnection
from math import asin, atan2, cos, degrees, hypot, isfinite, pi, radians, sin, sqrt, tau
from pathlib import Path

from terminal_park import AGENTS

MONO = {22:"+",29:"x",35:"#",24:".",25:".",87:"*",153:"=",60:"=",197:"@",213:">",220:"O",230:"+"}
R = 6371000
PORTS = (
    ("Starfall / Richmond",37.54,-77.44), ("New York",40.75,-73.98),
    ("Mexico City",19.43,-99.13), ("Lima",-12.05,-77.04),
    ("Sao Paulo",-23.55,-46.63), ("London",51.51,-.13),
    ("Paris",48.86,2.35), ("Cairo",30.04,31.24), ("Lagos",6.52,3.38),
    ("Nairobi",-1.29,36.82), ("Cape Town",-33.92,18.42),
    ("Mumbai",19.08,72.88), ("Tokyo",35.68,139.69),
    ("Sydney",-33.87,151.21), ("Auckland",-36.85,174.76),
    ("McMurdo",-77.85,166.67), ("Honolulu",21.31,-157.86),
)
# Natural Earth 1:110m land exterior rings, hundredths of a degree.
RINGS = json.loads(Path(__file__).with_name("coast.json").read_text())
BANDS = [[] for _ in range(180)]
for ring in RINGS:
    for (x,y),(u,v) in zip(ring,ring[1:]):
        if y > v:
            x,y,u,v = u,v,x,y
        if v != y:
            for band in range(y//100+90,min(180,v//100+91)):
                BANDS[band].append((x,y,v,(u-x)/(v-y)))


@lru_cache(4096)
def shore(row):
    return sorted(x+(row-y)*s for x,y,v,s in BANDS[min(179,row//100+90)] if y<=row<v)


def land(lat,lon):
    return bisect(shore(round(lat*100)),lon*100)%2 or lat < -86


def course(pos, dest):
    a,b = map(radians,pos)
    c,d = map(radians,dest)
    east = cos(c)*sin(d-b)
    north = cos(a)*sin(c)-sin(a)*cos(c)*cos(d-b)
    return R*atan2(hypot(east,north),sin(a)*sin(c)+cos(a)*cos(c)*cos(d-b)),atan2(east,north)


def move(pos, angle, meters):
    a,b = map(radians,pos)
    d = meters/R
    z = sin(a)*cos(d)+cos(a)*sin(d)*cos(angle)
    lat = asin(max(-1,min(1,z)))
    lon = b+atan2(sin(angle)*sin(d)*cos(a),cos(d)-sin(a)*sin(lat))
    return degrees(lat),(degrees(lon)+180)%360-180


def weather(pos):
    conn = HTTPSConnection("api.open-meteo.com",timeout=5)
    try:
        conn.request("GET", "/v1/forecast?latitude=%.2f&longitude=%.2f&current=weather_code,temperature_2m,is_day"%pos)
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError
        cur = json.loads(res.read(32768))["current"]
        n = int(cur["weather_code"])
        kind = ("Snow" if 71<=n<=77 or n in (85,86) else "Rain" if n>=51
                else "Cloud" if n>=2 else "Clear")
        return kind,bool(cur["is_day"]),"%dC"%round(float(cur["temperature_2m"]))
    finally:
        conn.close()


class Globe:
    def __init__(self):
        self.active = self.auto = False
        self.pos = PORTS[0][1:]
        self.yaw = 0.
        self.mode = 2
        self.target = 1
        self.visited = 1
        self.last = 0
        self.homes = []
        self.harvest = []
        self.home = None
        self.jobs = 0
        self.note = "N to fly to New York. F to land and deliver."
        self.settlements = {}
        self.atlas = None
        if os.getenv("STARFALL_ATLAS")=="1":
            from earth_atlas import Atlas,catalog
            self.atlas = Atlas(catalog())
            self.active = True
            self.mode = 1
        self.report = None
        self.retry = 0.

    def dump(self):
        return dict(settlements=self.settlements,pos=self.pos,yaw=self.yaw,mode=self.mode,target=self.target,
                    harvest=self.harvest,last=self.last,visited=self.visited,homes=self.homes,home=self.home,jobs=self.jobs,active=self.active)

    def load(self,data):
        if type(data) is dict:
            earth_life.validate(data.setdefault("settlements",{}))
        def coord(p):
            return (type(p) is list and len(p)==2 and all(type(n) in (float,int) and isfinite(n)
                    for n in p) and abs(p[0])<=90 and abs(p[1])<=180)
        if not (type(data) is dict and data.keys()==self.dump().keys() and coord(data["pos"])
                and type(data["active"]) is bool and type(data["yaw"]) in (int,float)
                and abs(data["yaw"])<=tau and type(data["homes"]) is list and len(data["homes"])<=64
                and type(data["harvest"]) is list and len(data["harvest"])==len(data["homes"])
                and all(type(n) is int and 0<=n<=10**12 for n in data["harvest"])
                and all(coord(p) for p in data["homes"])
                and (data["home"] is None or coord(data["home"]) and data["home"] in data["homes"])
                and all(type(data[k]) is int and 0<=data[k]<limit for k,limit in
                        (("last",len(PORTS)),("mode",3),("target",len(PORTS)),("jobs",10**10),("visited",1<<len(PORTS))))):
            raise ValueError("Invalid globe")
        self.__dict__.update(data)
        self.pos = tuple(self.pos)
        self.note = "Flight log restored. N guide / G park."

    def fetch(self):
        if time.monotonic()<self.retry:
            self.note = "Weather cooldown. Try again in 30 seconds."
            return
        self.retry = time.monotonic()+30
        p = self.pos
        def worker():
            try:
                self.report = (p,time.monotonic(),weather(p))
            except Exception:
                self.report = None
                self.note = "Weather unavailable. Using simulation."
        self.note = "Requesting Open-Meteo weather..."
        threading.Thread(target=worker,daemon=True).start()

    def advance(self,dt):
        if not self.auto:
            return
        dest = PORTS[self.target][1:]
        distance,self.yaw = course(self.pos,dest)
        step = min(dt,.2)*max(90,distance*1.6)
        if distance<=step+5:
            self.pos = dest
            self.auto = False
            self.mode = 1
            self.note = "Arrived! F to land. B builds a home."
        else:
            self.pos = move(self.pos,self.yaw,step)
            if distance<2500:
                self.mode = 1

    def key(self,k,g):
        state = g.city.state
        if self.atlas and k=="/":
            self.mode = 1
            self.auto = False
            self.atlas.entry = ""
            self.atlas.matches = []
            return
        if self.atlas and k=="z":
            self.photo_view = not getattr(self,"photo_view",True)
            self.note = "Photo flight if available" if self.photo_view else "3D overlays"
            return
        if self.atlas and k=="m":
            if self.mode==2:
                self.mode = 1
            self.auto = False
            self.atlas.load(self.pos)
            return
        if self.atlas and k=="e" and not self.mode:
            if self.atlas.district(self.pos) is None:
                self.note = "No nearby settlement."
                return
            row = earth_life.update(self.settlements,self.atlas.center,state["tick"])
            if row and row[5]!=state["tick"]+1 and state["bank"]>=3:
                row[5] = state["tick"]+1
                row[2] = min(25000,row[2]+30)
                g.city.spend(state,"bank",3)
                state["wallet"] += 3
                g.city.remember(3,"Local delivery completed in "+self.atlas.name[:40])
                self.note = "Food run +3 cr / 30 portions delivered"
                g.checkpoint()
            else:
                self.note = "No shift available."
            return
        if k=="g":
            self.active = self.auto = False
            g.message = "Welcome to Starfall. G resumes the globe."
        elif k=="o":
            self.fetch()
        elif k in ("t","\t","y"):
            self.target = (self.target+(-1 if k=="y" else 1))%len(PORTS)
            self.auto = False
            self.note = "N guide / land within 1 km to deliver"
        elif k=="n":
            self.auto = not self.auto
            if self.auto:
                self.mode = 2
            self.note = "DOUG / automatic approach" if self.auto else "Manual control"
        elif k in "wasdjl":
            self.auto = False
            if k in "jl":
                self.yaw = (self.yaw+(.18 if k=="l" else -.18))%tau
            else:
                self.pos = move(self.pos,self.yaw+"wdsa".index(k)*pi/2,(5,180,180000)[self.mode])
            self.note = "Manual control"
        elif k in ("i","k","f"):
            self.auto = False
            self.mode = (0 if self.mode else 1) if k=="f" else max(0,min(2,self.mode+(1 if k=="i" else -1)))
            self.note = ("B build / H home","I orbit / K land","K descend")[self.mode]
            if self.mode==0 and course(self.pos,PORTS[self.target][1:])[0]<=1000:
                self.deliver(g)
        elif k=="b":
            if self.mode:
                self.note = "Land first."
            elif len(self.homes)>=64 or (not g.city.unlimited and state["wallet"]<10):
                self.note = "Need 10 credits and a free plot (64 max)."
            elif any(course(self.pos,p)[0]<100 for p in self.homes):
                self.note = "Already settled within 100 m."
            else:
                g.city.spend(state,"wallet",10)
                state["bank"] += 10
                self.home = list(self.pos)
                self.homes.append(self.home)
                self.harvest.append(state["tick"])
                self.note = "Habitat built. H returns here."
                g.checkpoint()
        elif k=="u":
            i = self.nearby()
            if i is None:
                self.note = "Land within 100 m of a home to trade."
                return
            count = min(6,(state["tick"]-self.harvest[i])//2,state["bank"]//2)
            if count<1:
                self.note = "No surplus or treasury funds yet."
                return
            self.harvest[i] = state["tick"]
            g.city.spend(state,"bank",2*count)
            state["wallet"] += 2*count
            g.city.remember(3,f"Received {count} supply crates from habitat {i+1}.")
            g.city.people[3]["player"] += 1
            self.note = f"HIVE collected {count} crates / +{2*count} credits"
            g.checkpoint()
        elif k=="h" and self.homes:
            self.auto = False
            if list(self.pos)==self.home:
                self.home = self.homes[(self.homes.index(self.home)+1)%len(self.homes)]
            self.pos = tuple(self.home)
            self.mode = 0
            self.note = "Home / H cycles habitats"

    def deliver(self,g):
        s = g.city.state
        i = self.target
        if self.last==i:
            self.note = "Cargo loaded. Choose a different port with Tab."
            return
        self.last = i
        self.visited |= 1<<i
        agent = self.jobs%4
        reward = min(8,s["bank"])
        g.city.spend(s,"bank",reward)
        s["wallet"] += reward
        g.city.people[agent]["player"] += 1
        g.city.remember(agent,"Player delivered to "+PORTS[i][0])
        self.jobs += 1
        self.note = f"{AGENTS[agent]} +{reward} credits / {PORTS[i][0]} delivered"
        self.target = (i+1)%len(PORTS)
        g.checkpoint()

    def nearby(self):
        if not self.mode:
            return next((i for i,p in enumerate(self.homes) if course(self.pos,p)[0]<100),None)

    def brief(self):
        d,b = course(self.pos,PORTS[self.target][1:])
        return (f"Earth courier near {self.pos[0]:.3f}, {self.pos[1]:.3f}. "
                f"Deliver to {PORTS[self.target][0]}, {d/1000:.1f} km away, "
                f"heading {degrees(b)%360:.0f}. N guides, F lands. G returns to the park.")

    def render(self,g,w,h,t,paint,ink,color):
        a,b = self.pos
        distance,angle = course(self.pos,PORTS[self.target][1:])
        report = self.report
        live = report and time.monotonic()-report[1]<900 and course(self.pos,report[0])[0]<25000
        kind,day,temp = report[2] if live else (("Clear","Cloud","Rain")[int(g.clock//90)%3],
                                                 (g.clock/180+b/360)%1<.58,"")
        if self.atlas and self.mode!=2 and (self.atlas.district(self.pos) or self.atlas.entry is not None):
            from earth_atlas import scene,display
            from park_life import fit
            atlas = self.atlas
            zone = atlas.district(self.pos)
            if not zone:
                return ["/ Find city "+atlas.entry,atlas.matches[0][0] if atlas.matches else "Type a city name"]
            row = earth_life.update(self.settlements,atlas.center,g.city.state["tick"])
            inline = color and os.getenv("TERM_PROGRAM")=="iTerm.app" and not os.getenv("TMUX")
            scale = min((6,8,10)[g.detail],1680/w,1050/(2*h)) if inline else 2
            frame = scene(zone,self,round(w*scale),round(h*scale*2),t,day,kind,12+min(72,row[1]//5) if row else 12,g.detail)
            if color:
                art = display(frame,w,h,inline)
            else:
                gray = frame.convert("L").resize((w,h)).load()
                art = ["".join(" .:-=+*#%@"[gray[x,y]//26] for x in range(w)) for y in range(h)]
            if inline:
                art += [""]*(h-1)
            def line(s):
                return fit(s,w)
            search = "/ find city   M map   Z photo/3D   E work   G park"
            if atlas.entry is not None:
                search = "Find "+atlas.entry+" > "+(atlas.matches[0][0] if atlas.matches else "...")+"  Tab/Enter"
            stats = f"{row[1]} locals / {row[4]} farmers / {row[2]} food / {row[3]}% approval" if row else "Settlement limit"
            if zone.eox:
                stats = "EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH"
            credit = "Modified Copernicus Sentinel data 2016 & 2017 / CC BY 4.0" if zone.eox else "GeoNames / © OpenStreetMap contributors / SIM traffic"
            style = "PHOTO" if zone.photo and self.mode and getattr(self,"photo_view",True) else "3D"
            return [ink(87,line(f"XUNIA {style}  {atlas.name} / {zone.source()} / {atlas.status}"))]+art+[
                ink(222,line(search)),line(stats),
                line(f"{'Unlimited SIM' if g.city.unlimited else g.city.state['wallet']} cr  {kind} "+("LIVE" if live else "SIM")+" / "+self.note),
                line(f"{PORTS[self.target][0]} {distance/1000:.1f}km  N guide  V city  C crew"),
                line("WASD move JL turn IK altitude F land O weather X exit"),
                line(credit)]
        if self.mode==2:
            pixels = planet(w,h*2,self.pos,self.target,self.visited)
        else:
            pixels = terrain(w,h*2,self,t,kind,day,g.detail)
        def label(c,s):
            return ink(c,s[:w].center(w))
        mode = ("WALK" if land(a,b) or any(course(self.pos,p[1:])[0]<1500 for p in PORTS)
                else "SAIL","FLIGHT","ORBIT")[self.mode]
        rows = [label(87,f"XUNIA EARTH / {mode}  {a:+.4f} {b:+.4f}  {bin(self.visited).count("1")}/{len(PORTS)} ports")]
        for y in range(0,h*2,2):
            line = []
            last = None
            for pair in zip(pixels[y],pixels[y+1]):
                if color and last!=pair:
                    line.append(paint(*pair))
                    last = pair
                if color:
                    line.append("▀")
                elif self.mode==2:
                    line.append(MONO.get(max(pair)," "))
                else:
                    line.append(" .:-=+*#%@"[min(9,max(pair)//25)])
            rows.append("".join(line)+("\033[0m" if color else ""))
        bearing = (degrees(angle-self.yaw)+180)%360-180
        turn = "LAND" if distance<=1000 else f"{abs(bearing):.0f} deg "+("R" if bearing>0 else "L")
        agent = AGENTS[self.jobs%4]
        i = self.nearby()
        footer = "O weather  G park  C crew  P save  X exit  "+g.save_status
        if i is not None:
            crates = max(0,min(6,(g.city.state["tick"]-self.harvest[i])//2))
            footer = f"Home {i+1} / {crates}/6 crates  U sell  G park  X exit"
        if self.atlas:
            footer = "/ city  M local map  G park  X exit"
        rows.extend([label(222,f"{agent} > {PORTS[self.target][0]}  {distance/1000:.2f} km  {turn}"),
                     label(87,self.note),
                     label(230,f"{'Unlimited SIM' if g.city.unlimited else g.city.state['wallet']} cr / {len(self.homes)} homes / {self.jobs} drops / "+
                           ("LIVE " if live else "SIM ")+kind+" "+temp),
                     label(153,"WASD move  JL turn  IK altitude  F land/lift"),
                     label(153,"Tab/Y port  N autopilot  B build  H homes  V town"),
                     label(153,footer)])
        return rows


def planet(w,h,pos,target,visited):
    lat,lon = map(radians,pos)
    ca,sa = cos(lat),sin(lat)
    r = min(w,h)*.46
    pixels = []
    for i in range(h):
        y = (h/2-i)/r
        row = []
        for j in range(w):
            x = (j-w//2)/r
            q = 1-x*x-y*y
            if q<0:
                c = 110 if q>-.07 else 230 if (j*71+i*193)%271==0 else 17
            else:
                z = sqrt(q)
                a = degrees(asin(max(-1,min(1,y*ca+z*sa))))
                b = (degrees(lon+atan2(x,z*ca-y*sa))+180)%360-180
                light = z-.45*x+.25*y
                c = (35 if light>.55 else 29 if light>.15 else 22) if land(a,b) else (
                    25 if light>.55 else 24 if light>.15 else 18)
                if abs(a)>73:
                    c = 153 if light>.3 else 60
                if q<.065:
                    c = 87
            row.append(c)
        pixels.append(row)
    for i,(_,a,b) in enumerate(PORTS):
        a,b = radians(a),radians(b)-lon
        if sa*sin(a)+ca*cos(a)*cos(b)>0:
            u = round(w//2+r*cos(a)*sin(b))
            v = round(h/2-r*(ca*sin(a)-sa*cos(a)*cos(b)))
            pixels[v][u] = 220 if visited>>i&1 else 230
    d,b = course(pos,PORTS[target][1:])
    for step in range(1,10):
        f = min(1,d/R)*r*step/10
        pixels[round(h/2-f*cos(b))][round(w//2+f*sin(b))] = 213
    pixels[h//2][w//2] = 197
    return pixels


def terrain(w,h,g,t,kind,day,detail):
    # Front-to-back height field. Coordinates are metres in the local tangent plane.
    horizon = int(h*(.21 if g.mode else .47))
    sky = (25,67,110,153,223,222) if day else (17,18,19,55,98,168)
    if kind!="Clear":
        sky = (60,61,66,103,145,151)
    px = [[sky[min(5,6*y//horizon)]]*w for y in range(h)]
    lat,lon = g.pos
    port = min(PORTS,key=lambda p:course(g.pos,p[1:])[0])
    city = course(g.pos,port[1:])[0]<18000
    water = not city and not land(lat,lon)
    a,b = radians(lat),radians(lon)
    x0,y0 = R*b*cos(a),R*a
    if city:
        d,br = course(port[1:],g.pos)
        x0,y0 = d*sin(br),d*cos(br)
    eye = 320 if g.mode else 4
    limit = [h]*w
    f = min(w*.65,h*.99)
    sa,ca = sin(g.yaw),cos(g.yaw)
    rays = [(sa+(j-w/2)*ca/f,ca-(j-w/2)*sa/f) for j in range(w)]
    d = 90 if g.mode else 2
    while d < (5400 if g.mode else 1200):
        scale = f/d
        for j,(rx,ry) in enumerate(rays):
            if limit[j]<=0:
                continue
            x,y = x0+rx*d,y0+ry*d
            bx,by = int(x//86),int(y//86)
            seed = (bx*73856093 ^ by*19349663 ^ int(port[1]*100))%997
            z = 0
            c = 24 if not day else 25
            if city:
                river = abs(x-530-160*sin(y*.002))<110
                if not river or y%600<32:
                    c = 238 if not day else 60
                    if x%86>19 and y%86>19 and not river and (g.mode or d>15):
                        z = 12+seed%128
                        c = (110,145,180,103)[seed%4] if day else 61
                        if seed%7==0:
                            z,c = 1,35
                    elif x%86<3 or y%86<3:
                        c = 220
            elif not water:
                z = max(0,(sin(x*.003)+cos(y*.004)+.6)*55)
                c = 29 if z<50 else 35 if z<110 else 137
                if not g.mode:
                    z = max(0,z-85)*min(1,d/200)
            if c in (24,25) and int(y+t*4)%19<2:
                c = 110
            top = max(0,int(horizon+(eye-z)*scale))
            if top>=limit[j]:
                continue
            bottom = min(limit[j],int(horizon+eye*scale))
            for row in range(top,limit[j]):
                shade = c
                if city and z>1 and row>top and row<bottom:
                    shade = 60 if day else 236
                    if (row-top)%4==2 and j%3:
                        shade = 222 if not day else 110
                px[row][j] = shade
            limit[j] = top
        d = d*(1.095-.019*detail)+(4 if g.mode else .6)
    for home in g.homes:
        d,br = course(g.pos,home)
        if d>1500 or (d>8 and cos(br-g.yaw)<.65):
            continue
        mid = int(w/2+f*sin(br-g.yaw)) if d>8 else w//2
        for j in range(max(0,mid-3),min(w,mid+4)):
            for y in range(horizon-2+abs(mid-j),horizon+3):
                px[y][j] = 222 if j==mid else 213
    if kind in ("Rain","Snow"):
        for i in range(w*h//40):
            px[(i*17+int(t*24))%h][(i*37+i//7)%w] = 230 if kind=="Snow" else 153
    return px
