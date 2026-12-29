const $=id=>document.getElementById(id),v=$('view'),c=v.getContext('2d'),pi=Math.PI,T=pi*2,{sin,cos,abs,min,max}=Math,gold='#ffe194',aqua='#63fffa',rose='#ff87ca',white='#effaff',ink='#101330'
let W,H,F,h,x=0,z=0,y=2.55,yaw=0,t=0,mode='',near,seed=77,keys={},bots=[],objects=[],done=new Set,active=null,seq=[],pos=0,clock=0,sound
function rand(){seed=seed*16807%2147483647;return seed/2147483647}
function grad(a,b,...cols){let g=c.createLinearGradient(0,a,0,b);cols.forEach((k,i)=>g.addColorStop(i/(cols.length-1),k));return g}
function box(x,y,w,h,k){c.fillStyle=k;c.fillRect(x,y,w,h)}
function dot(x,y,r,k,b=r){c.beginPath();c.ellipse(x,y,r,b,0,0,T);c.fillStyle=k;c.fill()}
function ring(x,y,r,k,w=1,b=r){c.beginPath();c.ellipse(x,y,r,b,0,0,T);c.strokeStyle=k;c.lineWidth=w;c.stroke()}
function line(x,y,u,v,k,w=1){c.strokeStyle=k;c.lineWidth=w;c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke()}
function tri(x,y,w,b,k){c.fillStyle=k;c.beginPath();c.moveTo(x,y);c.lineTo(x-w,y+b);c.lineTo(x+w,y+b);c.fill()}
function glow(x,y,r,k){let g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,k);g.addColorStop(1,k.slice(0,7)+'00');dot(x,y,r,g)}
function add(X,Z,s,f,n){let o={x:X,z:Z,s,f,n};objects.push(o);return o}
function castle(){
glow(0,-74,126,'#ffa7fd66')
function tower(X,Y,w,r){
c.save();c.translate(X,Y)
let g=c.createLinearGradient(-w,0,w,0);['#382268','#9074db','#ffe1ba','#be81bf','#6146ab','#30205b'].forEach((k,i)=>g.addColorStop(i/5,k))
box(-w,0,2*w,-Y,g)
for(let j=3;j<-Y-3;j+=14){box(-w-1,j,2*w+2,2,'#573770');box(-w-1,j,2*w+2,.7,gold)
for(let i=-1;i<=1;i++){let a=i*w*.56;dot(a,j+6,w*.126,ink,3.7);box(a-w*.085,j+5,.17*w,5,gold);glow(a,j+7,5,'#ffb62bbb')}}
tri(0,-r,w*1.28,r,'#1b2469');tri(-w*.22,-r*.79,w*.72,r*.79,'#4251b6')
for(let i=1;i<7;i++)line(-w*i*.21,-r+i*r/6,w*i*.21,-r+i*r/6,i==6?gold:'#9788ff',.8)
line(0,-r-10,0,-r,gold,.8);tri(4,-r-9,4,3,rose);dot(0,-r,1.3,white);glow(0,-r,6,gold);c.restore()}
tower(0,-100,12,48)
for(let s of [-1,1]){tower(s*24,-78,8,33);tower(s*43,-56,9,29);tower(s*59,-38,7,24);tower(s*13,-60,8,30)}
box(-50,-29,100,29,grad(-29,0,'#ca8de6','#492984'))
for(let i=-45;i<=45;i+=6){box(i,-33,4,5,gold);dot(i,-15,1.6,gold,6)}
for(let s of [-1,1])tower(s*31,-41,9,22)
tower(0,-46,16,25);dot(0,-34,9,ink);ring(0,-34,9,gold,1.5);line(0,-34,4,-37,gold);line(0,-34,0,-41,gold)
dot(0,-6,11,gold,15);box(-11,-6,22,6,gold);glow(0,-9,29,'#ffbc54cc')
}
function wheel(){
for(let a of [-1,1]){line(0,-65,a*32,0,ink,6);line(0,-65,a*32,0,rose,2)}
c.save();c.translate(0,-65);c.rotate(t*.16)
for(let r of [18,48,54])ring(0,0,r,r==48?aqua:rose,1.5)
for(let i=0;i<24;i++){c.rotate(T/24);let k=[rose,aqua,gold][i%3];line(0,0,0,-54,k,.65);line(0,-54,13,-46,gold,.7);dot(0,-54,3.5,ink);dot(0,-54,2.5,k);glow(0,-54,8,k+'88')}
dot(0,0,8,gold);glow(0,0,18,gold);c.restore()}
function carousel(){
dot(0,-3,60,ink,7);box(-6,-60,12,60,gold)
for(let i=0;i<14;i++){let a=i*T/14+t*.55,X=52*sin(a),Y=-18+cos(a)*6+sin(a*3)*4;line(X,-48,X,Y,gold,1);dot(X,Y,7,i%2?aqua:rose,4);dot(X+4,Y-4,3,white)}
tri(0,-78,62,34,'#c52673');for(let i=-5;i<=5;i++){c.beginPath();c.moveTo(0,-78);c.lineTo(i*11,-44);c.lineTo(i*11+5,-44);c.fillStyle=gold;c.fill()}
box(-62,-44,124,6,ink);for(let i=-60;i<=60;i+=5){dot(i,-41,1.4,gold);glow(i,-41,5,'#ffaf3a88')}glow(0,-78,13,gold)}
function bot(o){
let k=done.has(o)?'#71ffad':o.k
dot(0,0,21,'#05051a77',4);c.save();c.translate(0,-29+sin(t*2+o.i)*3)
glow(0,6,23,k+'99');dot(0,0,12,grad(-10,12,white,'#7c7ba1',ink),15)
for(let s of [-1,1]){dot(s*15,2+sin(t*4)*3,4,white,8);dot(s*20,-19,4,k,7)}
line(0,-33,4,-41,white,1);dot(4,-41,2,k);glow(4,-41,7,k)
dot(0,-19,21,grad(-35,-5,white,'#a6badb','#554971'),16);dot(0,-18,17,ink,11)
for(let a of [-7,7]){dot(a,-18,2.4,k,abs(sin(t*1.4))<.08?.6:5);glow(a,-18,7,k+'88')}
dot(0,3,4,ink);dot(0,3,2,k);c.restore()}
let palace=add(0,85,.29,castle,'Aurora Palace'),orbit=add(-38,60,.29,wheel,'Orbit Wheel'),spin=add(38,55,.21,carousel,'Sun Carousel')
;[[-3,10,'Pip',aqua],[-27,43,'Vega',rose],[28,40,'Sol',gold],[2,63,'Echo','#bfadff']].forEach(([X,Z,n,k],i)=>bots.push(Object.assign(add(X,Z,.032,bot,n),{i,k,X,Z})))
function lamp(){box(-1.3,-52,2.6,52,ink);box(-3,-7,6,7,ink);tri(0,-62,6,7,ink);box(-4,-55,8,10,gold);glow(0,-50,22,'#ffad3877');dot(0,-50,3,white,5)}
function tree(o){box(-2,-40,4,40,ink);for(let j=0;j<4;j++)tri(0,-65+j*11,10+j*3,29,['#275069','#194056','#112943','#101835'][j]);for(let j=0;j<22;j++){let X=sin(j*32)*(.5*j+2),Y=-53+j*2;dot(X,Y,.85,gold);if(j%3==0)glow(X,Y,4,'#ffc25877')}}
for(let s of [-1,1])for(let j=0;j<10;j++){add(7*s,8+j*7,.085,lamp);if(j<4||j>7)add(10*s,10+j*7,.09,tree)}
for(let i=0;i<165;i++){let a=rand()*T;add(65*sin(a),43+67*cos(a),.11+rand()*.23,tree)}
for(let i=0;i<100;i++){let X=(rand()-.5)*110,Z=rand()*95;if(abs(X)>16&&abs(Z-42)>15&&abs(Z-60)>14)add(X,Z,rand()*.07+.04,tree)}
let stars=Array.from({length:620},()=>[rand()*4,rand(),rand()*1.5]),sparks=Array.from({length:100},()=>[rand()*T,rand()**.45])
function sky(){
box(0,0,W,H,grad(0,h,'#080e32','#302274','#ac4d99','#ffb579'))
for(let [u,b,r] of stars){let X=((u-yaw*.16+12)%1)*W;dot(X,b*h,r,'#ffffff88')}
let moon=W*.76-yaw*F*.4;glow(moon,H*.21,92,'#ffdfae55');dot(moon,H*.21,H*.037,'#fff1ca')
for(let j=0;j<(mode==='show'?9:3);j++){
let p=(t*.42+j*.32)%1,k=[gold,rose,aqua][j%3],X=W*(.5+sin(j*47+Math.floor(t*.42+j*.32)*3+1)*.36),Y=h*(.19+.29*abs(cos(j*18)))
c.globalAlpha=(1-p)**1.4;for(let [a,r] of sparks){let R=H*.21*r*Math.sqrt(p);line(X+R*cos(a),Y+R*sin(a)+p*p*44,X+R*cos(a)*.87,Y+R*sin(a)*.87+p*p*39,k,1.5)}c.globalAlpha=1}
for(let i=0;i<W;i+=3){let u=i/F+yaw;box(i,h,3,-H*(.06+.04*sin(u*17)+.022*cos(u*36)+.015*sin(u*230)),'#463366')}
box(0,h,W,H-h,grad(h,H,'#783473','#382461','#100f2a'))
for(let a=-60;a<=60;a+=3)line(W/2,h,W/2+a*F/y,H,'#fa9bf329',1)
for(let i=0;i<80;i++){let b=h+F*y/(i*2+2-z%2);if(b>h&&b<H)line(0,b,W,b,'#ffc7ff32')}
}
function project(o){
let a=o.x-x,b=o.z-z,d=b*cos(yaw)+a*sin(yaw)
o.d=d;o.u=W/2+F*(a*cos(yaw)-b*sin(yaw))/d;o.v=h+F*y/d;o.r=F*o.s/d
}
function draw(o){
let {u:U,v:V,r:R}=o
if((o===orbit&&mode==='wheel')||(o===spin&&mode==='spin')||o.d<1||U+R*95<0||U-R*95>W)return
c.save();c.translate(U,V);c.scale(R,R)
if(o.f!==bot){c.save();c.scale(1,-.66);c.globalAlpha=.16;o.f(o);c.restore()}
o.f(o);c.restore()
if(o.f===bot&&o.d<30){c.fillStyle=white;c.font='bold 13px system-ui';c.textAlign='center';c.fillText(o.n+(done.has(o)?' ✓':'  ◆'),U,V-77*R-9)}
}
function tone(f){if(!sound)return;let a=sound.createOscillator(),g=sound.createGain();a.connect(g);g.connect(sound.destination);a.frequency.value=f;g.gain.value=.08;g.gain.exponentialRampToValueAtTime(.001,sound.currentTime+.27);a.start();a.stop(sound.currentTime+.28)}
$('sound').onclick=()=>{if(sound){sound.close();sound=null}else sound=new AudioContext();$('sound').textContent=sound?'Sound on':'Sound off';tone(640)}
function travel(o){mode='';y=2.55;yaw=0;x=o?o.x:0;z=o?o.z-(o.f===bot?7:22):0;panel.close();keys={}}
const panel=$('panel')
function menu(title,body,actions){
keys={};panel.replaceChildren();let a=document.createElement('h2');a.textContent=title;panel.append(a,body,document.createElement('p'))
for(let [name,fn] of actions.concat([['Close',()=>panel.close()]])){let b=document.createElement('button');b.textContent=name;b.onclick=fn;panel.append(b)}
if(!panel.open)panel.showModal()}
function mapOpen(){menu('Park map','Choose a destination to travel there.',[...bots,orbit,spin,palace].map(o=>[o.n+(done.has(o)?'   ✓ online':''),()=>travel(o)]).concat([['Restart quest',()=>{done.clear();active=null;travel()}]]))}
$('map').onclick=mapOpen;$('home').onclick=()=>travel()
function ride(m){mode=m;clock=t;panel.close();keys={}}
$('fly').onclick=()=>mode==='air'?travel():ride('air')
function puzzle(o){
let names=['◆  Cyan','●  Coral','▲  Gold']
seq=Array.from({length:o.i+3},()=>Math.floor(Math.random()*3));pos=0
function show(note){
menu('Repair '+o.n,note+'  '+seq.map((j,i)=>i<pos?'✓':names[j].split(' ')[0]).join('   '),names.map((n,j)=>[n,()=>{
if(seq[pos]!==j){tone(129);pos=0;show('Try again from the left.');return}
tone(450+j*120);if(++pos<seq.length)show('Match in order.');else{done.add(o);menu(o.n+' online',['I light the avenue.','I maintain the wheel.','I power the carousel.','I run the palace lights.'][o.i],[[done.size===4?'Launch fireworks':'Find next robot',()=>done.size===4?ride('show'):travel(bots.find(b=>!done.has(b)))],['Follow me',()=>{active=o;panel.close()}]])}
}]))}
show('Match in order.')}
function interact(o=near){
if(mode){travel(mode==='wheel'?orbit:mode==='spin'?spin:null);return}
if(!o){travel(bots.find(b=>!done.has(b))||palace);return}
if(o===palace){if(done.size===4)ride('show');else mapOpen()}
else if(o===orbit||o===spin)ride(o===orbit?'wheel':'spin')
else if(!done.has(o))puzzle(o)
else{active=active===o?null:o;panel.close()}}
$('act').onclick=()=>interact()
onkeydown=e=>{if(panel.open)return;let k=e.key.toLowerCase();keys[k]=1;if(e.repeat)return;if(k==='e')interact();if(k==='m')mapOpen();if(k==='escape')travel()}
onkeyup=e=>keys[e.key.toLowerCase()]=0;onblur=()=>keys={}
for(let b of document.querySelectorAll('[data-k]')){b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);keys[b.dataset.k]=1};b.onlostpointercapture=()=>keys[b.dataset.k]=0}
let drag
v.onpointerdown=e=>{drag=[e.clientX,e.clientY,yaw];v.setPointerCapture(e.pointerId)}
v.onpointermove=e=>{if(drag&&!mode)yaw=drag[2]-(e.clientX-drag[0])*.005}
v.onpointerup=e=>{if(drag&&abs(e.clientX-drag[0])<6&&!mode){let o=objects.findLast(o=>o.n&&o.d>1&&abs(e.clientX-o.u)<max(24,o.r*(o.f===bot?22:57))&&e.clientY<o.v&&e.clientY>o.v-o.r*(o.f===bot?80:140));if(o){if(o.d>13&&o.f===bot)travel(o);else interact(o)}}drag=null}
function size(){W=innerWidth;H=innerHeight;let p=min(devicePixelRatio,2,3200/W);v.width=W*p;v.height=H*p;c.setTransform(p,0,0,p,0,0);F=min(H*1.02,W*.87)}
onresize=size;size()
let last=0
function frame(ms){
let dt=min(.05,(ms-last)/1000);last=ms;t+=dt;let a=t-clock;h=.63*H
if(mode==='air'){x=54*sin(a*.17);z=47-54*cos(a*.17);yaw=-a*.17;y=27;h=.30*H}
else if(mode==='wheel'){x=-38+15*sin(a*.24);y=19-15*cos(a*.24);z=60;yaw=1.22;h=.32*H}
else if(mode==='spin'){x=38+9*sin(a*.46);z=55+9*cos(a*.46);yaw=a*.46;y=4+sin(a*2);h=.62*H}
else if(mode==='show'){x=0;z=14;yaw=0;y=2.55;h=.79*H}
else if(!panel.open){let d=dt*(keys.shift?14:7),u=(+!!keys.w-!!keys.s)*d,b=(+!!keys.d-!!keys.a)*d;yaw+=dt*1.6*(!!keys.arrowright-!!keys.arrowleft);x=max(-55,min(55,x+u*sin(yaw)+b*cos(yaw)));z=max(-12,min(99,z+u*cos(yaw)-b*sin(yaw)))}
sky();near=null;let best=1e6
for(let o of bots){let follow=active===o&&!mode,dx=(follow?x+3*cos(yaw)+5*sin(yaw):o.X+sin(t*.4+o.i)*2)-o.x,dz=(follow?z+5*cos(yaw)-3*sin(yaw):o.Z+cos(t*.5+o.i))-o.z;o.x+=dx*dt*2;o.z+=dz*dt*2}
for(let o of objects){project(o);let D=Math.hypot(x-o.x,z-o.z);if(o.n&&D<(o.f===bot?13:26)&&D<best){near=o;best=D}}
objects.sort((a,b)=>b.d-a.d);objects.forEach(draw)
for(let [u,b,r] of stars){let X=u%1*W,Y=h+b*(H-h);box(X,Y,r*6,.8,'#ffd6df32')}
let g=c.createRadialGradient(W/2,H/2,H*.25,W/2,H/2,max(W,H)*.68);g.addColorStop(0,'#01041900');g.addColorStop(1,'#030720aa');box(0,0,W,H,g)
$('act').textContent=mode?'Exit view':near===palace?done.size===4?'Start finale':'Find robots':near===orbit||near===spin?'Ride '+near.n:near?(done.has(near)?active===near?'Dismiss ':'Call ':'Repair ')+near.n:done.size===4?'Go to palace':'Find robot'
$('fly').textContent=mode==='air'?'Land':'Flyover'
let status='<small>ROBOT CREW　'+done.size+' / 4</small><br>'+(done.size===4?'Palace finale ready':'Restore the park crew')
if($('task').innerHTML!==status)$('task').innerHTML=status
$('msg').textContent=({air:'Sky tour',wheel:'Orbit Wheel',spin:'Sun Carousel',show:'✦  Starfall finale  ·  All systems online'})[mode]||(active?active.n+' is following you':'')
requestAnimationFrame(frame)}
requestAnimationFrame(frame)
