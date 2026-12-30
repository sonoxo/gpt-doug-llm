"""Starfall after dark. Coordinates in metres, +y north, z up."""
import fcntl
import math
import os
from collections import deque
from functools import lru_cache
from math import atan2, cos, hypot, pi, sin, tau
from pathlib import Path

from park_globe import Globe
from park_city import SHIFT, City
from park_life import GUESTS, JOBS, PEOPLE, Guest, Radio, fit, restore, store_progress
from terminal_park import ACCENT, AGENTS, BOTS, ESC, RESET, Park, run

NAMES = BOTS + ("SKY WHEEL", "CAROUSEL", "COMET EXPRESS")
SITES = ((0, 0), (-16, 6), (16, 6), (0, 24), (-20, 20), (20, 20), (0, -14))
TREES = [(s*x, y) for s in (-1, 1) for x, y in
         [(8, -6), (13, -9), (22, -6), (24, 3), (8, 12), (11, 24),
          (28, 25), (26, 29), (17, 32), (11, 32), (27, -12)]]
BLOCKS = [(x, y, 1.15) for x, y in TREES+list(SITES[:4])]
BLOCKS += [(-20, 22, 2), (20, 24, 4), (0, 32, 5)]
DIALOG = ("My lens needs three flashes. Try Q E E.",
          "I keep the west lights on. Tune my relay.",
          "The carousel lost its beat. Can you sync it?",
          "My beacon calls the fireworks. Send the last pattern.")
DIRS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def free(x, y):
    return (-33 <= x <= 33 and -20 <= y <= 36 and
            all((x-u)**2+(y-v)**2 >= r*r for u, v, r in BLOCKS))


def route(x, y, goal):
    """Find a walkable approach on the metre grid, stopping short of the prop."""
    start = min(((i, j) for i in (math.floor(x), math.ceil(x))
                 for j in (math.floor(y), math.ceil(y)) if free(i, j)),
                key=lambda p: hypot(x-p[0], y-p[1]), default=None)
    if start is None:
        return []
    prev = {start: None}
    queue = deque([start])
    while queue:
        p = queue.popleft()
        if math.dist(p, goal) <= 2.6:
            path = []
            while p is not None:
                path.append(p)
                p = prev[p]
            return path[::-1]
        for dx, dy in DIRS:
            q = p[0]+dx, p[1]+dy
            if q not in prev and free(*q):
                prev[q] = p
                queue.append(q)
    return []


def coaster(a):
    return 27*sin(a), 6-20*cos(a), 2+6*(1-cos(3*a))+3*sin(a)**2


class World:
    def __init__(self):
        self.game = Park()
        self.globe = Globe()
        self.x, self.y = 0., -9.
        self.yaw = self.boarded = 0.
        self.pitch = .16
        self.goal = self.retries = 0
        self.ride = self.talk = None
        self.ridden = set()
        self.path = []
        self.message = "Walk north to Pip or press N for guided walking."
        self.map = False
        self.detail = 2
        self.samples = []
        self.clock = self.save_elapsed = 0.
        self.radio = Radio()
        self.city = City()
        self.guests = [Guest(i) for i in range(len(GUESTS))]
        self.save_path = self.lock = None
        self.save_status = "DEMO"
        self.confirm = 0.

    def begin(self):
        path = Path.home()/".local"/"share"/"starfall-park"/("infinity.json" if self.city.unlimited else "world.json")
        try:
            path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            self.lock = path.with_suffix(".lock").open("a")
            fcntl.flock(self.lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            restore(self,path,free)
            if self.globe.atlas:
                self.globe.active = True
                self.globe.mode = min(1,self.globe.mode)
                if os.getenv("STARFALL_MAPS","1")=="1":
                    self.globe.atlas.load(self.globe.pos)
            self.save_path = path
            self.save_status = "AUTO"
        except (OSError,KeyError,TypeError,ValueError,OverflowError,RecursionError):
            self.save_status = "NO SAVE"
            self.message = "Save busy or invalid. Original file preserved."

    def checkpoint(self):
        if self.save_path:
            try:
                store_progress(self,self.save_path)
                self.save_status = "SAVED"
                self.save_elapsed = 0.
            except OSError:
                self.save_status = "SAVE FAILED"

    def end(self):
        self.checkpoint()
        if self.lock:
            self.lock.close()

    def closest_guest(self):
        return min(self.guests,key=lambda n:hypot(n.x-self.x,n.y-self.y))

    def open_radio(self):
        if self.globe.active:
            self.radio.target = AGENTS[self.globe.jobs%4]
            return
        guest = self.closest_guest()
        if self.talk is not None:
            self.radio.target = BOTS[self.talk]
        elif self.ride is None and hypot(guest.x-self.x,guest.y-self.y)<3:
            self.radio.target = guest.name
        else:
            self.radio.target = AGENTS[self.game.inspect]

    def chat_key(self, key):
        name = self.radio.target
        context = (f"Park stops: {', '.join(NAMES)}. Player destination: {NAMES[self.goal]}. "
                   f"Repairs: {self.game.online}/4. Rides tried: {len(self.ridden)}/3. "
                   "Use Tab to select a destination, N for guidance, F to interact.")
        fallback = JOBS[PEOPLE.index(name)]+". "+context
        if name in GUESTS:
            n = self.guests[GUESTS.index(name)]
            fallback = f"I am heading to {NAMES[n.goal]}. I've visited {n.visits} stops."
            context += " "+fallback
        elif name in BOTS:
            i = BOTS.index(name)
            fallback = DIALOG[i] if self.game.steps[i]<i+3 else "My relay is online!"
            context += " "+fallback
        if name in AGENTS:
            fallback = self.message if self.message.startswith(name) else fallback
        if self.globe.active:
            context = fallback = self.globe.brief()
            atlas = self.globe.atlas
            if atlas and self.globe.mode!=2 and atlas.district(self.globe.pos):
                import earth_life
                row = earth_life.update(self.globe.settlements,atlas.center,self.city.state["tick"])
                if row:
                    local = (f"{atlas.name} has {row[1]} simulated residents, {row[4]} farm workers, "
                             f"{row[2]} portions and {row[3]}% approval. E on foot makes a delivery. ")
                    context = fallback = local+context
        i = PEOPLE.index(name)
        if key in ("\r","\n") and self.radio.input.strip() and not self.radio.pending:
            command = self.radio.input.strip()
            person = self.city.people[i]
            if command.startswith("/remember ") or command in ("/forget","/memory"):
                if command.startswith("/remember "):
                    note = " ".join(command[10:].split())[:120].strip()
                    if note:
                        person["notes"].append(note)
                        del person["notes"][:-3]
                if command=="/forget":
                    person["notes"].clear()
                    self.radio.log[name].clear()
                log = self.radio.log[name]
                log.append(("memory"," | ".join(person["notes"]) or "No notes."))
                del log[:-8]
                self.radio.input = ""
                self.checkpoint()
                return
            person["player"] += 1
            self.city.remember(i,"Spoke to the player on the radio.")
            context += " "+self.city.context(i,private=True)
            fallback += " "+self.city.context(i,private=True)
        self.radio.key(key,context,fallback)


    def budget(self, seconds):
        # Bounded feedback affects ornamental geometry only.
        self.samples.append(seconds)
        if len(self.samples) == 16:
            avg = sum(self.samples)/16
            self.detail = max(0, min(2, self.detail+(avg < .022)-(avg > .052)))
            self.samples.clear()

    def distance(self, i):
        return math.dist((self.x, self.y), SITES[i])

    def nearest(self):
        return min(range(7), key=self.distance)

    def face(self, i):
        x, y = SITES[i]
        self.yaw = atan2(x-self.x, y-self.y)
        self.pitch = 0

    def walk(self, dx, dy):
        for _ in range(4):
            if not free(self.x+dx/4, self.y+dy/4):
                self.message = "Path blocked. Strafe around it."
                return False
            self.x += dx/4
            self.y += dy/4
        return True

    def guide(self):
        self.path = route(self.x, self.y, SITES[self.goal])
        self.message = "DOUG / Walking to "+NAMES[self.goal] if self.path else "No route."

    def advance(self, dt):
        self.clock += dt
        self.save_elapsed += dt
        if self.save_elapsed>=15:
            self.save_elapsed = 0.
            self.checkpoint()
        self.radio.poll()
        self.city.advance(self)
        for guest in self.guests:
            guest.tick(min(dt,.2),self,route,SITES)
        if self.radio.target or self.city.visible:
            return
        if self.globe.active:
            self.globe.advance(dt)
            return
        if not self.path:
            return
        u, v = self.path[0]
        dx, dy = u-self.x, v-self.y
        d = hypot(dx, dy)
        if d:
            self.yaw = atan2(dx, dy)
            f = min(1, 5*min(dt, .15)/d)
            if not self.walk(dx*f, dy*f):
                self.path.clear()
                return
        if hypot(u-self.x, v-self.y)<.001:
            self.path.pop(0)
        if not self.path:
            self.face(self.goal)
            self.message = "Arrived at "+NAMES[self.goal]+". Press F."

    def call_agent(self, i):
        self.game.inspect = i
        if i == 0:
            near = self.nearest()
            self.message = f"SKYDIVE / Nearest {NAMES[near]} at {self.distance(near):.1f}m"
        elif i == 1:
            self.message = "DOUG / Route selected. N to walk."
            if self.talk is None and self.ride is None:
                self.face(self.goal)
            else:
                self.message = "DOUG / F to return to the park, then N to walk."
        elif i == 2:
            self.message = "CHAOS / "+self.game.trace[2]+f"   Retries {self.retries}"
        else:
            self.message = f"HIVE / {self.game.online}/4 repairs   {len(self.ridden)}/3 rides"

    def key(self, key, now):
        if key=="v":
            self.city.visible = not self.city.visible
            self.confirm = 0.
            return
        if self.city.visible and key!="p":
            self.city.action(key,self)
            return
        if key == "c":
            self.open_radio()
            return
        if key == "p":
            self.checkpoint()
            self.globe.note = self.save_status
            self.message = self.save_status
            return
        if self.globe.active:
            self.globe.key(key,self)
            return
        if key=="g":
            if self.ride is not None or self.talk is not None:
                self.message = "F to leave first, then G for Earth."
                return
            self.path.clear()
            self.map = False
            self.confirm = 0.
            self.globe.active = True
            return
        if key != "r":
            self.confirm = 0.
        if key == "m":
            self.map = not self.map
            return
        if key in ("1", "2", "3", "4"):
            self.call_agent(int(key)-1)
            self.radio.target = AGENTS[self.game.inspect]
            return
        if key == "r":
            if self.confirm<=now:
                self.confirm = now+3
                self.message = "Press R again within 3 seconds to clear progress."
                return
            lock, path, status = self.lock, self.save_path, self.save_status
            self.__init__()
            self.lock, self.save_path, self.save_status = lock, path, status
            self.checkpoint()
            return
        if key in ("j", "l", "i", "k"):
            self.yaw += .18*((key == "l")-(key == "j"))
            self.pitch = max(-1.1, min(1.1, self.pitch+.12*((key == "i")-(key == "k"))))
            self.path.clear()
            return
        if key == "f":
            self.map = False
            self.path.clear()
            if self.ride is not None or self.talk is not None:
                self.ride = self.talk = None
                self.face(self.goal)
                self.message = "Back on the promenade. Tab selects a destination."
                return
            i = self.nearest()
            if self.distance(i)>3.3:
                self.message = "Move within 3.3m or press N for a guided walk."
                return
            self.goal = i
            self.face(i)
            if i<4:
                self.talk = self.game.station = i
                self.message = DIALOG[i] if self.game.pattern else BOTS[i]+" / Thanks! Relay online."
            else:
                self.ride = i
                self.ridden.add(i)
                self.checkpoint()
                self.boarded = now
                self.yaw = self.pitch = 0.
                self.message = NAMES[i]+" / J L look around   I K tilt   F return to gate"
            return
        if self.talk is not None:
            if key in ("q", "e") and self.game.pattern:
                self.retries += key.upper() != self.game.pattern[0]
                self.game.key(key, now)
                self.message = self.game.message if self.game.pattern or self.game.online==4 else "Relay online! F to leave."
                self.game.trace[3] = self.message
                self.checkpoint()
            return
        if self.ride is not None:
            return
        if key in ("\t", "t"):
            self.path.clear()
            self.goal = (self.goal+1) % 7
            self.face(self.goal)
            self.message = "Selected "+NAMES[self.goal]+". N to follow DOUG."
        elif key == "n":
            if self.path:
                self.path.clear()
                self.message = "Guide paused."
            else:
                self.guide()
        elif key in ("w", "a", "s", "d"):
            self.path.clear()
            a = self.yaw+{"w": 0, "a": -pi/2, "s": pi, "d": pi/2}[key]
            if self.walk(.8*sin(a), .8*cos(a)):
                self.message = "F to interact within 3.3m."

    def camera(self, t):
        dt = t-self.boarded
        if self.ride == 4:
            a = dt*.38
            return (-20+8*sin(a), 20, 10-8*cos(a), pi-.65+self.yaw, self.pitch-.55*(1-cos(a))/2)
        if self.ride == 5:
            a = dt*.85
            return (20+3*sin(a), 24-3*cos(a), 1.8+.35*sin(3*a), pi-a+self.yaw, self.pitch)
        if self.ride == 6:
            a = dt*.32
            x, y, z = coaster(a)
            dx, dy, dz = coaster(a+.04)
            return x, y, z+1.3, atan2(dx-x, dy-y)+self.yaw, atan2(dz-z, hypot(dx-x, dy-y))+self.pitch
        return self.x, self.y, 1.65, self.yaw, self.pitch


TRUE = os.getenv("COLORTERM","").lower() in ("truecolor","24bit")
PALETTE = {
    17:"090d26",18:"171743",19:"24245e",55:"3f317a",56:"594395",98:"965494",
    134:"ce658e",168:"ff8f80",209:"ffbb89",22:"102832",23:"173544",24:"15234a",
    60:"303553",61:"454469",63:"6377cb",87:"69efff",220:"ffb947",222:"ffdc99",
    230:"fff1cc",197:"dd406e",213:"ff8bbf",29:"206465",35:"399580",236:"15182b",
    237:"20223d",238:"272b4a",239:"383959",240:"50465e",95:"7f5162",137:"b47661",
    131:"bc655b",180:"ee9d62",224:"ffdbb1",54:"2f2351",110:"60abe4",
}


@lru_cache(maxsize=4096)
def paint(a,b):
    def code(n):
        if TRUE and n in PALETTE:
            return "2;"+";".join(map(str,bytes.fromhex(PALETTE[n])))
        return "5;"+str(n)
    return f"{ESC}38;{code(a)};48;{code(b)}m"


class View:
    """Perspective projection with near clipping and a reciprocal depth buffer."""
    def __init__(self, w, h, camera, t, clock=0):
        self.w, self.h = w, h
        self.x, self.y, self.z, a, b = camera
        self.ca, self.sa, self.cb, self.sb = cos(a), sin(a), cos(b), sin(b)
        self.f = min(.6*w, h*1.24)
        self.depth = [[0.]*w for _ in range(h)]
        self.pixels = []
        gradient = (17, 18, 19, 55, 56, 98, 134, 168, 209)
        night = clock%180>100
        if night:
            gradient = (16, 17, 17, 18, 18, 19, 55, 56, 98)
        az = [a+math.atan((i-w*.5)/self.f) for i in range(w)]
        hills = [.066+.042*sin(u*13)+.01*sin(u*43) for u in az]
        moon = [((u-.43+pi)%tau-pi)**2 for u in az]
        for j in range(h):
            rise = (h*.5-j)/self.f
            up = self.sb+rise*self.cb
            if up >= -.001:
                c = gradient[max(0, 8-int(abs(up)*15))]
                row = []
                for i in range(w):
                    r2 = moon[i]+(up-.365)**2
                    if up<hills[i]:
                        row.append(54 if up>hills[i]*.68 else 17)
                    elif r2<.0048:
                        row.append(230)
                    elif r2<.013:
                        row.append(134 if not night else 63)
                    else:
                        row.append(c)
                if up>.18:
                    for k in range(w//32):
                        i = (j*71+k*37+int(j*j*1.8)-round(a*self.f)) % w
                        if row[i]==c:
                            row[i] = 153
            else:
                d = -self.z/up
                along = (self.cb-rise*self.sb)*d
                step = d/self.f
                x = self.x+along*self.sa-w*.5*step*self.ca
                y = self.y+along*self.ca+w*.5*step*self.sa
                row = []
                for _ in range(w):
                    u, v = abs(x), abs(y-8)
                    if u>34 or v>29:
                        c = 24 if sin(x+y*5+t*2)>.7 else 17
                    elif u<3 or abs(v-12)<2 or abs(u-18)<2:
                        c = 237 if (int((x+40)*2)+int(y+40))%2 else 238
                        if u<3:
                            glow = (u-3)**2+((y+2)%6-3)**2
                            if glow<6:
                                c = (180,137,95,240,239,239)[int(glow)]
                            if abs(u-1.9)<.18 and sin(y*9+t)>.2:
                                c = 137
                        if 2.8<u<3 or 1.8<abs(v-12)<2:
                            c = 222
                    else:
                        c = 23 if (int(x+40)//3+int(y+40)//3)%2 else 22
                    row.append(c)
                    x += step*self.ca
                    y -= step*self.sa
            self.pixels.append(row)

    def local(self, p):
        x, y, z = p[0]-self.x, p[1]-self.y, p[2]-self.z
        v = x*self.sa+y*self.ca
        return x*self.ca-y*self.sa, z*self.cb-v*self.sb, v*self.cb+z*self.sb

    def project(self, x, y, z):
        return self.w*.5+x*self.f/z, self.h*.5-y*self.f/z, 1/z

    def point(self, x, y, depth, c):
        if 0 <= x < self.w and 0 <= y < self.h and self.depth[y][x] <= depth:
            self.depth[y][x] = depth
            self.pixels[y][x] = c

    def line(self, p, q, c):
        a, b = self.local(p), self.local(q)
        if a[2]>b[2]:
            a, b = b, a
        if b[2]<.25:
            return
        if a[2]<.25:
            f = (.25-a[2])/(b[2]-a[2])
            a = tuple(x+(y-x)*f for x,y in zip(a,b))
        x, y, z = self.project(*a)
        u, v, d = self.project(*b)
        if max(x,u)<0 or max(y,v)<0 or min(x,u)>=self.w or min(y,v)>=self.h:
            return
        n = max(1, math.ceil(max(abs(x-u), abs(y-v))))
        for j in range(n+1):
            f = j/n
            self.point(round(x+(u-x)*f), round(y+(v-y)*f), z+(d-z)*f, c)

    def ball(self, p, r, c, shade=None):
        a, b, d = self.local(p)
        if d<.15:
            return
        x, y, z = self.project(a,b,d)
        radius = max(.6,r*self.f*z)
        if x+radius<0 or x-radius>=self.w or y+radius<0 or y-radius>=self.h:
            return
        if radius<1:
            self.point(round(x), round(y), z, c)
            return
        for j in range(max(0, math.ceil(y-radius)), min(self.h, int(y+radius)+1)):
            half = math.sqrt(max(0,radius**2-(j-y)**2))
            for i in range(max(0, math.ceil(x-half)), min(self.w, int(x+half)+1)):
                dz = math.sqrt(max(0,half**2-(i-x)**2))/self.f*d
                self.point(i,j,1/max(.05,d-dz),shade if shade and i-x+j-y>radius*.3 else c)


def boulevard(v,g,t):
    ball, line = v.ball, v.line
    for s in (-1,1):
        for y in range(-5,29,6):
            x = s*3.15
            line((x,y,0),(x,y,3.1),17)
            ball((x,y,.24),.25,60)
            ball((x,y,3.0),.29,180)
            ball((x-s*.11,y-.12,3.01),.215,230)
            ball((x,y,3.35),.12,220)
            line((x,y,3.34),(x,y,3.54),17)
            if g.detail and y<25:
                for i in range(1,8):
                    ball((x,y+i*.75,3-.56*sin(i*pi/8)),.075,222 if i%2 else 213)
        for i in range(9):
            x, y = s*(6.5+i*2.9), 30+3*sin(i*23)
            h = 4+3*cos(i*3.3)
            for j in range(-3,4):
                line((x+j*.4,y,0),(x+j*.4,y,h),24 if j<1 else 17)
            line((x-1.2,y,h),(x+1.2,y,h),87 if i%2 else 213)
            for j in range(1,int(h)):
                ball((x,y-.35,j),.24,222)
    for i,n in enumerate(g.guests):
        x,y = n.x,n.y
        if hypot(v.x-x,v.y-y)<.72:
            continue
        step = .26*sin(n.stride) if n.path else 0.
        z = 1.01+abs(step)*.35
        coat = (213,87,215,120,110,177)[i%6]
        for s in (-1,1):
            line((x+s*.11,y,z-.12),(x+s*.17,y+s*step,.07),17)
            line((x+s*.21,y,z+.25),(x+s*.31,y-s*step,z-.18),coat)
        ball((x,y,z),.35,coat,60)
        ball((x,y,z+.51),.26,(224,180,137)[i%3],95)
        ball((x,y,z+.69),.23,17)
        if n.name==g.radio.target:
            ball((x,y,2.2),.1,87)
    # A choreographed lantern flight every minute over the observatory.
    phase = g.clock%60
    if phase>41:
        for i in range(28):
            a = tau*i/28+t*.27
            r = 6+2*cos(5*a+t)
            ball((r*sin(a),26,18+r*cos(a)),.23,ACCENT[i%4])


def draw(v, g, t):
    boulevard(v,g,t)
    line, ball = v.line, v.ball
    for x,y in TREES:
        line((x,y,0), (x,y,3), 94)
        ball((x,y,3),1.5,29,22)
        if g.detail:
            ball((x,y,4.5),1,35,23)
    for i in range(-3,4):
        x, y, h = i*2, 33-abs(i)*.5, 14-abs(i)*2.5
        for j in range(-3,4):
            u = x+j*.32
            line((u,y,0),(u,y,h), 60 if j<0 else 24)
            line((u,y,h),(u,y,h+3-abs(j)), 99)
        for z in range(2,int(h),2):
            ball((x,y-.25,z),.32,222)
        ball((x,y,h+3),.4,220)
    # Wheel cabins follow the same angle as the seated camera.
    for sign in (-1,1):
        line((-20+sign*4,22,0),(-20,22,10),110)
    a = (t-g.boarded if g.ride==4 else t)*.38
    for i in range(16):
        b = a+i*tau/16
        x,z = -20+8*sin(b),10-8*cos(b)
        line((x,22,z),(-20,22,10),63)
        line((x,22,z),(-20+8*sin(b+tau/16),22,10-8*cos(b+tau/16)),87)
        if not (g.ride==4 and i==0):
            ball((x,21,z-.5),.78,213 if i%2 else 220,161)
    # Carousel.
    line((20,24,0),(20,24,8),220)
    for i in range(24):
        b = (t-g.boarded if g.ride==5 else t)*.85+i*tau/24
        p = 20+4*sin(b),24-4*cos(b),5
        line((20,24,8),p, 197 if i%2 else 222)
        if i%3 == 0 and not (g.ride==5 and i==0):
            x,y = 20+3*sin(b),24-3*cos(b)
            line((x,y,0),(x,y,5.5),221)
            ball((x,y,1.2+.35*sin(b*3)),.6,87,31)
    n = 96
    for j in range(n):
        p = coaster(j*tau/n)
        line(p,coaster((j+1)*tau/n),215 if j%2 else 222)
        if j%6==0:
            line((p[0],p[1],0), p, 60)
    if g.ride!=6:
        ball(coaster(t*.32),.8,203)
    for i,(x,y) in enumerate(SITES):
        if i<4:
            z = 1.65+.12*sin(2*t+i)
            ball((x,y,z-.75),.48,ACCENT[i],24)
            ball((x,y,z),.58,255,146)
            a = atan2(v.x-x,v.y-y)
            ball((x+.28*sin(a),y+.28*cos(a),z),.43,17)
            for s in (-1,1):
                ball((x+.68*sin(a+s*.27),y+.68*cos(a+s*.27),z),.09,ACCENT[i])
                ball((x+.69*sin(a+s*pi/2),y+.69*cos(a+s*pi/2),z-.55),.15,222)
            if g.game.steps[i]==i+3:
                ball((x,y,z+.85),.19,120)
        if i==g.goal and g.ride is None:
            z = 3+.16*sin(t*3)
            for s in (-1,1):
                line((x,y,z),(x+s*.32,y,z+.42),220)
            for j in range(16):
                ball((x+1.7*cos(j*tau/16),y+1.7*sin(j*tau/16),.1),.09,220)
    for j in range(g.game.online):
        f = (t*.53+j*.31)%1
        for k in range(12+6*g.detail):
            a = k*tau/(12+6*g.detail)
            ball((-15+10*j+6*f*sin(a),29,19+6*f*cos(a)-4*f*f),.22,ACCENT[j])


def map_rows(g, w, h):
    grid = [[" "]*w for _ in range(h)]
    def put(x, y, char):
        grid[round((36-y)*(h-1)/56)][round((x+33)*(w-1)/66)] = char
    for x,y in TREES:
        put(x,y,"*")
    for guest in g.guests:
        put(guest.x,guest.y,"+")
    for x,y in g.path:
        put(x,y,".")
    for i,(x,y) in enumerate(SITES):
        put(x,y,str(i+1))
    put(g.x,g.y,"@")
    return ["".join(row) for row in grid]


def world_frame(g, width, height, t, color=True):
    w = min(230,width-1)
    if w<55 or height<19:
        return ["Resize to 56 x 19 or larger"[:max(w,0)]]
    h = min(72,height-9)
    def ink(c, text):
        return f"{ESC}38;5;{c}m{text}{RESET}" if color else text
    def center(s):
        return s[:w].center(w)
    rows = [ink(87,center(f"STARFALL   /   {g.game.online}/4 ONLINE   +   {len(g.ridden)}/3 RIDES   /   NQ {g.detail}   {g.save_status}"))]
    if w>=85:
        sky = "NIGHT" if g.clock%180>100 else "SUNSET"
        event = "LANTERN SHOW" if g.clock%60>41 else "12 VISITORS"
        rows[0] = ink(87,center(f"STARFALL  /  {sky}  /  {event}   +   {g.game.online}/4 ONLINE   {len(g.ridden)}/3 RIDES   NQ {g.detail}   {g.save_status}"))
    cam = g.camera(t)
    if g.city.visible:
        rows = [ink(222 if i in (0,2,4) else 87 if i==1 else 230, line)
                for i,line in enumerate(g.city.panel(w,height))]
        if g.radio.target:
            rows = rows[:3]+[ink(87,fit(line,w)) for line in g.radio.panel(w,min(13,h))]
        return rows
    if g.globe.active and not g.radio.target:
        return g.globe.render(g,w,h,t,paint,ink,color)
    if g.map:
        rows.extend(map_rows(g,w,h))
    else:
        v = View(w,2*h,cam,t,g.clock)
        draw(v,g,t)
        for y in range(0,2*h,2):
            parts, last = [], None
            for a,b in zip(v.pixels[y],v.pixels[y+1]):
                if color and last!=(a,b):
                    parts.append(paint(a,b))
                    last = a,b
                parts.append("▀" if color else " .:+#@"[min(5,max(a,b)//43)])
            rows.append("".join(parts)+(RESET if color else ""))
    x,y = SITES[g.goal]
    bearing = (math.degrees(atan2(x-g.x,y-g.y)-g.yaw)+180)%360-180
    steer = "ahead" if abs(bearing)<7 else f"{abs(bearing):.0f} deg "+("right" if bearing>0 else "left")
    target = f"{g.goal+1} {NAMES[g.goal]}   {g.distance(g.goal):.1f}m   {steer}"
    action = "F  "+NAMES[g.nearest()] if g.distance(g.nearest())<=3.3 else "N guide"
    if g.ride is not None:
        target = f"{NAMES[g.ride]}   Height {cam[2]:.1f}m"
        action = "F return"
    if g.talk is not None:
        target = BOTS[g.talk]+"   "+("  ".join(g.game.pattern) or "ONLINE")
        action = "F leave"
    guest = g.closest_guest()
    if g.talk is None and g.ride is None and hypot(guest.x-g.x,guest.y-g.y)<3:
        action += "   C "+guest.name
    rows += [ink(222, center(target+"   /   "+action)),center(g.message)]
    if g.map:
        rows += [center("NORTH UP   @ gate/player   + guest   * tree   . route"),
                 center("1 Pip   2 Vega   3 Sol   4 Echo"),
                 center("5 Wheel   6 Carousel   7 Comet Express")]
    else:
        phase = int((t-g.game.sent)*4)
        rows.append("".join(ink(ACCENT[i] if i==phase or i==g.game.inspect else 110,
                               (str(i+1)+" "+agent).center(w//4)) for i,agent in enumerate(AGENTS)))
        j = g.game.inspect
        rows += [ink(ACCENT[j],center(AGENTS[j]+" / "+g.game.trace[j])),
                 center("G EARTH   V CITY   1-4 radio   C talk   P save")]
    rows += [ink(153,center("WASD walk   JL turn   IK tilt   M map   Tab goal")),
             ink(153,center("F use   QE pulse   N guide   R twice reset   X exit"))]
    if g.city.state["feed"] and not g.map and not g.radio.target and g.clock%SHIFT<7:
        rows[-4] = ink(222,fit("Town / "+g.city.state["feed"][int(g.clock%SHIFT>=3.5)-2],w))
    if g.radio.target:
        panel = g.radio.panel(w,min(13,h))
        rows[-len(panel):] = [ink(87 if i==0 else 230,fit(line,w)) for i,line in enumerate(panel)]
    return rows


if __name__ == "__main__":
    run(World, world_frame)
