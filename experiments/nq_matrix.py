#!/usr/bin/env python3
"""XUNIA MATRIX — original offline ASCII urban digital twin. Standard library only."""
import argparse
import math
import heapq
import random
import time
from collections import deque

SIZE = 72
CELL = 12
TAU = math.tau
NEON, STEEL, CYAN, GOLD, PINK, BLUE, WHITE, DIM = range(1, 9)
NODES = [
    ('N', 'NEURAL ARCHIVE', 14.5, 14.5, CYAN),
    ('Q', 'QUANTUM LAB', 38.5, 14.5, PINK),
    ('C', 'CL1 CORE', 38.5, 38.5, NEON),
    ('O', 'ONTOLOGY GATE', 14.5, 38.5, GOLD),
    ('X', 'NXYZ CLOUD', 62.5, 38.5, BLUE),
]
CAMS = [('01 // NEURAL DISTRICT', 14.5, 23.0, -math.pi/2),
        ('02 // QUANTUM DISTRICT', 33.0, 14.5, 0.0),
        ('03 // CL1 CORE', 38.5, 47.0, -math.pi/2),
        ('04 // NXYZ CLOUD', 54.5, 38.5, 0.0)]
MECH = ['        .-======-.', '       /__|NQ|__\\', '       |[]|==|[]|', '     __\\__|--|__/__', "  .-'/==|======|==\\'-.", ' /##/||_|[CL1]_|_||\\##\\', '|##| ||/|==<>==|\\|| |##|', '|##|  \\\\|==||==|//  |##|', "|OO|   '|:====:|'   |OO|", '|::|   /|______|\\   |::|', " '--' /###\\__/###\\ '--'", '      |###|  |###|', '      |:::|  |:::|', '     _|###|  |###|_', '    /____/    \\____\\']
ANDROID = ['  .--.  ', '  |::|  ', ' /|==|\\ ', 'o |<>| o', '  |==|  ', '  /  \\  ', ' _|  |_ ']
DRONE = ['  o--+--o  ', ' ==(NQ)==  ', '  o--+--o  ']


def road(x, y):
    return x % CELL < 4 or y % CELL < 4


class World:
    def __init__(self):
        rng = random.Random(20261215)
        self.grid = [[None for _ in range(SIZE)] for _ in range(SIZE)]
        self.ids = 0
        for by in range(0, SIZE, CELL):
            for bx in range(0, SIZE, CELL):
                # Open courtyards and two distinct towers per city block.
                for ox, oy, sx, sy in [(5, 5, 3, 6), (9, 5, 3, 3), (9, 9, 3, 3)]:
                    if rng.random() < .12: continue
                    self.ids += 1
                    height = rng.uniform(3.0, 12.0) + (5 if 24 <= bx <= 48 else 0)
                    b = (self.ids, height, (CYAN, STEEL, PINK, BLUE)[self.ids % 4])
                    for y in range(by+oy, min(SIZE,by+oy+sy)):
                        for x in range(bx+ox,min(SIZE,bx+ox+sx)):
                            self.grid[y][x] = b
        self.x, self.y, self.yaw = 14.5, 23.0, -math.pi/2
        self.tick = 0.0; self.matrix = True; self.camera = 0; self.first = False
        self.collected = set(); self.deliveries = 0; self.samples = 0
        self.inventory = {}; self.audit = []
        self.rsi = None; self.nav_cache = None; self.nav_cells = None
        self.log = deque(['CL1 pilot online. Find N and Q samples; deliver to C.'], maxlen=4)
        self.entities = [
            {'id':'ZYRA-A01', 'kind':'ANDROID', 'path':[(14.5, 14.5),(38.5,14.5),(38.5,38.5),(14.5,38.5)],'s':3.,'speed':2.0},
            {'id':'VIRGINIA-D01', 'kind':'DRONE', 'path':[(26.5,14.5),(50.5,14.5),(50.5,50.5),(26.5,50.5)],'s':17.,'speed':4.0},
            {'id':'TITAN-M02', 'kind':'MECH', 'path':[(38.5,38.5),(62.5,38.5),(62.5,62.5),(38.5,62.5)],'s':9.,'speed':1.4},
        ]

    def cell(self, x, y):
        ix, iy = int(math.floor(x)), int(math.floor(y))
        if not (0 <= ix < SIZE and 0 <= iy < SIZE): return None
        return self.grid[iy][ix]

    def free(self, x, y):
        return .8 < x < SIZE-.8 and .8 < y < SIZE-.8 and all(not self.cell(x+dx,y+dy) for dx, dy in ((0,0),(.28,0),(-.28,0),(0,.28),(0,-.28)))

    def move(self, forward=0., side=0.):
        c,s = math.cos(self.yaw),math.sin(self.yaw)
        x,y = self.x + forward*c-side*s, self.y + forward*s+side*c
        if self.free(x,self.y): self.x=x
        if self.free(self.x,y): self.y=y

    def update(self, dt):
        self.tick += dt
        for e in self.entities: e['s'] += dt*e['speed']

    def location(self, e):
        p=e['path']; lengths=[math.dist(a,b) for a,b in zip(p,p[1:]+p[:1])]; s=e['s']%sum(lengths)
        for a,b,d in zip(p,p[1:]+p[:1],lengths):
            if s <= d: return (a[0]+(b[0]-a[0])*s/d,a[1]+(b[1]-a[1])*s/d)
            s-=d
        return p[0]

    def nearest(self):
        return min(NODES, key=lambda n: math.hypot(n[2]-self.x,n[3]-self.y))

    def interact(self):
        n=self.nearest(); key,name,x,y,_=n
        if math.hypot(x-self.x,y-self.y)>3.2:
            self.log.append('Move within 3.2 m-grid units of a marked node.'); return
        if key in 'NQ':
            if key in self.collected: self.log.append(name+' sample already in inventory.'); return
            self.collected.add(key); self.samples+=1
            if key=='N':
                raw=[math.sin((i+1)*1.7+self.samples) for i in range(8)]
                norm=math.sqrt(sum(a*a for a in raw))
                self.inventory[key]={'type':'NeuralSample','embedding':[a/norm for a in raw]}
            else:
                # H on the first qubit followed by CNOT creates a Bell state.
                self.inventory[key]={'type':'QuantumSample','amplitudes':[1/math.sqrt(2),0,0,1/math.sqrt(2)]}
            self.log.append(name+' sample acquired (synthetic).')
        elif key=='C':
            if self.collected=={'N','Q'}:
                self.deliveries+=1
                self.audit.append({'id':f'CL1-{self.deliveries:04d}', 'edges':['NeuralSample -> CL1','QuantumSample -> CL1','CL1 -> AuditEvent'], 'samples':self.inventory.copy()})
                self.inventory.clear(); self.collected.clear(); self.log.append('CL1: validated two samples; ontology record linked.')
            else: self.log.append('CL1 requires both N and Q samples.')
        elif key=='O': self.log.append('Ontology: N/Q sample -> task -> CL1 -> audit event.')
        else: self.log.append('NXYZ: local simulated cloud gateway; no network.')

    def cam(self):
        if self.camera: _,x,y,a=CAMS[self.camera-1]; return x,y,a,3.6
        if self.first: return self.x,self.y,self.yaw,1.65
        back=3.8; c,s=math.cos(self.yaw),math.sin(self.yaw)
        while back>.3 and not self.free(self.x-c*back,self.y-s*back): back-=.2
        return self.x-c*back,self.y-s*back,self.yaw,2.1


# RSI LAB: bounded, deterministic policy search. No source changes, network or model training.
def passable(world):
    if world.nav_cells is None:
        world.nav_cells={(x,y) for x in range(SIZE) for y in range(SIZE)
                         if world.free(x+.5,y+.5)}
    return world.nav_cells


def route_search(cells, start, goal, weight):
    """Weighted A* on the simulated city; return path and expanded-node count."""
    if start not in cells or goal not in cells: return [],0
    def h(p): return abs(p[0]-goal[0])+abs(p[1]-goal[1])
    queue=[(weight*h(start),h(start),0,start)]
    best={start:0}; prev={}; expanded=0
    while queue:
        _,_,cost,p=heapq.heappop(queue)
        if cost!=best[p]: continue
        expanded+=1
        if p==goal:
            path=[p]
            while p in prev: p=prev[p]; path.append(p)
            return path[::-1],expanded
        for q in ((p[0]-1,p[1]),(p[0]+1,p[1]),(p[0],p[1]-1),(p[0],p[1]+1)):
            if q not in cells or cost+1>=best.get(q,math.inf): continue
            best[q]=cost+1; prev[q]=p
            heapq.heappush(queue,(cost+1+weight*h(q),h(q),cost+1,q))
    return [],expanded


def benchmark_routes(cells,cases,weight,reference=None):
    counts=[]; lengths=[]; valid=True
    for i,(start,goal) in enumerate(cases):
        path,expanded=route_search(cells,start,goal,weight)
        length=len(path)-1
        valid &= bool(path) and path[0]==start and path[-1]==goal
        valid &= all(p in cells for p in path) and all(
            abs(a[0]-b[0])+abs(a[1]-b[1])==1 for a,b in zip(path,path[1:]))
        if reference is not None: valid &= length==reference[i]
        counts.append(expanded); lengths.append(length)
    return {'valid':bool(valid),'expanded':sum(counts),'lengths':lengths}


def rsi_optimize(world, generations=4):
    """Generate, train, validate, accept; independent final test gates promotion."""
    cells=passable(world); points=sorted(cells); rng=random.Random(731130)
    groups=[[],[],[]]; seen=set()
    for group in groups:
        for attempt in range(10000):
            if len(group)>=8: break
            start,goal=rng.sample(points,2)
            pair=tuple(sorted((start,goal)))
            if pair in seen or abs(start[0]-goal[0])+abs(start[1]-goal[1])<18: continue
            path,_=route_search(cells,start,goal,1.0)
            if not path: continue
            seen.add(pair); group.append((start,goal))
        if len(group)!=8: raise RuntimeError("Insufficient distinct reachable scenarios")
    train,validation,test=groups
    btrain,bval,btest=[benchmark_routes(cells,c,0.0) for c in groups]
    assert btrain['valid'] and bval['valid'] and btest['valid']
    weight=0.0; tbest=btrain; vbest=bval; history=[]
    for generation in range(min(4,max(1,generations))):
        delta=(.5,.5,.25,.125)[generation]
        candidates=sorted({max(0,min(2.0,weight+change)) for change in (-delta,delta,2*delta)}-{weight})
        scores=[(benchmark_routes(cells,train,w,btrain['lengths']),w) for w in candidates]
        viable=[(s,w) for s,w in scores if s['valid'] and s['expanded']<tbest['expanded']]
        accepted=False; proposed=weight
        if viable:
            score,proposed=min(viable,key=lambda sw:(sw[0]['expanded'],sw[1]))
            val=benchmark_routes(cells,validation,proposed,bval['lengths'])
            if val['valid'] and val['expanded']<=vbest['expanded']:
                weight,tbest,vbest,accepted=proposed,score,val,True
        history.append({'generation':generation+1,'candidates':len(candidates),
                        'proposed':proposed,'weight':weight,'accepted':accepted,
                        'train':tbest['expanded'],'validation':vbest['expanded']})
    final=benchmark_routes(cells,test,weight,btest['lengths'])
    promoted=final['valid'] and final['expanded']<btest['expanded']
    if not promoted: weight=0.; final=btest
    return {'weight':weight,'promoted':bool(promoted),'history':history,
            'baseline':btest['expanded'],'final':final['expanded'],
            'steps':sum(btest['lengths']),'cases':len(test),
            'train_baseline':btrain['expanded'],'validation_baseline':bval['expanded']}


def mission_route(world):
    """Pilot remains in control. New routes require equal length to optimal A*."""
    cells=passable(world)
    target=next((n for n in NODES if n[0] not in world.collected and n[0] in 'NQ'),NODES[2])
    start=(int(world.x),int(world.y)); goal=(int(target[2]),int(target[3]))
    if start not in cells: return [],0,False
    weight=world.rsi['weight'] if world.rsi and world.rsi['promoted'] else 1.0
    key=(start,goal,weight)
    if world.nav_cache and world.nav_cache[0]==key: return world.nav_cache[1]
    path,work=route_search(cells,start,goal,weight)
    optimal,reference_work=route_search(cells,start,goal,1.)
    adopted=bool(path and len(path)==len(optimal) and work<=reference_work)
    result=(path,work,True) if adopted else (optimal,reference_work,False)
    world.nav_cache=(key,result)
    return result


def rsi_lines(report):
    before,after=report['baseline'],report['final']
    gain=(1-after/before)*100 if before else 0
    def bar(v): return '#' * max(1,round(28*v/max(1,before)))
    out=[
        '       .--------------.      .--------------.',
        '       |   OBSERVE    |----->|   CANDIDATE  |',
        "       '------.-------'      '-------.------'",
        '              ^                     |',
        '              |    [VALIDATION] <---+',
        '              |          |',
        '              +--- [ACCEPT / RETAIN] +----> CL1 MAP',
        '',
        '   GENERATION  CANDIDATES   WEIGHT     TRAIN EXPANDED',
    ]
    for g in report['history']:
        out.append(f"     {g['generation']:02d}           {g['candidates']}        {g['weight']:5.3f}       {g['train']:6d}  "+('ACCEPT' if g['accepted'] else 'RETAIN'))
    out.extend(['',
        '   WITHHELD FINAL TEST / 8 ROUTES (DIJKSTRA BASELINE)',
        f'   BEFORE {bar(before):28s} {before:6d}',
        f'   AFTER  {bar(after):28s} {after:6d}',
        f'   Search expansions reduced: {gain:.1f}%  |  Path steps: {report["steps"]} (unchanged)',
        '   POLICY: '+('PROMOTED' if report['promoted'] else 'BASELINE RETAINED')+f'  |  weight={report["weight"]:.3f}',
        '   + = validated route on city map',
        '   Offline simulated optimization; not LLM weight training or a singularity.',
    ])
    return out


class Frame:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.ch=[[' ']*w for _ in range(h)]
        self.co=[[DIM]*w for _ in range(h)]
        self.z=[[float('inf')]*w for _ in range(h)]
    def pixel(self,x,y,char,color,z=0):
        if 0<=x<self.w and 0<=y<self.h and z<=self.z[y][x]:
            self.ch[y][x]=char; self.co[y][x]=color; self.z[y][x]=z
    def text(self,x,y,s,c=WHITE):
        for i,ch in enumerate(s): self.pixel(x+i,y,ch,c)
    def lines(self): return [''.join(r) for r in self.ch]


def trace(world,x,y,dx,dy,limit=55):
    # DDA grid traversal; emit one visible front facade per building.
    ix,iy=math.floor(x),math.floor(y)
    sx=1 if dx>0 else -1; sy=1 if dy>0 else -1
    ddx=abs(1/dx) if abs(dx)>1e-9 else 1e10
    ddy=abs(1/dy) if abs(dy)>1e-9 else 1e10
    tx=((ix+1-x) if sx>0 else (x-ix))*ddx
    ty=((iy+1-y) if sy>0 else (y-iy))*ddy
    old=None
    while True:
        if tx<ty: t=tx; tx+=ddx; ix+=sx; axis=0
        else: t=ty; ty+=ddy; iy+=sy; axis=1
        if t>limit or not 0<=ix<SIZE or not 0<=iy<SIZE: return
        cell=world.grid[iy][ix]
        ident=cell[0] if cell else None
        if ident!=old and cell and t>.12: yield t,cell,axis
        old=ident


def render(world,w,h):
    f=Frame(w,h); x,y,a,eye=world.cam(); ca,sa=math.cos(a),math.sin(a)
    horizon=int(h*.39); focal=w*.58; vf=focal*.48
    for ix in range(w):
        offset=(ix-w/2)/focal; dx=ca-sa*offset; dy=sa+ca*offset
        for row in range(h):
            if row<=horizon:
                star=(ix*17+row*23)%97==0
                ch='.' if star else ' '
                if world.matrix:
                    stream=(int(world.tick*11)+ix*13)%max(h,1)
                    if (stream-row)%h<5 and ix%3==0: ch='01'[int(world.tick+ix+row)%2]
                f.pixel(ix,row,ch,NEON if world.matrix else DIM,1e9)
            else:
                t=eye*vf/(row-horizon)
                gx,gy=x+dx*t,y+dy*t
                if not 0<=gx<SIZE or not 0<=gy<SIZE: continue
                if road(gx,gy):
                    lx,ly=gx%CELL,gy%CELL
                    lane=((abs(lx-2)<.12 and ly>=4) or (abs(ly-2)<.12 and lx>=4)) and int(gx+gy)%2==0
                    curb=(abs(lx-3.9)<.14 and ly>=4) or (abs(ly-3.9)<.14 and lx>=4)
                    ch='=' if lane else ('-' if curb else ('.' if (int(gx*3)+int(gy*3))%4==0 else ' '))
                    col=GOLD if lane else DIM
                else: ch=',' if (int(gx*4)+int(gy*4))%3==0 else '.'; col=NEON if world.matrix else STEEL
                f.pixel(ix,row,ch,col,t)
        for d,b,axis in trace(world,x,y,dx,dy):
            ident,height,color=b
            top=int(horizon-(height-eye)*vf/d); bottom=int(horizon+eye*vf/d)
            hit=(y+dy*d) if axis==0 else (x+dx*d)
            for row in range(max(0,top),min(h,bottom+1)):
                z=eye+(horizon-row)*d/vf
                floor=z%1.25; stripe=hit%1.0
                edge=stripe<.12 or stripe>.9
                lit=(int(hit*2)+int(z*2)+ident)%5!=0
                if row==top: ch='_'
                elif edge: ch='|' if d<30 else ':'
                elif floor<.14: ch='-'
                elif .28<floor<.95 and .2<stripe<.8 and lit: ch='O' if d<10 else ('+' if d<24 else '.')
                else: ch=':' if axis==0 else '.'
                if world.matrix and lit and ch in 'O+.': ch='10'[(ix+row+ident+int(world.tick*3))%2]
                col=(NEON if ch in '10' and d<23 else DIM) if world.matrix else (color if ch in 'O+_|' else (STEEL if d<25 else DIM))
                f.pixel(ix,row,ch,col,d)
    def project(px,py,pz):
        rx,ry=px-x,py-y; d=rx*ca+ry*sa
        if d<.25: return None
        return int(w/2+(-rx*sa+ry*ca)*focal/d),int(horizon-(pz-eye)*vf/d),d
    def sprite(px,py,pz,art,c,scale):
        p=project(px,py,pz)
        if not p: return
        sx,sy,d=p
        desired=max(1,min(h-2,round(scale*vf/d)))
        width=max(len(s) for s in art); cols=max(2,round(desired*width/len(art)*.85))
        for j in range(desired):
            line=art[min(len(art)-1,j*len(art)//desired)].ljust(width)
            for i in range(cols):
                source=min(width-1,i*width//cols); ch=line[source]
                if ch!=' ': f.pixel(sx-cols//2+i,sy-desired+j,ch,c,d-.03)
                elif line[:source].strip() and line[source+1:].strip() and j < desired*.70:
                    f.pixel(sx-cols//2+i,sy-desired+j,' ',c,d-.03)
    for key,name,nx,ny,c in NODES:
        p=project(nx,ny,.45)
        if p:
            sx,sy,d=p
            if d<32:
                # Hologram node appears in the street of its actual world coordinates.
                for j,s in enumerate((f'[{key}]','\\|/','-+-','/|\\')):
                    for i,ch in enumerate(s): f.pixel(sx-len(s)//2+i,sy-4+j,ch,c,d-.04)
                if d<13:
                    for i,ch in enumerate(name): f.pixel(sx-len(name)//2+i,sy-5,ch,c,d-.04)
    for e in world.entities:
        ex,ey=world.location(e); k=e['kind']; art=ANDROID if k=='ANDROID' else DRONE if k=='DRONE' else MECH
        sprite(ex,ey,2.7 if k=='DRONE' else 0,art,WHITE if k=='MECH' else GOLD,1.8 if k!='MECH' else 2.4)
    if not world.first or world.camera:
        sprite(world.x,world.y,0,MECH,NEON if world.matrix else CYAN,2.5)
    return f


def minimap(world,w=25,h=13):
    # Full-city geospatial grid, with 3x6 world units per character.
    rows=[]
    for j in range(h):
        row=[]
        for i in range(w):
            x,y=(i+.5)*SIZE/w,(j+.5)*SIZE/h
            row.append(' ' if road(x,y) else ('#' if world.cell(x,y) else '.'))
        rows.append(row)
    def place(x,y,label):
        i,j=min(w-1,int(x*w/SIZE)),min(h-1,int(y*h/SIZE)); rows[j][i]=label
    if world.rsi:
        route,_,_=mission_route(world)
        for x,y in route: place(x+.5,y+.5,'+')
    for key,name,x,y,c in NODES: place(x,y,key)
    for e in world.entities: place(*world.location(e),'o')
    place(world.x,world.y,'@')
    return [''.join(r) for r in rows]


def compose(world,w,h):
    panel=29 if w>=100 else 0; vw=w-panel
    view=render(world,vw,h-5)
    frame=Frame(w,h)
    title=('XUNIA // MATRIX CITY [NQ]  |  ' if world.matrix else 'XUNIA // MATRIX CITY [NORMAL]  |  ')+(CAMS[world.camera-1][0]+' [VIRTUAL CCTV]' if world.camera else 'CL1 / '+('FIRST PERSON' if world.first else 'THIRD PERSON'))
    frame.text(0,0,title[:w],CYAN)
    for j,row in enumerate(view.ch):
        for i,ch in enumerate(row): frame.pixel(i,j+1,ch,view.co[j][i])
    if panel:
        sx=vw+1
        for j in range(1,h-4): frame.text(vw,j,'|',DIM)
        frame.text(sx,1,'CITY // 72 x 72',CYAN)
        for j,row in enumerate(minimap(world,w=25,h=max(4,min(13,h-14)))):
            frame.text(sx,j+2,row,NEON if world.matrix else STEEL)
        my=max(4,min(13,h-14))+3
        for j,(key,name,*_) in enumerate(NODES):
            if my+j<h-4: frame.text(sx,my+j,key+' '+name,GOLD if key in world.collected else CYAN)
        if my+5<h-4: frame.text(sx,my+5,'@ PILOT o ROBOT + ROUTE' if world.rsi else '@ PILOT  o ROBOT',WHITE)
        if my+7<h-4:
            frame.text(sx,my+7,'DIRECTION TO NODE',CYAN)
            target=next((n for n in NODES if n[0] not in world.collected and n[0] in 'NQ'), NODES[2])
            angle=(math.atan2(target[3]-world.y,target[2]-world.x)-world.yaw+math.pi)%TAU-math.pi
            direction='AHEAD' if abs(angle)<.25 else ('TURN RIGHT' if angle>0 else 'TURN LEFT')
            frame.text(sx,my+8,f'{target[0]} {direction} {math.hypot(target[2]-world.x,target[3]-world.y):.1f}',GOLD)
        if my+10<h-4:
            frame.text(sx,my+10,'ROBOT NETWORK',CYAN)
            for k,e in enumerate(world.entities):
                if my+11+k<h-4: frame.text(sx,my+11+k,e['id']+' / SIM',NEON)
    target=world.nearest(); d=math.hypot(target[2]-world.x,target[3]-world.y)
    status=f'GRID {world.x:05.1f},{world.y:05.1f} | N[{"+" if "N" in world.collected else " "}] Q[{"+" if "Q" in world.collected else " "}] | LINKED {world.deliveries} | NEAR {target[0]} {d:.1f}'
    frame.text(0,h-4,status[:w],GOLD)
    frame.text(0,h-3,world.log[-1][:w],NEON)
    frame.text(0,h-2,'WASD move | arrows rotate/move | E interact | M Matrix | V view | 0-4 CCTV'[:w],WHITE)
    frame.text(0,h-1,'R RSI lab | F map | I ontology | B pilot | Q quit // OFFLINE SIM'[:w],DIM)
    return frame


def check():
    w=World(); a=compose(w,130,42); assert len(a.lines())==42 and all(len(s)==130 for s in a.lines())
    assert sum(c!=' ' for r in a.lines() for c in r)>800
    assert len({tuple(render_from(w,i).lines()) for i in range(5)})==5
    w.camera=0; w.matrix=False; before=render(w,95,35).lines(); w.matrix=True; assert before!=render(w,95,35).lines()
    old=(w.x,w.y); w.move(.8); assert old!=(w.x,w.y)
    blocked=next((x,y) for y in range(SIZE) for x in range(SIZE) if w.grid[y][x]); assert not w.free(blocked[0]+.5,blocked[1]+.5)
    for key in 'NQC':
        node=next(n for n in NODES if n[0]==key); w.x,w.y=node[2:4]; w.interact()
    assert w.deliveries==1 and not w.collected and w.samples==2 and len(w.audit)==1
    assert math.isclose(sum(x*x for x in w.audit[0]['samples']['N']['embedding']),1)
    assert math.isclose(sum(x*x for x in w.audit[0]['samples']['Q']['amplitudes']),1)
    p=w.location(w.entities[0]); w.update(.5); assert p!=w.location(w.entities[0])
    assert '@' in ''.join(minimap(w))
    w.rsi=rsi_optimize(w)
    assert w.rsi['promoted'] and w.rsi['final']<w.rsi['baseline']
    assert all(a['train']>=b['train'] for a,b in zip(w.rsi['history'],w.rsi['history'][1:]))
    route,_,_=mission_route(w)
    assert route and all(p in passable(w) for p in route)
    assert len(route)==len(route_search(passable(w),route[0],route[-1],1.0)[0])
    assert '+' in ''.join(minimap(w,72,36))
    print('PASS: RSI candidate generation, train/validation/final test, optimal route guard, map overlay')
    print('PASS: ASCII geometry, five cameras, matrix overlay, movement, ontology mission, robot telemetry, map')


def render_from(w,i):
    w.camera=i; return render(w,92,32)


def ui(scr):
    import curses
    try: curses.curs_set(0)
    except curses.error: pass
    scr.keypad(True); scr.timeout(65)
    if curses.has_colors():
        curses.start_color()
        try: curses.use_default_colors(); bg=-1
        except curses.error: bg=curses.COLOR_BLACK
        palette=[curses.COLOR_GREEN,curses.COLOR_WHITE,curses.COLOR_CYAN,curses.COLOR_YELLOW,curses.COLOR_MAGENTA,curses.COLOR_BLUE,curses.COLOR_WHITE,curses.COLOR_WHITE]
        for i,col in enumerate(palette,1):
            if i<curses.COLOR_PAIRS: curses.init_pair(i,col,bg)
    w=World(); last=time.monotonic(); full=False; inspect=False; lab=False
    def out(row,col,s,color):
        try:
            attr=curses.color_pair(color) if curses.has_colors() and color<curses.COLOR_PAIRS else 0
            if color==DIM: attr|=curses.A_DIM
            elif color in (CYAN,NEON,GOLD,PINK): attr|=curses.A_BOLD
            scr.addstr(row,col,s,attr)
        except curses.error: pass
    while True:
        now=time.monotonic(); w.update(min(now-last,.2)); last=now
        h,ww=scr.getmaxyx(); ww-=1
        scr.erase()
        if h<18 or ww<60: out(0,0,'Resize terminal to at least 61 x 18; Q quits.',WHITE)
        elif lab and w.rsi:
            out(0,0,'XUNIA // RSI SINGULARITY LAB | VERIFIED POLICY SEARCH',CYAN)
            lines=rsi_lines(w.rsi)
            if h<25:
                lines=['GENERATE -> VALIDATE -> ACCEPT OR RETAIN','',
                       f"Withheld test: {w.rsi['baseline']} -> {w.rsi['final']} search expansions",
                       f"Path steps: {w.rsi['steps']} (unchanged)",
                       f"Policy weight: {w.rsi['weight']:.3f}",
                       'Result: '+('PROMOTED' if w.rsi['promoted'] else 'BASELINE RETAINED'),
                       '','GEN  CANDIDATES  TRAIN EXPANSIONS  DECISION']+[f"{g['generation']:02d}   {g['candidates']}           {g['train']:6d}           "+('ACCEPT' if g['accepted'] else 'RETAIN') for g in w.rsi['history']]+['','Classical route optimization; no LLM training.']
            for i,line in enumerate(lines[:h-2]):
                out(i+1,0,line[:ww],GOLD if 'BEFORE' in line or 'AFTER' in line else NEON)
            out(h-1,0,'R return  |  B city  |  F route map  |  Q quit',WHITE)
        elif inspect:
            out(0,0,'XUNIA // NQ ONTOLOGY INSPECTOR  |  I to return',CYAN)
            lines=['  [NeuralSample]----.', '                    +----[CL1]----[AuditEvent]', "  [QuantumSample]---'",'',
                   'N : '+str(w.inventory.get('N',{}).get('embedding','No carried sample')),
                   'Q : '+str(w.inventory.get('Q',{}).get('amplitudes','No carried sample')),
                   '', 'Validated links: '+str(w.deliveries),
                   'Simulated objects only. N is an illustrative normalized vector.',
                   'Q is a two-qubit Bell-state vector. No physical hardware.']
            if w.audit:
                r=w.audit[-1]; lines+=['','LATEST RECORD '+r['id']]+r['edges']
            for i,line in enumerate(lines[:h-2]): out(i+1,0,line[:ww],NEON)
        elif full:
            out(0,0,'XUNIA // CITY MAP  |  F or B to return',CYAN)
            mw=min(ww-2,100); mh=min(h-3,36)
            for i,s in enumerate(minimap(w,mw,mh)): out(i+1,0,s,NEON)
            out(h-1,0,'@ pilot   o robot   N Neural   Q Quantum   C CL1   O Ontology   X Cloud',GOLD)
        else:
            f=compose(w,ww,h)
            for j,row in enumerate(f.ch):
                i=0
                while i<ww:
                    c=f.co[j][i]; end=i+1
                    while end<ww and f.co[j][end]==c: end+=1
                    out(j,i,''.join(row[i:end]),c); i=end
        scr.refresh(); k=scr.getch()
        if k in (ord('q'),ord('Q'),27): return
        if (lab or inspect or full) and k in (ord('w'),ord('W'),ord('a'),ord('A'),ord('s'),ord('S'),ord('d'),ord('D'),curses.KEY_UP,curses.KEY_DOWN,curses.KEY_LEFT,curses.KEY_RIGHT,ord('e'),ord('E')): continue
        if k in (ord('w'),ord('W'),curses.KEY_UP): w.move(.65)
        elif k in (ord('s'),ord('S'),curses.KEY_DOWN): w.move(-.65)
        elif k in (ord('a'),ord('A')): w.move(side=-.65)
        elif k in (ord('d'),ord('D')): w.move(side=.65)
        elif k==curses.KEY_LEFT: w.yaw-=.13
        elif k==curses.KEY_RIGHT: w.yaw+=.13
        elif k in (ord('e'),ord('E')): w.interact()
        elif k in (ord('m'),ord('M')): w.matrix=not w.matrix
        elif k in (ord('v'),ord('V')): w.first=not w.first; w.camera=0; full=False; inspect=False; lab=False
        elif k in (ord('f'),ord('F')): full=not full; inspect=False; lab=False
        elif k in (ord('i'),ord('I')): inspect=not inspect; full=False; lab=False
        elif k in (ord('r'),ord('R')):
            lab=not lab; full=False; inspect=False
            if lab and w.rsi is None:
                scr.erase(); out(0,0,'RSI // Testing bounded candidate policies...',CYAN); scr.refresh()
                w.rsi=rsi_optimize(w); w.nav_cache=None
                w.log.append('RSI: verified route policy ready. F shows route.' if w.rsi['promoted'] else 'RSI: baseline retained.')
        elif k in (ord('b'),ord('B')): w.camera=0; full=False; inspect=False; lab=False
        elif ord('0')<=k<=ord('4'): w.camera=k-ord('0'); full=False; inspect=False; lab=False


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--self-test',action='store_true'); p.add_argument('--rsi-benchmark',action='store_true'); p.add_argument('--preview',action='store_true'); p.add_argument('--normal',action='store_true',help='show normal palette in preview'); a=p.parse_args()
    if a.self_test: check(); return
    if a.rsi_benchmark: print('XUNIA // RSI SINGULARITY LAB'); print('\n'.join(rsi_lines(rsi_optimize(World())))); return
    if a.preview:
        w=World(); w.matrix=not a.normal; print('\n'.join(compose(w,132,43).lines())); return
    import curses
    try: curses.wrapper(ui)
    except KeyboardInterrupt: pass

if __name__=='__main__': main()
