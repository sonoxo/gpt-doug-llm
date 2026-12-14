"""NQ EMPIRE: interactive ASCII robotics sandbox; no hardware or network control."""
import argparse
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
import math
import time

W,H=23,12
DOCK=(20,9)
WALLS={(10,y) for y in range(1,10) if y not in (3,8)} | {(x,6) for x in range(13,19) if x!=16}
RAMP=' .,:;irsXA253hMHGS#9B&@'

@dataclass
class Unit:
    name:str
    kind:str
    pos:tuple
    capacity:int
    energy:int=100
    cargo:str=''

class World:
    def __init__(self):
        self.units=[Unit('TITAN','mech',(2,8),10),Unit('ZYRA','android',(3,2),3),Unit('VIRGINIA','drone',(2,5),0)]
        self.cargo={'A':[(6,2),2], 'B':[(7,9),8]}
        self.delivered=set(); self.seen=set(); self.steps=0; self.rejects=0
        self.active=0; self.msg='Select 1-3. Move, inspect, load and deliver.'
    @property
    def u(self): return self.units[self.active]
    def blocked(self,p):
        x,y=p
        return not (0<=x<W and 0<=y<H) or p in WALLS or any(v is not self.u and v.pos==p for v in self.units)
    def fail(self,msg):
        self.rejects+=1; self.msg=msg; return False
    def move(self,dx,dy):
        if abs(dx)+abs(dy)!=1: return self.fail('Only cardinal moves allowed')
        p=(self.u.pos[0]+dx,self.u.pos[1]+dy)
        if self.blocked(p): return self.fail('Blocked: obstacle, unit or boundary')
        if self.u.energy<1: return self.fail('Recharge required')
        self.u.pos=p; self.u.energy-=1; self.steps+=1; self.msg='Moved one cell'; return True
    def inspect(self):
        if self.u.energy<1: return self.fail('Recharge required')
        self.u.energy-=1; self.steps+=1
        found=[k for k,(p,m) in self.cargo.items() if p==self.u.pos and k not in self.delivered]
        self.seen.update(found); self.msg='Inspected: '+(', '.join(found) or 'empty cell'); return True
    def pick(self):
        if self.u.cargo: return self.fail('Already carrying cargo')
        for k,(p,m) in self.cargo.items():
            if p==self.u.pos and k not in self.delivered and not any(v.cargo==k for v in self.units):
                if k not in self.seen: return self.fail('Inspect cargo first')
                if m>self.u.capacity: return self.fail('Cargo exceeds unit capacity')
                if self.u.energy<1: return self.fail('Recharge required')
                self.u.cargo=k; self.u.energy-=1; self.steps+=1; self.msg='Loaded '+k; return True
        return self.fail('No available cargo here')
    def deliver(self):
        if self.u.pos!=DOCK or not self.u.cargo: return self.fail('Carry cargo to dock first')
        if self.u.energy<1: return self.fail('Recharge required')
        k=self.u.cargo; self.u.cargo=''; self.delivered.add(k); self.u.energy-=1; self.steps+=1; self.msg='Verified delivery '+k; return True
    def path(self,target):
        start=self.u.pos; q=deque([(start,[]) ]); seen={start}
        while q:
            p,route=q.popleft()
            if p==target: return route
            for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)):
                n=(p[0]+dx,p[1]+dy)
                if n not in seen and not self.blocked(n): seen.add(n); q.append((n,route+[(dx,dy)]))
        return None
    def auto_step(self):
        if self.u.cargo: target=DOCK; action=self.deliver
        else:
            candidates=[(k,p) for k,(p,m) in self.cargo.items() if k not in self.delivered and m<=self.u.capacity and not any(v.cargo==k for v in self.units)]
            if self.u.kind=='drone': candidates=[(k,p) for k,(p,m) in self.cargo.items() if k not in self.seen and k not in self.delivered and not any(v.cargo==k for v in self.units)]
            routes=[(len(r),k,p) for k,p in candidates for r in [self.path(p)] if r is not None]
            if not routes: self.msg='No reachable eligible task'; return False
            _,k,target=min(routes); action=self.inspect if k not in self.seen else self.pick
        route=self.path(target)
        if route is None: return self.fail('No route')
        return self.move(*route[0]) if route else action()
    def grid(self):
        a=[['.' for _ in range(W)] for _ in range(H)]
        for x,y in WALLS:a[y][x]='#'
        a[DOCK[1]][DOCK[0]]='D'
        for k,(p,m) in self.cargo.items():
            if k not in self.delivered and not any(v.cargo==k for v in self.units):a[p[1]][p[0]]=k
        for i,v in enumerate(self.units):a[v.pos[1]][v.pos[0]]=str(i+1)
        return [' '.join(r) for r in a]

# Parametric ellipsoid surfaces, real rotated XYZ and normals, character-cell z-buffer.
@lru_cache(maxsize=8)
def cloud(kind):
    parts=[]
    def ell(x,y,z,rx,ry,rz,mat=0): parts.append((x,y,z,rx,ry,rz,mat))
    if kind=='drone':
        ell(0,0,0,.82,.24,.48); ell(0,0,-.42,.25,.15,.12,1)
        for x in (-1,1):
            for z in (-.6,.6):ell(x,0,z,.49,.075,.49);ell(x*.53,0,z*.6,.58,.10,.12)
    else:
        m=kind=='mech'; s=1.25 if m else .83
        ell(0,1.6,0,.36,.43,.34);ell(0,1.62,-.30,.29,.115,.08,1)
        ell(0,1.12,0,.17,.22,.17);ell(0,.66,0,.62*s,.57,.36*s)
        ell(0,.67,-.34*s,.24,.23,.11,1);ell(0,.12,0,.29,.30,.24)
        ell(0,-.16,0,.45*s,.25,.27)
        for sign in (-1,1):
            x=sign*.36*s
            ell(sign*.70*s,.86,0,.32*s,.32,.35*s)
            ell(sign*.86*s,.38,0,.22*s,.43,.22*s)
            ell(sign*.92*s,-.05,0,.19*s,.17,.19*s,2)
            ell(sign*.95*s,-.39,-.04,.25*s,.34,.25*s)
            ell(sign*.95*s,-.75,-.08,.19*s,.16,.20*s)
            for j in range(3):ell(sign*.95*s+(j-1)*.10,-.91,-.09,.045,.14,.07)
            ell(x,-.60,0,.24*s,.46,.25*s);ell(x,-1.02,0,.24*s,.19,.25*s,2)
            ell(x,-1.43,0,.26*s,.44,.29*s);ell(x,-1.88,-.13,.28*s,.17,.41*s)
            if m:ell(sign*.46,.65,.33,.18,.49,.23);ell(x,-1.40,-.22,.21,.29,.15,2)
    points=[]
    for x,y,z,rx,ry,rz,mat in parts:
        for i in range(25):
            a=math.pi*i/24; sn=math.sin(a); ny=math.cos(a)
            for j in range(48):
                b=math.tau*j/48; nx=sn*math.cos(b); nz=sn*math.sin(b)
                n=(nx/rx,ny/ry,nz/rz); norm=math.sqrt(sum(v*v for v in n))
                points.append((x+rx*nx,y+ry*ny,z+rz*nz,*(v/norm for v in n),mat))
    return tuple(points)

def render(kind,w,h,angle):
    buf=[[' ']*w for _ in range(h)]; dep=[[1e9]*w for _ in range(h)]
    ca,sa=math.cos(angle),math.sin(angle); scale=min(w/3.4,h/2.15)
    for x,y,z,nx,ny,nz,mat in cloud(kind):
        xx=ca*x+sa*z; zz=-sa*x+ca*z; xn=ca*nx+sa*nz; zn=-sa*nx+ca*nz
        if zn>0:continue
        k=scale*5/(5+zz); col=round(w/2+xx*k); row=round(h/2-y*k/2)
        if not(0<=col<w and 0<=row<h) or zz>=dep[row][col]:continue
        lum=min(1,.16+.80*max(0,-.4*xn+.5*ny-.75*zn))
        buf[row][col]='@' if mat==1 else RAMP[max(1,int(lum*(len(RAMP)-1)))]
        dep[row][col]=zz
    return [''.join(r) for r in buf]

def check():
    w=World(); w.active=1
    assert w.path((6,2))==[(1,0)]*3
    assert not w.pick(); assert not w.move(50,0)
    for _ in range(100):
        if 'A' in w.delivered:break
        assert w.auto_step()
    assert w.delivered=={'A'}; assert w.u.energy==100-w.steps
    assert not w.auto_step(); w.active=0
    # Vacate dock with android before second delivery.
    w.units[1].pos=(21,9)
    for _ in range(100):
        if 'B' in w.delivered:break
        assert w.auto_step()
    assert w.delivered=={'A','B'}; assert w.rejects==2
    for k in ('mech','android','drone'):
        a=render(k,60,34,0); b=render(k,60,34,.6)
        assert len(a)==34 and all(len(r)==60 for r in a) and a!=b
        assert sum(c!=' ' for r in a for c in r)>40
    print('PASS: routing, rejection, capacity eligibility, two verified deliveries, energy accounting, three rotating meshes')

def ui(stdscr):
    import curses
    try:curses.curs_set(0)
    except curses.error:pass
    stdscr.keypad(True); stdscr.timeout(90)
    w=World(); angle=.22; spin=True; auto=False; fleet=False
    if curses.has_colors():
        curses.start_color(); curses.use_default_colors(); curses.init_pair(1,curses.COLOR_CYAN,-1); curses.init_pair(2,curses.COLOR_GREEN,-1)
    def put(y,x,s,attr=0):
        rows,cols=stdscr.getmaxyx()
        if 0<=y<rows and 0<=x<cols-1:
            try:stdscr.addnstr(y,x,s,cols-x-1,attr)
            except curses.error:pass
    while True:
        rows,cols=stdscr.getmaxyx(); stdscr.erase(); start=time.perf_counter()
        if rows<30 or cols<70:put(0,0,'Enlarge terminal to at least 70 x 30. Q exits.')
        else:
            side=46 if cols>=100 else 25; rw=min(100,cols-side-3); rh=min(60,rows-8)
            if spin:angle+=.035
            if fleet:
                width=(cols-4)//3
                for j,v in enumerate(w.units):
                    put(3,j*width,v.name,curses.A_BOLD)
                    for i,line in enumerate(render(v.kind,width,rh-3,angle)):put(i+4,j*width,line,curses.color_pair(1))
                put(0,0,'GPT-DOUG // NQ EMPIRE | FLEET VIEW | SIMULATION ONLY',curses.A_BOLD)
                put(1,0,'F world view | V rotate | Q exit | Fleet animation only')
                put(rows-3,0,'Three procedural chassis | Render %.1f ms'%((time.perf_counter()-start)*1000))
                stdscr.refresh(); key=stdscr.getch()
                if key in (ord('q'),ord('Q'),27):break
                if key in (ord('f'),ord('F')):fleet=False
                if key in (ord('v'),ord('V')):spin=not spin
                continue
            for i,line in enumerate(render(w.u.kind,rw,rh,angle)):put(i+2,0,line,curses.color_pair(1))
            x=rw+2; put(2,x,'XUNIA // WORLD',curses.A_BOLD)
            for i,line in enumerate(w.grid()):put(i+3,x,line if side==46 else line[::2])
            for i,v in enumerate(w.units):put(16+i,x,('%s%d %-8s E:%d C:%s'%('>' if i==w.active else ' ',i+1,v.name,v.energy,v.cargo or '-')),curses.color_pair(2) if i==w.active else 0)
            put(19,x,'Cargo A=2 B=8 | D=dock'); put(20,x,'Delivered %d/2  Rejects %d'%(len(w.delivered),w.rejects))
            put(0,0,'GPT-DOUG // NQ EMPIRE | SIMULATION ONLY | '+w.u.name,curses.A_BOLD)
            put(1,0,'1 TITAN  2 ZYRA  3 VIRGINIA | Arrows move | I inspect | G grip | D deliver')
            put(rows-5,0,'A auto-step | R run/pause | C recharge at dock | V rotate | F fleet | Q exit')
            put(rows-4,0,'Steps %d | Render %.1f ms | Auto %s'%(w.steps,(time.perf_counter()-start)*1000,'ON' if auto else 'OFF'))
            put(rows-3,0,w.msg,curses.A_BOLD)
        stdscr.refresh(); key=stdscr.getch()
        if key in (ord('q'),ord('Q'),27):break
        if 65<=key<=90:key+=32
        if key==ord('f'):fleet=True;auto=False
        elif key in (49,50,51):w.active=key-49;auto=False;w.msg='Selected '+w.u.name
        elif key==ord('r'):auto=not auto
        elif key==ord('v'):spin=not spin
        elif key==ord('a'):auto=False;w.auto_step()
        elif key in (curses.KEY_UP,curses.KEY_DOWN,curses.KEY_LEFT,curses.KEY_RIGHT):
            auto=False;w.move(*{curses.KEY_UP:(0,-1),curses.KEY_DOWN:(0,1),curses.KEY_LEFT:(-1,0),curses.KEY_RIGHT:(1,0)}[key])
        elif key==ord('i'):auto=False;w.inspect()
        elif key==ord('g'):auto=False;w.pick()
        elif key==ord('d'):auto=False;w.deliver()
        elif key==ord('c'):
            auto=False
            if w.u.pos==DOCK:w.u.energy=100;w.msg='Recharged'
            else:w.fail('Recharge only at dock')
        elif auto and key==-1:auto=w.auto_step()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--preview',choices=('mech','android','drone'));a=p.parse_args()
    if not __debug__:p.error('Assertions must be enabled')
    if a.self_test:check();return
    if a.preview:print('\n'.join(render(a.preview,76,42,.30)));return
    import curses
    curses.wrapper(ui)
if __name__=='__main__':main()
