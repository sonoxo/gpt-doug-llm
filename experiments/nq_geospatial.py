"""NQ GEO: synthetic local-coordinate 3D ASCII city for the EMPIRE simulator."""
import argparse
import math
import time
import nq_embodiment as e

# Each simulated cell is 10 m; no real-world location or physical control.
PALETTE = (' .,:;irsXA253hMHGS#9B&@', ' .,:;=+xX#', ' .,:;oO0#')

class Frame:
    def __init__(self,w,h,yaw,zoom=1,center=(11,5.5)):
        self.w,self.h=w,h; self.c=math.cos(yaw); self.s=math.sin(yaw)
        self.k=min(w/32,h/11.5)*zoom; self.center=center
        self.g=[[' ']*w for _ in range(h)]; self.z=[[-1e9]*w for _ in range(h)]; self.m=[[0]*w for _ in range(h)]
    def project(self,p):
        x,y,z=p; x-=self.center[0]; y-=self.center[1]
        u=self.c*x-self.s*y; v=self.s*x+self.c*y
        return self.w*.5+self.k*u,self.h*.56+self.k*.5*(.72*v-.90*z),.90*v+.72*z
    def put(self,x,y,d,ch,mat):
        if 0<=x<self.w and 0<=y<self.h and d>=self.z[y][x]-1e-7:
            self.g[y][x]=ch; self.z[y][x]=d; self.m[y][x]=mat
    def tri(self,a,b,c,mat,shade):
        ax,ay,az=a; bx,by,bz=b; cx,cy,cz=c
        den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(den)<1e-8:return
        for y in range(max(0,math.floor(min(ay,by,cy))),min(self.h,math.ceil(max(ay,by,cy))+1)):
            for x in range(max(0,math.floor(min(ax,bx,cx))),min(self.w,math.ceil(max(ax,bx,cx))+1)):
                u=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/den
                v=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/den; t=1-u-v
                if min(u,v,t)<-1e-7:continue
                d=u*az+v*bz+t*cz
                if mat==1:ch='.' if (x+y)%4 else ':'
                elif mat==2:ch='.' if (x+y)%5 else '-'
                elif mat==3:ch=('#' if shade>0.7 else ':') if (y%2==0 and x%3!=0) else ('=' if shade>.7 else ';')
                elif mat==4:ch='+' if (x+y)%3 else 'X'
                elif mat==5:ch=PALETTE[0][min(21,int(shade*19)+2)]
                elif mat==6:ch='@' if (x+y)%2 else 'O'
                elif mat==7:ch='~' if (x+y)%3 else '='
                else:ch=PALETTE[1][min(9,int(shade*9))]
                self.put(x,y,d,ch,mat)
    def edge(self,a,b,mat,ch=None):
        dx=b[0]-a[0];dy=b[1]-a[1]; n=max(1,math.ceil(max(abs(dx),abs(dy))*1.5))
        glyph=ch or ('-' if abs(dy)<abs(dx)*.25 else '|' if abs(dx)<abs(dy)*.6 else '\\' if dx*dy>0 else '/')
        for i in range(n+1):
            t=i/n;self.put(round(a[0]+dx*t),round(a[1]+dy*t),a[2]+(b[2]-a[2])*t+.025,glyph,mat)
    def face(self,pts,mat,shade,outline=False):
        p=[self.project(v) for v in pts];self.tri(p[0],p[1],p[2],mat,shade);self.tri(p[0],p[2],p[3],mat,shade)
        if outline:
            for a,b in zip(p,p[1:]+p[:1]):self.edge(a,b,mat)
    def box(self,x,y,z,dx,dy,dz,mat):
        a=(x,y,z);b=(x+dx,y,z);c=(x+dx,y+dy,z);d=(x,y+dy,z)
        A=(x,y,z+dz);B=(x+dx,y,z+dz);C=(x+dx,y+dy,z+dz);D=(x,y+dy,z+dz)
        for pts,sh in [((a,b,B,A),.45),((b,c,C,B),.66),((c,d,D,C),.82),((d,a,A,D),.56),((A,B,C,D),.96)]:self.face(pts,mat,sh,True)
    def label(self,p,txt,mat):
        x,y,d=self.project(p);x=round(x)-len(txt)//2;y=round(y)
        for i,ch in enumerate(txt):self.put(x+i,y,d+.1,ch,mat)
    def lines(self):return [''.join(row) for row in self.g]

def height(x,y):
    # Outside the playable logistics yard, stepped terrain creates a landscape.
    if -.5<=x<=e.W-.5 and -.5<=y<=e.H-.5:return 0
    return -.30+.20*math.sin(x*.62)*math.cos(y*.51)

def robot(f,u,selected,phase):
    x,y=u.pos; z=0; s=1.0 if u.kind=='mech' else .72
    if u.kind=='drone':
        z=1.3+.08*math.sin(phase);f.box(x-.32,y-.24,z,.64,.48,.25,5)
        for dx in (-.65,.40):
            f.box(x+dx,y-.12,z+.08,.25,.24,.12,5);f.box(x+dx-.12,y-.23,z+.24,.49,.46,.06,6)
    else:
        for sign in (-1,1):
            f.box(x+sign*.19*s-.12*s,y-.15*s,0,.24*s,.34*s,.58*s,5)
            f.box(x+sign*.49*s-.13*s,y-.13*s,.65*s,.26*s,.28*s,.63*s,5)
        f.box(x-.34*s,y-.22*s,.59*s,.68*s,.44*s,.63*s,5)
        f.box(x-.18*s,y-.17*s,1.25*s,.36*s,.34*s,.34*s,5)
        f.box(x-.12*s,y+.17*s,1.37*s,.24*s,.03,.10*s,6)
    f.label((x,y,(2.1 if u.kind=='drone' else 1.8*s)+.15),('>' if selected else '')+u.name,6 if selected else 5)

def scene(world,w,h,yaw=-.60,zoom=1,follow=False,phase=0,center=None):
    f=Frame(w,h,yaw,zoom,center if center is not None else (world.u.pos if follow else ((e.W-1)/2,(e.H-1)/2)))
    for y in range(-3,e.H+3):
        for x in range(-3,e.W+3):
            inside=0<=x<e.W and 0<=y<e.H
            mat=2 if inside and (y in (3,8) or x in (0,20)) else 1 if inside else 7 if y>=e.H+1 else 1
            p=[(a,b,height(a,b)) for a,b in [(x-.5,y-.5),(x+.5,y-.5),(x+.5,y+.5),(x-.5,y+.5)]]
            f.face(p,mat,.5)
            if inside and y in (3,8) and x%2==0:
                f.edge(f.project((x-.26,y,.025)),f.project((x+.26,y,.025)),4,'-')
    # The buildings inside the logistics yard occupy exactly the existing blocked cells.
    for x,y in sorted(e.WALLS):
        n=(x*31+y*17)%7; z=1.2+n*.49
        f.box(x-.43,y-.43,0,.86,.86,z,3)
        f.box(x-.29,y-.29,z,.58,.58,.16,4)
        if n>=5:f.box(x-.055,y-.055,z+.16,.11,.11,.65,4)
    # Peripheral city is scenery only, outside the playable area.
    for x in range(0,e.W,3):
        for y in (-2,e.H+1):
            z=1.1+((x*13+y*7)%9)*.44; base=height(x,y)
            f.box(x-1.02,y-.72,base,2.04,1.44,z*.65,3)
            f.box(x-.72,y-.48,base+z*.65,1.44,.96,z*.35,3)
            f.box(x-.36,y-.30,base+z,.72,.60,.18,4)
            if x%6==0:f.box(x-.065,y-.065,base+z+.18,.13,.13,.72,4)
    x,y=e.DOCK;f.box(x-.45,y-.45,0,.90,.90,.10,4);f.label((x,y,.27),'DOCK',4)
    for k,(p,m) in world.cargo.items():
        if k not in world.delivered and not any(u.cargo==k for u in world.units):
            x,y=p;f.box(x-.26,y-.26,0,.52,.52,.32,6);f.label((x,y,.54),k,6)
    # Route overlay comes from the actual simulation's obstacle-aware path planner.
    u=world.u; targets=[e.DOCK] if u.cargo else [p for k,(p,m) in world.cargo.items() if k not in world.delivered and not any(v.cargo==k for v in world.units) and (m<=u.capacity or u.kind=='drone' and k not in world.seen)]
    routes=[r for p in targets for r in [world.path(p)] if r is not None]
    if routes:
        x,y=u.pos
        for dx,dy in min(routes,key=len):
            a=(x,y,.04);x+=dx;y+=dy;f.edge(f.project(a),f.project((x,y,.04)),4,'+')
    for u in world.units:robot(f,u,u is world.u,phase)
    return f

def check():
    w=e.World();a=scene(w,112,36);b=scene(w,112,36,.3)
    assert all(len(r)==112 for r in a.lines()) and len(a.lines())==36
    assert a.lines()!=b.lines() and sum(c!=' ' for r in a.lines() for c in r)>900
    assert all(any(m==k for r in a.m for m in r) for k in (1,2,3,4,5,6))
    w.move(1,0);assert a.lines()!=scene(w,112,36).lines()
    f=Frame(10,10,0);f.put(2,2,3,'A',1);f.put(2,2,2,'B',2);assert f.g[2][2]=='A'
    print('PASS: dimensions, coverage, materials, camera rotation, unit movement, depth occlusion')

def ui(scr):
    import curses
    try:curses.curs_set(0)
    except curses.error:pass
    scr.keypad(True);scr.timeout(100);world=e.World();yaw=-.60;zoom=1;follow=False;auto=False;phase=0
    colors=[0,curses.COLOR_GREEN,curses.COLOR_WHITE,curses.COLOR_CYAN,curses.COLOR_YELLOW,curses.COLOR_WHITE,curses.COLOR_MAGENTA,curses.COLOR_BLUE]
    if curses.has_colors():
        curses.start_color()
        try:curses.use_default_colors();bg=-1
        except curses.error:bg=curses.COLOR_BLACK
        for i in range(1,min(8,curses.COLOR_PAIRS)):curses.init_pair(i,colors[i],bg)
    def put(y,x,s,attr=0):
        try:scr.addnstr(y,x,s,max(0,scr.getmaxyx()[1]-x-1),attr)
        except curses.error:pass
    while True:
        h,w=scr.getmaxyx();scr.erase();t=time.perf_counter();u=world.u
        if h>=24 and w>=72:
            f=scene(world,min(w-1,220),min(h-6,80),yaw,zoom,follow,phase)
            for y,row in enumerate(f.g):
                x=0
                while x<f.w:
                    m=f.m[y][x];end=x+1
                    while end<f.w and f.m[y][end]==m:end+=1
                    put(y+2,x,''.join(row[x:end]),curses.color_pair(m) if curses.has_colors() and m<curses.COLOR_PAIRS else 0);x=end
            put(0,0,'XUNIA / NQ GEO :: EMPIRE | SYNTHETIC LOCAL GRID | 10 m / cell',curses.A_BOLD)
            put(1,0,f'{u.name} E {u.pos[0]*10:03d} N {(e.H-1-u.pos[1])*10:03d} m | ENERGY {u.energy} | CARGO {u.cargo or "-"} | DELIVERED {len(world.delivered)}/2 | CAMERA {math.degrees(yaw)%360:.0f} deg')
            put(h-4,0,'1/2/3 select | Arrows move | I inspect G grip D deliver C charge | R auto | Q exit')
            put(h-3,0,'[ ] orbit | +/- zoom | F follow | 0 reset camera | A single auto-step')
            put(h-2,0,f'{world.msg} | {world.steps} steps | {world.rejects} rejected | render {(time.perf_counter()-t)*1000:.1f} ms | AUTO {auto}')
        else:put(0,0,'Enlarge terminal to 72 x 24; Q exits')
        scr.refresh();k=scr.getch();phase+=.1
        if k in (ord('q'),ord('Q'),27):break
        if 65<=k<=90:k+=32
        if k in (49,50,51):world.active=k-49;auto=False
        elif k==ord('['):yaw-=.18
        elif k==ord(']'):yaw+=.18
        elif k in (ord('+'),ord('=')):zoom=min(3,zoom*1.2)
        elif k==ord('-'):zoom=max(.5,zoom/1.2)
        elif k==ord('f'):follow=not follow
        elif k==ord('0'):yaw=-.60;zoom=1;follow=False
        elif k==ord('r'):auto=not auto
        elif k==ord('a'):auto=False;world.auto_step()
        elif k in (curses.KEY_UP,curses.KEY_DOWN,curses.KEY_LEFT,curses.KEY_RIGHT):auto=False;world.move(*{curses.KEY_UP:(0,-1),curses.KEY_DOWN:(0,1),curses.KEY_LEFT:(-1,0),curses.KEY_RIGHT:(1,0)}[k])
        elif k==ord('i'):auto=False;world.inspect()
        elif k==ord('g'):auto=False;world.pick()
        elif k==ord('d'):auto=False;world.deliver()
        elif k==ord('c'):
            auto=False
            if world.u.pos==e.DOCK:world.u.energy=100;world.msg='Recharged'
            else:world.fail('Recharge only at dock')
        elif k==-1 and auto:auto=world.auto_step()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--preview',action='store_true');a=p.parse_args()
    if not __debug__:p.error('Assertions required')
    if a.self_test:check();return
    if a.preview:print('\n'.join(scene(e.World(),140,44).lines()));return
    import curses;curses.wrapper(ui)
if __name__=='__main__':main()
