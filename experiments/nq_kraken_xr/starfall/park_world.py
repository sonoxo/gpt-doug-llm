"""Starfall after dark. Coordinates in metres, +y north, z up."""
import math
from collections import deque
from math import atan2, cos, hypot, pi, sin, tau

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

    def radio(self, i):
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
        if key == "m":
            self.map = not self.map
            return
        if key in ("1", "2", "3", "4"):
            self.radio(int(key)-1)
            return
        if key == "r":
            self.__init__()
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


class View:
    """Perspective projection with near clipping and a reciprocal depth buffer."""
    def __init__(self, w, h, camera, t):
        self.w, self.h = w, h
        self.x, self.y, self.z, a, b = camera
        self.ca, self.sa, self.cb, self.sb = cos(a), sin(a), cos(b), sin(b)
        self.f = min(.6*w, h*1.24)
        self.depth = [[0.]*w for _ in range(h)]
        self.pixels = []
        gradient = (17, 18, 19, 55, 56, 98, 134, 168, 209)
        for j in range(h):
            rise = (h*.5-j)/self.f
            up = self.sb+rise*self.cb
            if up >= -.001:
                c = gradient[max(0, 8-int(abs(up)*15))]
                row = [c]*w
                if up>.18:
                    for k in range(w//32):
                        row[(j*71+k*37+int(j*j*1.8)-round(a*self.f)) % w] = 153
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
                        c = 60 if (int(x+40)+int(y+40))%2 else 61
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


def draw(v, g, t):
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
    for x,y in g.path:
        put(x,y,".")
    for i,(x,y) in enumerate(SITES):
        put(x,y,str(i+1))
    put(g.x,g.y,"@")
    return ["".join(row) for row in grid]


def world_frame(g, width, height, t, color=True):
    w = min(155,width-1)
    if w<55 or height<19:
        return ["Resize to 56 x 19 or larger"[:max(w,0)]]
    h = min(38,height-9)
    def ink(c, text):
        return f"{ESC}38;5;{c}m{text}{RESET}" if color else text
    def center(s):
        return s[:w].center(w)
    rows = [ink(87,center(f"STARFALL   /   {g.game.online}/4 ONLINE   +   {len(g.ridden)}/3 RIDES   /   NQ {g.detail}"))]
    cam = g.camera(t)
    if g.map:
        rows.extend(map_rows(g,w,h))
    else:
        v = View(w,2*h,cam,t)
        draw(v,g,t)
        for y in range(0,2*h,2):
            parts, last = [], None
            for a,b in zip(v.pixels[y],v.pixels[y+1]):
                if color and last!=(a,b):
                    parts.append(f"{ESC}38;5;{a};48;5;{b}m")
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
    rows += [ink(222, center(target+"   /   "+action)),center(g.message)]
    if g.map:
        rows += [center("NORTH UP   @ player/gate   * tree   . route"),
                 center("1 Pip   2 Vega   3 Sol   4 Echo"),
                 center("5 Wheel   6 Carousel   7 Comet Express")]
    else:
        phase = int((t-g.game.sent)*4)
        rows.append("".join(ink(ACCENT[i] if i==phase or i==g.game.inspect else 110,
                               (str(i+1)+" "+agent).center(w//4)) for i,agent in enumerate(AGENTS)))
        j = g.game.inspect
        rows += [ink(ACCENT[j],center(AGENTS[j]+" / "+g.game.trace[j])),
                 center("1 scan    2 face goal    3 review    4 report")]
    rows += [ink(153,center("WASD walk   JL turn   IK tilt   M map   Tab goal")),
             ink(153,center("F use   QE pulse   N guide   R reset   X exit"))]
    return rows


if __name__ == "__main__":
    run(World, world_frame)
