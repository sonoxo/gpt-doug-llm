/* Original, bounded civilian visual simulation: no sensors, network or actuator access. */
(function(root){
'use strict';
const zones=[
{name:'Pacific coast',code:'PAC',description:'Coastal research habitats, ocean cliffs and weather beacons.',seed:711,base:[.18,.38,.35],stone:[.28,.36,.35],sky:[.53,.74,.82],ridge:[.19,.34,.36]},
{name:'Desert research basin',code:'DSR',description:'A solar research settlement in a warm desert basin.',seed:194,base:[.59,.39,.25],stone:[.53,.31,.20],sky:[.86,.68,.48],ridge:[.55,.35,.26]},
{name:'Alpine observatory',code:'ALP',description:'Snowbound science stations beneath a ring of high peaks.',seed:928,base:[.65,.72,.75],stone:[.31,.43,.49],sky:[.50,.71,.86],ridge:[.42,.55,.63]},
{name:'Orbital habitat',code:'ORB',description:'A fictional orbital life-support campus on a rocky surface.',seed:547,base:[.22,.28,.37],stone:[.27,.35,.46],sky:[.09,.14,.25],ridge:[.21,.28,.40]}
];
const stations=[[-19,-24],[24,-38],[-29,19],[30,26]],R=48,clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mulv=(a,n)=>a.map(v=>v*n),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mulv(a,1/(Math.hypot(...a)||1));
const rng=seed=>()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
function position(state,dx,dz){const x=state.x+dx,z=state.z+dz,r=Math.hypot(x,z);state.x=x*Math.min(1,R/(r||1));state.z=z*Math.min(1,R/(r||1));}
function nearest(s){let i=-1,dist=Infinity;stations.forEach(([x,z],k)=>{const d=Math.hypot(x-s.x,z-s.z);if(d<dist){dist=d;i=k;}});return {i,dist};}
function inspect(s){const n=nearest(s);if(n.dist>6||s.done.has(n.i))return false;s.done.add(n.i);return true;}
function state(){return {zone:0,x:6,z:10,yaw:.12,pitch:-.05,light:0,over:false,done:new Set()};}
function geom(index,detail=1){
 const zone=zones[index],rand=rng(zone.seed),out=[];
 function tri(a,b,c,color){let n=unit(cross(sub(b,a),sub(c,a)));if(n[1]<0&&Math.abs(n[1])>.4)n=mulv(n,-1);for(let p of [a,b,c])out.push(...p,...n,...color);}
 function quad(a,b,c,d,col){tri(a,b,c,col);tri(a,c,d,col);}
 function box(x,y,z,w,h,d,col,angle=0){const c=Math.cos(angle),s=Math.sin(angle),p=[];for(let yy of [-1,1])for(let zz of [-1,1])for(let xx of [-1,1]){let lx=xx*w/2,lz=zz*d/2;p.push([x+lx*c+lz*s,y+yy*h/2,z-lx*s+lz*c]);}for(let face of [[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])quad(...face.map(i=>p[i]),col);}
 function ridge(x,z,r,h,color,segments=8,top=0){let b=[],t=[];for(let k=0;k<segments;k++){let a=2*Math.PI*k/segments,f=.76+rand()*.42;b.push([x+Math.cos(a)*r*f,0,z+Math.sin(a)*r*f]);t.push([x+Math.cos(a)*top,h*(.8+rand()*.22),z+Math.sin(a)*top]);}for(let k=0;k<segments;k++){let j=(k+1)%segments;quad(b[k],b[j],t[j],t[k],color);if(top>0)tri(t[k],t[j],[x,h,z],color);}}
 const elev=(x,z)=>{const r=Math.hypot(x,z);return Math.max(0,r-50)*.025+((Math.sin(x*.26)*Math.cos(z*.19)+Math.sin((x+z)*.43)*.4)*.36)*clamp((r-49)/10,0,1);};
 const step=detail===0?6:4;for(let z=-120;z<120;z+=step)for(let x=-120;x<120;x+=step){let b=zone.base.map(v=>clamp(v*(.89+rand()*.22),0,1));quad([x,elev(x,z),z],[x,elev(x,z+step),z+step],[x+step,elev(x+step,z+step),z+step],[x+step,elev(x+step,z),z],b);}
 // A ring of fictional terrain relief, outside the walkable area.
 for(let j=0;j<36;j++){let a=j*Math.PI/18,r=68+rand()*32,x=Math.sin(a)*r,z=Math.cos(a)*r;
   if(index===0&&x<-45){box(x,.05,z,22,.12,24,[.13,.31,.42]);continue;}
   let h=index===2?18+rand()*32:index===1?8+rand()*15:index===3?4+rand()*10:9+rand()*20;
   ridge(x,z,11+rand()*12,h,zone.ridge,7,index===1?4:0);
   if(index===2)ridge(x,z,5,h+1,[.84,.89,.92],7,0);
 }
 // Paved routes and relief hub.
 const steel=[.32,.41,.47],trim=[.1,.22,.25],mint=[.18,.78,.64];
 box(0,.035,0,12,.07,12,[.22,.29,.31]);box(0,2,-4,6,4,4,steel);box(0,4.15,-4,6.5,.3,4.6,trim);
 box(0,2.6,-1.92,4,.8,.1,[.15,.38,.46]);box(-2.8,1.5,-1.8,.16,2.8,.16,mint);box(2.8,1.5,-1.8,.16,2.8,.16,mint);
 for(let [x,z] of stations){let d=Math.hypot(x,z),a=Math.atan2(x,z);box(x/2,.035,z/2,2.5,.07,d,[.29,.32,.31],a);box(x,.08,z,5,.15,5,[.30,.36,.38]);box(x,1.25,z,2.6,2.5,2.6,steel);box(x,2.7,z,3,.4,3,trim);box(x,3.8,z,.3,2.2,.3,steel);box(x,4.9,z,.8,.6,.8,mint);box(x,1.5,z-1.32,1.6,.36,.1,mint);}
 for(let j=0;j<12;j++){let a=j*Math.PI/6,x=Math.sin(a)*57,z=Math.cos(a)*57,h=3+rand()*4;box(x,h/2,z,4,h,4,steel);box(x,h+.18,z,4.6,.36,4.6,trim);for(let k=1;k<h;k+=1.2)box(x,k,z-2.04,3,.26,.12,[.18,.42,.49]);}
 for(let j=0;j<(detail===0?85:150);j++){let a=rand()*Math.PI*2,r=16+rand()*37,x=Math.sin(a)*r,z=Math.cos(a)*r;if(stations.some(([sx,sz])=>Math.hypot(x-sx,z-sz)<5)||stations.some(([sx,sz])=>Math.abs(x*sz-z*sx)/Math.hypot(sx,sz)<2.5&&x*sx+z*sz>0))continue;
   if(index===0||index===2){let h=2+rand()*4;box(x,h*.25,z,.18,h*.5,.18,[.25,.22,.17]);ridge(x,z,1.3,h,index===0?[.11,.29,.22]:[.19,.35,.31],5,0);}
   else if(index===1)ridge(x,z,.7+rand()*1.3,.5+rand()*1.2,zone.stone,5,0);
   else if(j%4===0){box(x,.7,z,.14,1.4,.14,steel);box(x,1.4,z,1.4,.1,.8,[.11,.30,.50]);}
   else ridge(x,z,.5+rand()*.9,.4+rand()*.9,zone.stone,5,0);
 }
 return new Float32Array(out);
}
const api={zones,stations,R,state,position,nearest,inspect,geom};if(typeof module!=='undefined'&&module.exports){module.exports=api;return;}
const $=id=>document.getElementById(id),canvas=$('world'),map=$('map'),s=state(),keys=new Set();let gl,program,buffer,loc,uniform,detail=1,resolution=1,last=0,slow=0,fast=0,hudTime=0,drag=null,toast='',toastTime=0;
function shader(type,src){let q=gl.createShader(type);gl.shaderSource(q,src);gl.compileShader(q);if(!gl.getShaderParameter(q,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(q));return q;}
function init(){
 gl=canvas.getContext('webgl',{antialias:true,alpha:true,powerPreference:'high-performance'});if(!gl)throw Error('WebGL unavailable');
 program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,`
 attribute vec3 p,n,c;uniform mat4 vp;varying vec3 color,normal,pos;void main(){pos=p;normal=n;color=c;gl_Position=vp*vec4(p,1.0);}`));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,`
 precision mediump float;varying vec3 color,normal,pos;uniform vec3 eye,sky,sun;uniform float ambient;void main(){vec3 N=normalize(normal);float lam=max(.0,dot(N,normalize(sun)));float tex=fract(sin(dot(floor(pos.xz*4.0),vec2(12.9898,78.233)))*4375.5453);vec3 col=color*(ambient+lam*.66)*(.94+tex*.10);float fog=1.0-exp(-length(eye-pos)*.008);gl_FragColor=vec4(mix(col,sky,clamp(fog,0.0,.88)),1.0);}`));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
 loc=['p','n','c'].map(n=>gl.getAttribLocation(program,n));uniform=Object.fromEntries(['vp','eye','sky','sun','ambient'].map(n=>[n,gl.getUniformLocation(program,n)]));gl.enable(gl.DEPTH_TEST);buffer=gl.createBuffer();upload();
}
let skyKey="";let count=0;function upload(){const data=geom(s.zone,detail);count=data.length/9;gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);loc.forEach((l,i)=>{gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,3,gl.FLOAT,false,36,i*12);});}
function matmul(a,b){let m=new Float32Array(16);for(let i=0;i<4;i++)for(let j=0;j<4;j++)for(let k=0;k<4;k++)m[i+j*4]+=a[i+k*4]*b[k+j*4];return m;}
function perspective(aspect){let f=1/Math.tan(Math.PI/6),n=.12,z=245;return new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(z+n)/(n-z),-1,0,0,2*z*n/(n-z),0]);}
function look(eye,target){let z=unit(sub(eye,target)),x=unit(cross([0,1,0],z)),y=cross(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1]);}
function tell(t){toast=t;toastTime=performance.now()+3500;}
function goHome(){s.x=6;s.z=10;s.yaw=.12;s.pitch=-.05;}
function setZone(i){s.zone=i;s.done=new Set();s.over=false;goHome();$('region-title').textContent=zones[i].name;$('description').textContent=zones[i].description;$('camera').setAttribute('aria-pressed','false');$('camera').textContent='Overlook';[...$('region-list').children].forEach((b,k)=>b.setAttribute('aria-pressed',String(k===i)));if(gl)upload();tell('Environment loaded · four inspection stations.');refresh();}
function doScan(){if(inspect(s)){tell(s.done.size===4?'All inspections complete. Select another environment.':'Station verified · '+s.done.size+' / 4');refresh();}}
function refresh(){let n=nearest(s);$('count').textContent=s.done.size+' / 4';$('progress').style.width=(s.done.size*25)+'%';$('distance').textContent=Math.round(n.dist)+' m';$('quality').textContent=Math.round(resolution*100)+'%';$('scan').disabled=n.dist>6||s.done.has(n.i);$('status').textContent=performance.now()<toastTime?toast:n.dist<=6?(s.done.has(n.i)?'Station already verified.':'Station in range · press E or Inspect station'):('Nearest station '+Math.round(n.dist)+' virtual metres · approach to inspect');let ctx=map.getContext('2d'),w=map.width,h=map.height,k=w/110;ctx.clearRect(0,0,w,h);ctx.fillStyle='#102931';ctx.fillRect(0,0,w,h);ctx.strokeStyle='#639a9060';ctx.beginPath();ctx.arc(w/2,h/2,R*k,0,Math.PI*2);ctx.stroke();stations.forEach(([x,z],i)=>{ctx.strokeStyle='#6d9b8c60';ctx.beginPath();ctx.moveTo(w/2,h/2);ctx.lineTo(w/2+x*k,h/2+z*k);ctx.stroke();ctx.fillStyle=s.done.has(i)?'#9ff4d9':'#ebc481';ctx.fillRect(w/2+x*k-4,h/2+z*k-4,8,8);});ctx.fillStyle='white';ctx.beginPath();ctx.arc(w/2+s.x*k,h/2+s.z*k,4,0,Math.PI*2);ctx.fill();ctx.strokeStyle='white';ctx.beginPath();ctx.moveTo(w/2+s.x*k,h/2+s.z*k);ctx.lineTo(w/2+s.x*k+Math.sin(s.yaw)*10,h/2+s.z*k-Math.cos(s.yaw)*10);ctx.stroke();}
function frame(t){let dt=Math.min((t-last)/1000,.05);if(last&&t-last<150){if(t-last>25){slow++;fast=0;}else if(t-last<17){fast++;slow=0;}if(slow>75&&resolution>.55){resolution=Math.max(.55,resolution-.15);slow=0;}if(fast>180&&resolution<1){resolution=Math.min(1,resolution+.1);fast=0;}}last=t;
 let a=(keys.has('d')?1:0)-(keys.has('a')?1:0),b=(keys.has('w')?1:0)-(keys.has('s')?1:0),m=Math.hypot(a,b)||1;position(s,(Math.sin(s.yaw)*b+Math.cos(s.yaw)*a)*9*dt/m,(-Math.cos(s.yaw)*b+Math.sin(s.yaw)*a)*9*dt/m);
 const dpr=Math.min(devicePixelRatio||1,1.6)*resolution,w=Math.max(1,Math.floor(canvas.clientWidth*dpr)),h=Math.max(1,Math.floor(canvas.clientHeight*dpr));if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}gl.viewport(0,0,w,h);
 const sky=zones[s.zone].sky.map((v,i)=>s.light===0?v:s.light===1?v*[.82,.51,.43][i]:v*.17),sun=[[.55,.85,.6],[.9,.35,.45],[-.3,.6,.35]][s.light],eye=s.over?[s.x-Math.sin(s.yaw)*21,27,s.z+Math.cos(s.yaw)*21]:[s.x,2.1,s.z],target=s.over?[s.x,0,s.z]:add(eye,[Math.sin(s.yaw)*Math.cos(s.pitch),Math.sin(s.pitch),-Math.cos(s.yaw)*Math.cos(s.pitch)]);
 if(skyKey!==s.zone+':'+s.light){skyKey=s.zone+':'+s.light;let rgb=a=>'rgb('+a.map(v=>Math.round(v*255)).join(',')+')';let top=rgb(sky.map(v=>v*.40));let horizon=rgb(sky);let glow=s.light===2?'rgba(180,211,255,.48)':s.light===1?'rgba(255,194,117,.85)':'rgba(255,247,216,.85)';canvas.style.background='radial-gradient(circle at 78% 23%, '+glow+' 0%, transparent 12%), linear-gradient('+top+' 0%, '+horizon+' 58%, '+horizon+' 100%)';}gl.clearColor(...sky,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.uniformMatrix4fv(uniform.vp,false,matmul(perspective(w/h),look(eye,target)));gl.uniform3fv(uniform.eye,eye);gl.uniform3fv(uniform.sky,sky);gl.uniform3fv(uniform.sun,sun);gl.uniform1f(uniform.ambient,[.50,.42,.25][s.light]);gl.drawArrays(gl.TRIANGLES,0,count);
 if(t-hudTime>150){refresh();hudTime=t;}requestAnimationFrame(frame);
}
zones.forEach((z,i)=>{let b=document.createElement('button');b.textContent=z.code+' · '+z.name;b.onclick=()=>setZone(i);b.setAttribute('aria-pressed',String(i===0));$('region-list').append(b);});document.querySelectorAll('[data-light]').forEach(b=>b.onclick=()=>{s.light=Number(b.dataset.light);document.querySelectorAll('[data-light]').forEach(e=>e.setAttribute('aria-pressed',String(e===b)));});$('camera').onclick=()=>{s.over=!s.over;$('camera').setAttribute('aria-pressed',String(s.over));$('camera').textContent=s.over?'Field view':'Overlook';};$('reset').onclick=()=>{goHome();tell('Returned to operations hub.');};$('scan').onclick=doScan;
 const keymap={arrowup:'w',arrowdown:'s',arrowleft:'a',arrowright:'d'};addEventListener('keydown',e=>{if(e.target.closest?.('select,input,textarea,[contenteditable]'))return;let k=keymap[e.key.toLowerCase()]||e.key.toLowerCase();if(['w','a','s','d','e'].includes(k)){e.preventDefault();if(k==='e'&&!e.repeat)doScan();else keys.add(k);}});addEventListener('keyup',e=>keys.delete(keymap[e.key.toLowerCase()]||e.key.toLowerCase()));addEventListener('blur',()=>keys.clear());
 document.querySelectorAll('[data-move]').forEach(b=>{b.onpointerdown=e=>{e.preventDefault();keys.add(b.dataset.move);b.setPointerCapture(e.pointerId);};for(let ev of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(ev,()=>keys.delete(b.dataset.move));b.onclick=e=>{if(e.detail===0){const k=b.dataset.move,a=k==='a'?-1:k==='d'?1:0,c=k==='w'?1:k==='s'?-1:0;position(s,(Math.sin(s.yaw)*c+Math.cos(s.yaw)*a)*2,(-Math.cos(s.yaw)*c+Math.sin(s.yaw)*a)*2);refresh();}};});
 canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,id:e.pointerId};canvas.setPointerCapture(e.pointerId);};canvas.onpointermove=e=>{if(drag&&drag.id===e.pointerId){s.yaw+=(e.clientX-drag.x)*.005;s.pitch=clamp(s.pitch-(e.clientY-drag.y)*.005,-1,1);drag.x=e.clientX;drag.y=e.clientY;}};for(let ev of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(ev,()=>drag=null);
 try{init();setZone(0);requestAnimationFrame(frame);}catch(e){$('fallback').classList.add('show');$('status').textContent='3D rendering unavailable';console.error(e);}
})(globalThis);
