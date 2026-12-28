#!/usr/bin/env python3
"""XUNIA original terminal operations console; local synthetic NQ only.

Run directly from a checkout, no installed GPT-Doug entrypoint required.
"""
from __future__ import annotations

import argparse
import curses
import datetime as dt
import platform
import shutil
import sys
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Keep this standalone entrypoint independent of optional gpt_chaos package
# imports and the older shell wrappers. Both modules are checked-in source.
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "gpt_chaos"))
import neuralese as nq  # noqa: E402
from ai_killswitch import status as stop_status  # noqa: E402

SCENARIOS = (
    "implement software interface",
    "verify test outcomes",
    "trace citation provenance",
    "map ontology entities",
    "prioritize project milestones",
    "restore backup checkpoint",
    "unknown violet piano ocean",
)
# ASCII color roles (no actual military or external network connection).
WHITE, CYAN, GREEN, AMBER, DIM, RED, BLUE = range(1, 8)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = [[(" ", WHITE) for _ in range(w)] for _ in range(h)]

    def put(self, x, y, text, color=WHITE):
        if not 0 <= y < self.h:
            return
        for i, c in enumerate(str(text)):
            if 0 <= x + i < self.w:
                self.cells[y][x + i] = (c if 32 <= ord(c) < 127 else "?", color)

    def box(self, x, y, w, h, title):
        if w < 3 or h < 2:
            return
        self.put(x, y, "+" + "-" * (w - 2) + "+", DIM)
        self.put(x, y + h - 1, "+" + "-" * (w - 2) + "+", DIM)
        for row in range(y + 1, y + h - 1):
            self.put(x, row, "|", DIM)
            self.put(x + w - 1, row, "|", DIM)
        self.put(x + 2, y, (" " + title + " ")[:w - 4], CYAN)

    def line(self, x1, y1, x2, y2, phase=0, pulse=True):
        dx, dy = abs(x2 - x1), -abs(y2 - y1)
        sx, sy = (1 if x1 < x2 else -1), (1 if y1 < y2 else -1)
        err, i = dx + dy, 0
        while True:
            mark = "*" if pulse and (i + phase) % 10 == 0 else ("-" if y1 == y2 else ".")
            self.put(x1, y1, mark, GREEN if mark == "*" else BLUE)
            if (x1, y1) == (x2, y2):
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x1 += sx
            if e2 <= dx:
                err += dx
                y1 += sy
            i += 1

    def plain(self):
        return "\n".join("".join(ch for ch, _ in row).rstrip() for row in self.cells)


def bar(value, width):
    n = min(width, max(0, int(value * width + .5)))
    return "#" * n + "." * (width - n)


class Ops:
    def __init__(self):
        self.index = 0
        self.tick = 0
        self.paused = False
        self.map_mode = False
        self.model = None
        self.report = None
        self.packet = None
        self.review = None
        self.source = SCENARIOS[0]
        self.events = []
        self.host = platform.system() + "/" + platform.machine()
        self.refresh()

    def log(self, message):
        self.events.append((dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%SZ"), str(message)))
        self.events = self.events[-8:]

    def refresh(self):
        self.model = self.report = self.packet = self.review = None
        try:
            self.model, self.report = nq.rsi()
            self.classify(self.source)
            self.log("TRAIN / fixed synthetic benchmark completed")
        except (OSError, ValueError, TypeError) as exc:
            self.log("STOP / " + str(exc))

    def classify(self, text):
        self.source = text[:1000]
        self.packet = self.review = None
        try:
            if self.model is None:
                self.log("CODEC / not ready - press B to benchmark")
                return
            self.packet = self.model.encode(self.source)
            self.review = nq.review(self.packet, {self.model.model_id})
            self.log("DOUG / route=" + self.packet["route"].upper() + "  CHAOS / " + self.review["verdict"])
        except (OSError, ValueError, TypeError) as exc:
            self.log("STOP / " + str(exc))

    def next(self, delta):
        self.index = (self.index + delta) % len(SCENARIOS)
        self.classify(SCENARIOS[self.index])

    def local(self):
        try:
            stopped = stop_status()["stopped"]
        except Exception:
            stopped = True
        try:
            space = shutil.disk_usage(ROOT).free / 2**30
            disk = f"{space:.1f} GiB FREE"
        except OSError:
            disk = "DISK N/A"
        return stopped, disk


def graph(c, x, y, w, h, op, stopped):
    c.box(x, y, w, h, "UAP-MATRIX / SYNTHETIC LOGICAL TOPOLOGY")
    a, b, m = x + w // 5, x + (4 * w) // 5, x + w // 2
    top, middle, bottom = y + 4, y + h // 2, y + h - 4
    nodes = [(a, top, "GPT-DOUG", "REASONING"), (b, top, "GPT-CHAOS", "REVIEW"),
             (m, middle, "NQ CORE", "LEARNED CODEC"), (a, bottom, "ZYRA", "POLICY"),
             (b, bottom, "HIVE", "PEER FABRIC")]
    for x1, y1, x2, y2 in ((a,top,m,middle), (b,top,m,middle), (m,middle,a,bottom), (m,middle,b,bottom), (a,top,b,top), (a,bottom,b,bottom)):
        c.line(x1,y1,x2,y2,op.tick,pulse=not stopped and not op.paused)
    for nx, ny, name, role in nodes:
        label = "["+name+"]"
        c.put(nx-len(label)//2,ny,label,AMBER if name == "NQ CORE" else CYAN)
        c.put(nx-len(role)//2,ny+1,role,DIM)
    c.put(x+2,y+1,"LINK PULSES: SIMULATED / NOT NETWORK TRAFFIC",DIM)


def terrain(c, x, y, w, h, op, stopped):
    """Fictional terrain-like data lattice. No geodata or targeting."""
    c.box(x, y, w, h, "CL1 / SYNTHETIC SPATIAL LATTICE")
    c.put(x+2,y+1,"N^  GRID LOCAL / NOT GEOGRAPHIC",CYAN)
    iw, ih = w - 4, h - 4
    for row in range(ih):
        for col in range(iw):
            u,v=col/max(1,iw-1),row/max(1,ih-1)
            v1=math.sin(8*u+2*v)+math.cos(7*v-2*u)+.40*math.sin(18*u+15*v)
            if abs(u-.5)<.023 or abs(v-.5)<.04:
                ch,role="+",BLUE
            elif abs(v1*2-round(v1*2))<.13:
                ch,role=":",DIM
            elif v1>1.5:
                ch,role=".",BLUE
            elif v1<-.8:
                ch,role="~",BLUE
            else:
                ch,role=" ",DIM
            c.put(x+2+col,y+2+row,ch,role)
    coords=[(.18,.22,"D/DOUG"),(.73,.20,"C/CHAOS"),(.46,.5,"N/NQ"),(.17,.79,"Z/ZYRA"),(.72,.78,"H/HIVE")]
    positions=[(x+2+int(u*iw),y+2+int(v*ih),name) for u,v,name in coords]
    core=positions[2]
    for nx,ny,name in positions:
        if name != "N/NQ":
            c.line(nx,ny,core[0],core[1],op.tick,pulse=not stopped and not op.paused)
    for nx,ny,name in positions:
        c.put(nx,ny,"["+name+"]",AMBER if name=="N/NQ" else CYAN)
    c.put(x+2,y+h-2,"LEGEND  : CONTOUR  ~ FIELD  * SIMULATED LINK",DIM)


def compact(op, w, h, stopped, disk):
    c = Canvas(w,h)
    c.put(0,0,"XUNIA // NQ OPERATOR CONSOLE",CYAN)
    c.put(0,1,"STOPPED" if stopped else "LOCAL / SYNTHETIC / ADVISORY",RED if stopped else GREEN)
    c.put(0,2,"HOST "+op.host+" | "+disk,DIM)
    if h < 20:
        c.put(0,3,"[DOUG]--[NQ]--[CHAOS]",CYAN)
        if op.packet:
            route=op.packet["route"].upper()
            c.put(0,4,"ROUTE: "+route,AMBER)
            c.put(0,5,"COVERAGE: %.1f%%" % (op.packet["coverage"]*100),GREEN)
        else:
            c.put(0,4,"CODEC UNAVAILABLE",RED)
        c.put(0,6,"SYNTHETIC / NO NETWORK",DIM)
        c.put(0,h-2,"E input B bench Q quit",WHITE)
        return c
    c.put(0,4,"DOUG [NQ] ---- CHAOS [REVIEW] ---- ZYRA [POLICY]",CYAN)
    c.put(0,6,"INPUT: "+op.source[:max(0,w-7)],WHITE)
    if op.packet:
        for j,(label,val) in enumerate(zip(nq.LABELS,op.packet["vector"])):
            c.put(0,8+j,f"{label.upper():13} {bar(val,max(4,min(30,w-25)))} {val*100:5.1f}%",GREEN if label==op.packet["route"] else DIM)
        c.put(0,14,"ROUTE: "+op.packet["route"].upper(),AMBER)
    if op.report:
        a=op.report["baseline"]["validation"]
        b=op.report["selected"]["validation"]
        c.put(0,16,f"VALIDATION {a['correct']}/{a['count']} -> {b['correct']}/{b['count']} | SYNTHETIC",CYAN)
    c.put(0,max(0,h-3),"NO EXTERNAL ACCESS / NO REAL MILITARY DATA",AMBER)
    c.put(0,max(0,h-2),"LEFT/RIGHT SCENARIO | E INPUT | B BENCH | P PAUSE | Q QUIT",WHITE)
    return c


def render(op, w, h):
    stopped,disk=op.local()
    if w < 86 or h < 30:
        return compact(op,w,h,stopped,disk)
    c=Canvas(w,h)
    clock=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    c.put(0,0,"+"+"="*(w-2)+"+",CYAN)
    c.put(2,0," XUNIA / DARK FALL / NQ OPERATIONS ",CYAN)
    c.put(w-len(clock)-2,0,clock,WHITE)
    mode="STOP LATCH ENGAGED" if stopped else "LOCAL ADVISORY  //  SYNTHETIC"
    c.put(2,1,mode,RED if stopped else GREEN)
    c.put(w-len(disk)-2,1,disk,AMBER if "N/A" in disk else WHITE)
    c.put(2,2,"HOST "+op.host+"   |   EXTERNAL CONNECTION NONE   |   CONTROL: OPERATOR",DIM)
    c.put(0,3,"-"*w,DIM)
    graphw=max(42,int(w*.52))
    pw=w-graphw-1
    upper=max(17,h-14)
    (terrain if op.map_mode else graph)(c,0,4,graphw,upper,op,stopped)
    x=graphw+1
    c.box(x,4,pw,upper,"NQ / SEMANTIC TELEMETRY")
    if op.packet:
        packet=op.packet
        c.put(x+2,6,"INPUT: "+op.source[:max(1,pw-10)])
        c.put(x+2,7,("LAST ROUTE " if stopped else "ROUTING ")+packet["route"].upper(),AMBER)
        c.put(x+2,8,f"VOCAB COVERAGE {packet['coverage']*100:5.1f}%",GREEN)
        bw=max(4,pw-24)
        for j,(label,val) in enumerate(zip(nq.LABELS,packet["vector"])):
            color=GREEN if packet["route"]==label else DIM
            c.put(x+2,10+j,f"{label.upper():12} {bar(val,bw)} {val*100:5.1f}%",color)
        c.put(x+2,upper+1,"CHAOS: "+(op.review or {}).get("verdict","N/A"),AMBER)
    else:
        c.put(x+2,6,"CODEC UNAVAILABLE / STOPPED",RED)
    bottom=4+upper
    footer=h-2
    left=max(35,w//2)
    c.box(0,bottom,left,footer-bottom,"NQ / RSI VALIDATION")
    c.box(left+1,bottom,w-left-1,footer-bottom,"PEER EVENT JOURNAL")
    if op.report:
        base=op.report["baseline"]["validation"]
        selected=op.report["selected"]["validation"]
        held=op.report["selected"]["heldout"]
        c.put(2,bottom+1,f"48 TRAIN | {base['count']} VALID | {held['count']} HELDOUT",DIM)
        c.put(2,bottom+2,f"BASELINE    {base['correct']:2}/{base['count']} {bar(base['accuracy'],max(7,left-25))}",WHITE)
        c.put(2,bottom+3,f"RSI SELECT  {selected['correct']:2}/{selected['count']} {bar(selected['accuracy'],max(7,left-25))}",GREEN)
        c.put(2,bottom+4,f"HELDOUT     {held['correct']:2}/{held['count']} (synthetic; no gain)",WHITE)
        c.put(2,bottom+5,"Q: CLASSICAL SIMULATION ONLY",DIM)
    else:
        c.put(2,bottom+2,"BENCHMARK NOT AVAILABLE",RED)
    maxrows=max(0,footer-bottom-2)
    for j,(stamp,event) in enumerate(op.events[-maxrows:] if maxrows else []):
        c.put(left+3,bottom+1+j,(stamp+" "+event)[:w-left-5],GREEN if "STOP" not in event else RED)
    c.put(1,footer,"[< >] SCENARIO   [E] INPUT   [B] BENCHMARK   [M] MAP   [P] PAUSE   [Q] QUIT",WHITE)
    c.put(1,footer+1,"NO REAL MILITARY NETWORK | NO HARDWARE CONTROL | OBSERVATION ONLY",DIM)
    return c


def ui(stdscr, op):
    curses.curs_set(0)
    stdscr.keypad(True)
    stdscr.timeout(130)
    palette = {WHITE:curses.COLOR_WHITE,CYAN:curses.COLOR_CYAN,GREEN:curses.COLOR_GREEN,
               AMBER:curses.COLOR_YELLOW,DIM:curses.COLOR_WHITE,RED:curses.COLOR_RED,BLUE:curses.COLOR_BLUE}
    colored=curses.has_colors()
    if colored:
        curses.start_color()
        try:
            curses.use_default_colors()
            background=-1
        except curses.error:
            background=curses.COLOR_BLACK
        for role,color in palette.items():
            curses.init_pair(role,color,background)
    while True:
        h,w=stdscr.getmaxyx()
        if h<10 or w<30:
            stdscr.erase()
            try: stdscr.addstr(0,0,"Resize terminal | Q quit"[:max(0,w-1)])
            except curses.error: pass
            stdscr.refresh()
        else:
            canvas=render(op,w,h)
            stdscr.erase()
            for y,row in enumerate(canvas.cells):
                x=0
                while x<w:
                    color=row[x][1]
                    end=x+1
                    while end<w and row[end][1]==color: end+=1
                    text="".join(v[0] for v in row[x:end])
                    if y==h-1 and end==w: text=text[:-1]
                    attr=(curses.color_pair(color) if colored else 0)|(curses.A_DIM if color==DIM else (curses.A_BOLD if color in (CYAN,GREEN,RED,AMBER) else 0))
                    try: stdscr.addstr(y,x,text,attr)
                    except curses.error: pass
                    x=end
            stdscr.refresh()
        ch=stdscr.getch()
        if ch in (ord("q"),ord("Q"),27): return
        if ch in (curses.KEY_LEFT,ord("h")): op.next(-1)
        elif ch in (curses.KEY_RIGHT,ord("l"),10): op.next(1)
        elif ch in (ord("b"),ord("B")): op.refresh()
        elif ch in (ord("p"),ord("P")): op.paused=not op.paused
        elif ch in (ord("m"),ord("M")): op.map_mode=not op.map_mode
        elif ch in (ord("e"),ord("E")) and h>=10 and w>=30:
            try:
                stdscr.timeout(-1); curses.echo(); curses.curs_set(1)
                stdscr.move(h-2,0);stdscr.clrtoeol();stdscr.addstr(h-2,0,"NQ> ")
                raw=stdscr.getstr(h-2,4,min(1000,w-6))
                text=raw.decode("utf-8","replace").strip()
                if text: op.classify(text)
            except curses.error:
                op.log("INPUT / interrupted; resize or retry")
            finally:
                curses.noecho();curses.curs_set(0);stdscr.timeout(130)
        if not op.paused: op.tick=(op.tick+1)%1000


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--preview",action="store_true",help="render one plain ASCII frame")
    p.add_argument("--map",action="store_true",help="start with fictional spatial lattice")
    p.add_argument("--width",type=int,default=120)
    p.add_argument("--height",type=int,default=35)
    args=p.parse_args(argv)
    if not (30<=args.width<=220 and 10<=args.height<=90): p.error("preview bounds: 30-220 columns, 10-90 rows")
    op=Ops()
    op.map_mode=args.map
    if args.preview or not sys.stdout.isatty() or not sys.stdin.isatty():
        print(render(op,args.width,args.height).plain())
        return 0
    try:
        curses.wrapper(ui,op)
    except KeyboardInterrupt:
        return 0
    except curses.error as exc:
        print("Terminal interface unavailable:",exc,file=sys.stderr)
        print(render(op,args.width,args.height).plain())
    return 0


if __name__=="__main__":
    raise SystemExit(main())
