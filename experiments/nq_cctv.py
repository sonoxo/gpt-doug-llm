"""Four virtual CCTV viewpoints of one local EMPIRE world. No external cameras."""
import argparse
import datetime
import time
import nq_geospatial as geo
import nq_embodiment as e

CAMERAS=(('01 CENTRAL', (11,5.5), -.60,1.0),
         ('02 CARGO WEST',(5,4),.55,2.1),
         ('03 EAST CORRIDOR',(14,5),-1.0,2.0),
         ('04 LOGISTICS DOCK',(20,9),.80,2.4))


def feed(world,index,w,h,phase=0):
    name,center,yaw,zoom=CAMERAS[index]
    return geo.scene(world,w,h,yaw,zoom,False,phase,center=center)


def mosaic(world,w,h,phase=0):
    cw=(w-3)//2; ch=(h-3)//2
    if cw<20 or ch<8:raise ValueError('Viewport too small')
    frames=[feed(world,i,cw,ch,phase) for i in range(4)]
    rows=[]; colors=[]
    for base in (0,2):
        rows.append(CAMERAS[base][0].ljust(cw)+' | '+CAMERAS[base+1][0].ljust(cw))
        colors.append([6]*len(rows[-1]))
        for a,b,ma,mb in zip(frames[base].lines(),frames[base+1].lines(),frames[base].m,frames[base+1].m):
            rows.append(a+' | '+b);colors.append(ma+[0,6,0]+mb)
        if base==0:rows.append('-'*len(rows[-1]));colors.append([6]*len(rows[-1]))
    return rows,colors


def check():
    w=e.World(); frames=[feed(w,i,72,25) for i in range(4)]
    assert len({tuple(f.lines()) for f in frames})==4
    assert all(len(f.lines())==25 and all(len(r)==72 for r in f.lines()) for f in frames)
    assert all(sum(c!=' ' for r in f.lines() for c in r)>100 for f in frames)
    assert w.move(1,0)
    assert any(f.lines()!=feed(w,i,72,25).lines() for i,f in enumerate(frames))
    rows,colors=mosaic(w,145,51)
    assert len(rows)==51 and all(len(r)==145 for r in rows) and all(len(r)==145 for r in colors)
    print('PASS: distinct camera views, dimensions, scene coverage, shared-world movement, mosaic layout')


def ui(scr):
    import curses
    try:curses.curs_set(0)
    except curses.error:pass
    scr.keypad(True);scr.timeout(120)
    world=e.World(); selected=None; auto=False; phase=0
    if curses.has_colors():
        curses.start_color()
        try:curses.use_default_colors();bg=-1
        except curses.error:bg=curses.COLOR_BLACK
        for i,c in enumerate((curses.COLOR_GREEN,curses.COLOR_WHITE,curses.COLOR_CYAN,curses.COLOR_YELLOW,curses.COLOR_WHITE,curses.COLOR_MAGENTA,curses.COLOR_BLUE),1):
            if i<curses.COLOR_PAIRS:curses.init_pair(i,c,bg)
    def put(y,x,s,attr=0):
        h,w=scr.getmaxyx()
        if 0<=y<h and 0<=x<w-1:
            try:scr.addnstr(y,x,s,w-x-1,attr)
            except curses.error:pass
    while True:
        t=time.perf_counter();h,w=scr.getmaxyx();scr.erase()
        if h>=28 and w>=80:
            width=min(w-1,200);height=min(h-6,64)
            if selected is None:rows,colors=mosaic(world,width,height,phase)
            else:
                f=feed(world,selected,width,height,phase);rows=f.lines();colors=f.m
            for y,(line,mat) in enumerate(zip(rows,colors)):
                x=0
                while x<len(line):
                    m=mat[x];end=x+1
                    while end<len(line) and mat[end]==m:end+=1
                    put(y+2,x,line[x:end],curses.color_pair(m) if curses.has_colors() and m<curses.COLOR_PAIRS else 0);x=end
            stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S UTC')
            put(0,0,'GLASS ONION // NQ CCTV | SIMULATED LIVE VIEW | '+stamp,curses.A_BOLD)
            put(1,0,('ALL CAMERAS' if selected is None else CAMERAS[selected][0])+' | '+world.u.name+' | Energy '+str(world.u.energy)+' | Deliveries '+str(len(world.delivered))+'/2')
            put(h-4,0,'1-4 camera | 0 mosaic | TAB robot | arrows move | I inspect G grip D deliver')
            put(h-3,0,'R auto | A single step | C recharge | Q exit | render %.1f ms'%((time.perf_counter()-t)*1000))
            put(h-2,0,world.msg+' | steps '+str(world.steps)+' | auto '+str(auto))
        else:put(0,0,'Enlarge terminal to 80 x 28; Q exits')
        scr.refresh();k=scr.getch();phase+=.12
        if k in (ord('q'),ord('Q'),27):break
        if 65<=k<=90:k+=32
        if k in (49,50,51,52):selected=k-49
        elif k==48:selected=None
        elif k==9:world.active=(world.active+1)%len(world.units);auto=False
        elif k==ord('r'):auto=not auto
        elif k==ord('a'):auto=False;world.auto_step()
        elif k in (curses.KEY_UP,curses.KEY_DOWN,curses.KEY_LEFT,curses.KEY_RIGHT):
            auto=False;world.move(*{curses.KEY_UP:(0,-1),curses.KEY_DOWN:(0,1),curses.KEY_LEFT:(-1,0),curses.KEY_RIGHT:(1,0)}[k])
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
    if a.preview:print('\n'.join(mosaic(e.World(),145,51)[0]));return
    import curses;curses.wrapper(ui)
if __name__=='__main__':main()
