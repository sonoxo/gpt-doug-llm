"""Starfall Park • offline ANSI edition for macOS and POSIX terminals."""
import argparse
import codecs
import os
import select
import shutil
import signal
import sys
import termios
import time
import tty
from math import ceil, cos, sin, tau

BOTS = ("PIP", "VEGA", "SOL", "ECHO")
AGENTS = ("SKYDIVE", "DOUG", "CHAOS", "HIVE")
ROLES = ("Capture Q or E", "Route to station", "Check pattern", "Relay repair")
ACCENT = (87, 221, 213, 120)
ESC = "\033["
RESET = ESC + "0m"


class Park:
    def __init__(self):
        self.station = self.inspect = 0
        self.steps = [0] * 4
        self.sent = -10.
        self.trace = ["Awaiting pulse"] * 4
        self.message = "Follow the pattern with Q and E"

    @property
    def online(self):
        return sum(n == i + 3 for i, n in enumerate(self.steps))

    @property
    def pattern(self):
        i = self.station
        return "".join("QE"[(i+j+j//2) % 2] for j in range(self.steps[i], i+3))

    def key(self, key, now):
        i = self.station
        if key == "r":
            self.__init__()
        elif key in "1234":
            self.inspect = int(key)-1
        elif key in ("a", "d", "\t"):
            if self.pattern:
                self.steps[i] = 0
            self.station = (i + (-1 if key == "a" else 1)) % 4
            self.sent = -10.
            self.trace = ["Awaiting pulse"] * 4
            self.message = "Match the pattern" if self.pattern else "Already repaired"
        elif key in ("q", "e") and self.pattern:
            expected = self.pattern[0]
            ok = key.upper() == expected
            self.steps[i] = self.steps[i]+1 if ok else 0
            self.sent = now
            self.message = ("Pattern reset" if not ok else
                            "Accepted" if self.pattern else "Online! D for next")
            self.trace = [key.upper()+" received", BOTS[i]+" selected",
                          "Match" if ok else "Expected "+expected, self.message]
            if self.online == 4:
                self.message = "KRAKEN RELEASED  /  All four robots online"


def skyline(w, h, t, game):
    """Two vertical pixels per cell. All artwork uses the same scene clock."""
    shore = int(h*.81)
    sky = (17, 17, 18, 18, 19, 55, 56, 98, 134, 168, 209, 216)
    pixels = [[sky[min(11, y*12//shore)]]*w for y in range(h)]

    def dot(x, y, c):
        x, y = round(x), round(y)
        if 0 <= x < w and 0 <= y < h:
            pixels[y][x] = c

    def line(x, y, u, v, color):
        n = max(1, ceil(max(abs(u-x), abs(v-y))))
        for j in range(n+1):
            dot(x+(u-x)*j/n, y+(v-y)*j/n, color)

    for k in range(w//2):
        dot((k*31+k*k*17+11) % w, (k*k*13+3*k+2) % max(2, shore//2),
            231 if sin(k+t*2)>.9 else 104)
    r = max(2, min(w//16, h//9))
    for y in range(-r, r+1):
        for x in range(-r, r+1):
            if x*x+y*y <= r*r:
                dot(w*.69+x, h*.25+y, 230)
    for x in range(w):
        roof = shore-2-(x//4*17 % 7)*h//52
        line(x, roof, x, shore, 60)
        if x%4 == 1:
            dot(x, roof+1, 222)
    # Observatory with stepped towers, inset windows and a clock.
    cx = w//2
    unit = max(2, min(w//21, h//6))
    for i in (-2, 2, -1, 1, 0):
        x = cx+i*(unit+1)
        top = shore-round(h*(.53-.12*abs(i)))
        half = unit//2
        for dx in range(-half, half+1):
            line(x+dx, top, x+dx, shore, 24 if dx<0 else 17)
            line(x+dx, top-unit+abs(dx)*2, x+dx, top, 61 if dx<0 else 54)
            if dx%2 == 0:
                for y in range(top+2, shore-1, 3):
                    dot(x+dx, y, 222 if (y+i)%4 else 215)
        line(x-half-1, top, x+half+1, top, 215)
        dot(x, top-unit-1, 230)
    line(cx, shore-2, cx, shore, 87)
    # Ferris wheel and gondolas.
    radius = max(3, min(w*.135, h*.29))
    x, y = w*.18, shore-radius-1
    for sign in (-1, 1):
        line(x, y, x+sign*radius*.55, shore, 17)
    for j in range(12):
        a = t*.31+j*tau/12
        u, v = x+radius*cos(a), y+radius*sin(a)
        line(x, y, u, v, 63)
        line(u, v, x+radius*cos(a+tau/12), y+radius*sin(a+tau/12), 87)
        dot(u, v+1, 220 if j%2 else 213)
    dot(x, y, 231)
    # Carousel and animated platform lights.
    x, r = int(w*.84), max(3, min(w//9, h//4))
    for dx in range(-r, r+1):
        line(x+dx, shore-r*1.65+abs(dx)*.65, x+dx, shore-r, 197 if (dx+int(t*3))%4<2 else 215)
    for j in range(7):
        u = x+(r-1)*cos(t+j*tau/7)
        line(u, shore-r, u, shore, 17)
        dot(u, shore-2+sin(t*3+j), 230)
    for u in range(w):
        dot(u, shore, 222 if u%4 == 0 else 17)
    for j in range(game.online):
        f = (t*.64+j*.27) % 1
        for k in range(18):
            a = k*tau/18
            d = h*.21*(1-(1-f)**3)
            if f<.8:
                dot(w*(.11+.255*j)+d*cos(a), h*(.18+.12*(j%2))+d*sin(a)+f*f*h*.13,
                    231 if f<.15 else ACCENT[j])
    for v in range(shore+1, h):
        for u in range(w):
            color = pixels[shore-(v-shore)*2][(u+round(1.5*sin(v*5+t*3+u*.14))) % w]
            pixels[v][u] = (color if color in (222, 215, 230, 87, 213) else 24) if (u+v*7+int(t*4))%5<3 else 17
    return pixels


def frame(game, width, height, t, color=True):
    w = min(160, width-1)
    if w<55 or height<19:
        return ["Resize to 56 x 19 or larger"[:max(0,w)], "X exits"[:max(0,w)]][:max(1,height)]
    def ink(c, s):
        return f"{ESC}38;5;{c}m{s}{RESET}" if color else s
    def split(a, b):
        return a+" "*(w-len(a)-len(b))+b
    rows = [ink(87, split(" STARFALL PARK  /  GPT-DOUG", f"NQ   {game.online}/4 ONLINE "))]
    h = 2*min(32, height-11)
    image = skyline(w, h, t, game)
    for y in range(0, h, 2):
        last, parts = None, []
        for a,b in zip(image[y],image[y+1]):
            if color and (a,b)!=last:
                parts.append(f"{ESC}38;5;{a};48;5;{b}m")
                last = a,b
            parts.append("▀" if color else " .:+#@"[min(5,a//43)])
        rows.append("".join(parts)+(RESET if color else ""))
    cells = []
    for i,name in enumerate(BOTS):
        state = "OK" if game.steps[i]==3+i else f"{game.steps[i]}/{3+i}"
        cells.append(ink(ACCENT[i] if i==game.station else 110, (("› " if game.station==i else "  ")+name+" "+state).center(w//4)))
    rows += ["".join(cells), "", ink(230, ("  ".join(game.pattern) or "ONLINE").center(w)),
             ink(222,game.message.center(w)), ""]
    phase = int((t-game.sent)*4)
    rows.append("".join(ink(ACCENT[i] if i==phase or i==game.inspect else 110,
                            (("◆ " if i==phase else "  ")+name).center(w//4))
                        for i,name in enumerate(AGENTS)))
    i = game.inspect
    rows += [ink(ACCENT[i],f"{i+1}  {ROLES[i]}   /   {game.trace[i]}".center(w)),
             "", ink(152,"Q/E pulse   A/D move   1–4 inspect   R reset   X exit".center(w))]
    return rows


def run(factory=Park, render=frame):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", action="store_true")
    args = parser.parse_args()
    game = factory()
    color = "NO_COLOR" not in os.environ and os.getenv("TERM")!="dumb"
    if args.snapshot or not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("\n".join(render(game,*shutil.get_terminal_size(),0,color and sys.stdout.isatty())))
        return
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    start = time.monotonic()
    def stop(*_):
        raise SystemExit
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        decoder = codecs.getincrementaldecoder("utf-8")(errors="ignore")
        if hasattr(game, "begin"):
            game.begin()
        tty.setcbreak(fd)
        print(ESC+"?1049h"+ESC+"?25l",end="")
        last = []
        previous = 0.0
        while True:
            t = time.monotonic()-start
            if hasattr(game, "advance"):
                game.advance(t-previous)
            previous = t
            rows = render(game,*shutil.get_terminal_size(),t,color)
            if hasattr(game, "budget"):
                game.budget(time.monotonic()-start-t)
            out = []
            if len(last)!=len(rows):
                out.append(ESC+"2J")
                last = []
            inline = len(rows)>1 and "]1337;File=" in rows[1]
            for i,row in enumerate(rows):
                if inline and i>1 and not row:
                    continue
                if inline and i==1:
                    out.append(row)
                    continue
                if i>=len(last) or row!=last[i]:
                    out.append(f"{ESC}{i+1};1H"+row+ESC+"K")
            sys.stdout.write("".join(out))
            sys.stdout.flush()
            last = rows
            if select.select([fd],[],[],.08)[0]:
                keys = os.read(fd,64)
                if not keys:
                    return
                for k in decoder.decode(keys):
                    atlas = getattr(getattr(game,"globe",None),"atlas",None)
                    if atlas and atlas.entry is not None:
                        atlas.search(game.globe,k)
                        continue
                    if hasattr(game, "chat_key") and game.radio.target:
                        game.chat_key(k)
                        continue
                    if k in ("\x1b", "x", "X"):
                        return
                    game.key(k.lower(), time.monotonic()-start)
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,old)
        print(RESET+ESC+"?25h"+ESC+"?1049l",end="",flush=True)
        if hasattr(game, "end"):
            game.end()


if __name__=="__main__":
    run()
