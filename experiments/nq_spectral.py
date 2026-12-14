"""NQ SPECTRAL: procedural 3D ASCII skull with carved cavities and depth-tested orbits."""
import argparse
import math
import shutil
import sys
import time

RAMP = " .,:;irsXA253hMHGS#9B&@"
# Ellipsoid tuples: center, radii, material. Coordinates are y-up, camera at negative z.
SOLIDS = [
    ((0,.48,.12),(.92,1.02,.78),'bone'),
    ((0,-.13,-.10),(.78,.65,.65),'bone'),
    ((-.57,-.12,-.29),(.30,.29,.36),'bone'),
    ((.57,-.12,-.29),(.30,.29,.36),'bone'),
    ((-.48,-.65,.01),(.19,.53,.32),'bone'),
    ((.48,-.65,.01),(.19,.53,.32),'bone'),
    ((0,-1.02,-.19),(.55,.24,.45),'bone'),
    ((0,-.53,-.34),(.49,.21,.36),'bone'),
]
for i in range(8):
    x=(i-3.5)*.108
    z=-.69+.36*x*x
    SOLIDS.extend([((x,-.70,z),(.049,.12,.105),'tooth'),
                   ((x,-.88,z+.035),(.049,.10,.10),'tooth')])
VOIDS = [
    ((-.36,.22,-.72),(.29,.27,.39),'cavity'),
    ((.36,.22,-.72),(.29,.27,.39),'cavity'),
    ((0,-.12,-.73),(.145,.23,.30),'cavity'),
    ((0,-.80,-.38),(.42,.055,.36),'cavity'),
]
# small luminous implants inside the eye sockets
SOLIDS.extend([((x,.22,-.48),(.085,.085,.085),'core') for x in (-.36,.36)])


def interval(o,d,shape):
    c,r,_=shape
    u=[(o[i]-c[i])/r[i] for i in range(3)]
    v=[d[i]/r[i] for i in range(3)]
    a=sum(x*x for x in v); b=sum(x*y for x,y in zip(u,v))
    q=b*b-a*(sum(x*x for x in u)-1)
    if q<=0: return None
    h=math.sqrt(q)
    return (-b-h)/a,(-b+h)/a


def hit(o,d):
    events=[]
    for kind,shapes in ((1,SOLIDS),(-1,VOIDS)):
        for shape in shapes:
            if shape[2]=='core': continue
            span=interval(o,d,shape)
            if span:
                events.append((span[0],kind,1,shape))
                events.append((span[1],kind,-1,shape))
    events.sort(key=lambda e:e[0])
    solid=void=0; best=None
    for t,kind,delta,shape in events:
        before=solid>0 and void==0
        if kind==1: solid+=delta
        else: void+=delta
        if not before and solid>0 and void==0 and t>0:
            best=(t,kind,shape); break
    for shape in SOLIDS:
        if shape[2]!='core': continue
        span=interval(o,d,shape)
        if span and span[0]>0 and (best is None or span[0]<best[0]):
            best=(span[0],1,shape)
    return best


def render(w,h,angle,phase,color=False):
    # Orthographic projection; rotate camera into the skull's local coordinates.
    ca,sa=math.cos(angle),math.sin(angle)
    def local(x,y,z): return (ca*x-sa*z,y,sa*x+ca*z)
    d=local(0,0,1)
    scale=min(w/5.8,h/3.2*2)
    chars=[[' ']*w for _ in range(h)]
    depth=[[float('inf')]*w for _ in range(h)]
    rgb=[[(0,0,0)]*w for _ in range(h)]
    for row in range(h):
        y=(h/2-row)*2/scale
        for col in range(w):
            x=(col-w/2)/scale
            o=local(x,y,-5)
            found=hit(o,d)
            if not found: continue
            t,kind,shape=found
            c,r,mat=shape
            p=[o[i]+t*d[i] for i in range(3)]
            n=[kind*(p[i]-c[i])/(r[i]*r[i]) for i in range(3)]
            norm=math.sqrt(sum(v*v for v in n)) or 1
            nx,ny,nz=[v/norm for v in n]
            wx=ca*nx+sa*nz; wz=-sa*nx+ca*nz
            lum=max(0,(-.38*wx+.55*ny-.74*wz))
            edge=(1-abs(wz))**2
            lum=min(1,.10+.78*lum+.16*edge)
            if kind<0: lum*=.27
            if mat=='core': lum=1
            chars[row][col]=RAMP[max(1,int(lum*(len(RAMP)-1)))]
            depth[row][col]=t
            if mat=='core': rgb[row][col]=(255,80,220)
            else: rgb[row][col]=(int(85+150*lum),int(35+195*lum),int(110+140*lum))
    # Three tilted orbital paths in camera space, occluded by skull geometry.
    for j in range(3):
        tilt=(j-1)*.83
        for k in range(800):
            a=k*math.tau/800
            x=1.52*math.cos(a); y=.86*math.sin(a)*math.sin(tilt)
            z=.86*math.sin(a)*math.cos(tilt)
            xx=x*math.cos(j*.7)-y*math.sin(j*.7)
            yy=x*math.sin(j*.7)+y*math.cos(j*.7)
            col=round(w/2+scale*xx); row=round(h/2-scale*yy/2)
            t=z+5
            if 0<=row<h and 0<=col<w and t<depth[row][col]:
                hot=math.cos(a-phase-j*2)>.94
                chars[row][col]='@' if hot else ':+.'[j]
                rgb[row][col]=(255,230,130) if hot else ((35,200,240),(150,90,255),(255,65,170))[j]
                depth[row][col]=t
    if not color: return [''.join(row) for row in chars]
    lines=[]
    for row,colors in zip(chars,rgb):
        line=[]; prev=None
        for ch,c in zip(row,colors):
            if ch!=' ' and c!=prev:
                line.append('\x1b[38;2;%d;%d;%dm'%c); prev=c
            line.append(ch)
        lines.append(''.join(line)+'\x1b[0m')
    return lines


def check():
    a=render(80,32,0,0); b=render(80,32,.4,1)
    if len(a)!=32 or any(len(x)!=80 for x in a) or a==b or sum(c!=' ' for x in a for c in x)<100:
        raise RuntimeError('renderer check failed')
    print('PASS: dimensions, nonempty geometry, rotation-dependent frames')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--animate',action='store_true')
    p.add_argument('--mono',action='store_true')
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--frames',type=int,default=0,help='animation frame limit; 0 until Ctrl-C')
    args=p.parse_args()
    if args.self_test: check(); return
    if args.frames<0: p.error('frames must be nonnegative')
    tty=sys.stdout.isatty()
    if args.animate and not tty: p.error('animation requires a terminal')
    i=0
    try:
        if args.animate: print('\x1b[?1049h\x1b[?25l',end='',flush=True)
        while True:
            size=shutil.get_terminal_size((100,40))
            w=max(20,min(120,size.columns-1)); h=max(10,min(52,size.lines-5))
            start=time.perf_counter()
            frame=render(w,h,.48*math.sin(i*.08),i*.16,tty and not args.mono)
            ms=(time.perf_counter()-start)*1000
            if args.animate: print('\x1b[H\x1b[2J',end='')
            print('GPT-DOUG // NQ SPECTRAL :: 3D ASCII RENDERER'[:w])
            print('\n'.join(frame))
            print(('GEOMETRY ONLY | FRAME %d | %.1f ms | Ctrl-C exit'%(i,ms))[:w],flush=True)
            i+=1
            if not args.animate or (args.frames and i>=args.frames): break
            time.sleep(max(0,.12-(time.perf_counter()-start)))
    except KeyboardInterrupt: pass
    finally:
        if args.animate: print('\x1b[0m\x1b[?25h\x1b[?1049l',end='',flush=True)


if __name__=='__main__': main()
