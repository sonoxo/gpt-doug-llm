// Offline Starfall renderer. One batched city mesh, one dynamic mesh and a sky/ground pass.
(()=>{
 const root=el('roam'),canvas=el('viewport'),gl=canvas.getContext('webgl2',{antialias:true,alpha:false});
 let open=true,city=0,x=-187,z=340,y=154,yaw=.40,pitch=-.32,walk=false,day=true,t=0,sector='',pop=0,bank=0;
 let target=0,score=0,points3=[[0,0],[500,-600],[0,-1200],[-600,-600]];
 const held=new Set(),mod=(v,n)=>((v%n)+n)%n;
 function toggle(active){
  open=active;root.hidden=!active;document.body.classList.toggle('immersed',active);
  held.clear();if(active)playing=false;if(!active){move(year);scrollTo(0,0)}
  else if(city!==+el('place').value){city=+el('place').value;reset()}
 }
 el('atlasBtn').onclick=()=>toggle(false);el('enter').onclick=()=>toggle(true);
 toggle(true);
 if(!gl){toggle(false);el('enter').textContent='Enable WebGL 2 for 3D';return}
 const vertex=`#version 300 es
 precision highp float;
 layout(location=0) in vec3 p;layout(location=1) in vec3 color;layout(location=2) in float kind;
 uniform vec3 eye;uniform mat3 basis;uniform float aspect;uniform bool sky;
 out vec3 pos,tint;flat out float tag;
 void main(){
 tag=kind;tint=color;
 if(sky){vec2 a=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;pos=basis*vec3(a.x*aspect,a.y,1.48);gl_Position=vec4(a,1.,1.);return;}
 pos=p;vec3 q=(p-eye)*basis;
 gl_Position=vec4(q.x*1.48/aspect,q.y*1.48,q.z*1.00005-.32,q.z);
 }`;
 const fragment=`#version 300 es
 precision highp float;
 in vec3 pos,tint;flat in float tag;out vec4 frag;
 uniform vec3 eye;uniform bool sky,day;uniform float time;
 float hash(vec2 p){vec3 a=fract(p.xyx*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
 float noise(vec2 p){vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);}
 void main(){
 vec3 d=normalize(sky?pos:pos-eye),sun=normalize(vec3(.84,.145,-1));
 float glow=max(0.,dot(d,sun)),dist=length(pos-eye);
 vec3 fog=day?mix(vec3(.76,.75,.81),vec3(1.,.76,.53),pow(glow,5.)):vec3(.085,.135,.225);
 vec3 c=tint;float light=day?1.:.26;
 if(sky){
 if(d.y>=-.0001){
 c=mix(fog,day?vec3(.15,.42,.66):vec3(.012,.025,.068),sqrt(clamp(d.y*1.8,0.,1.)));
 vec2 uv=d.xz/max(.035,d.y)*1.7+time*.009;
 float n=noise(uv)*.52+noise(uv*2.4)*.26+noise(uv*5.4)*.14+noise(uv*12.)*.08;
 c=mix(c,day?vec3(.99,.88,.79):vec3(.13,.17,.28),smoothstep(.47,.76,n)*smoothstep(.01,.21,d.y));
 c+=vec3(1.,.75,.41)*(pow(glow,38.)*.34+pow(glow,410.)*.7+smoothstep(.99967,.99977,glow))*light;
 if(!day)c+=step(.998,hash(floor(d.xz*500.)))*.8;
 frag=vec4(c,1);return;}
 dist=eye.y/-d.y;
 vec2 p=eye.xz+d.xz*dist;
 vec2 edge=abs(mod(p+50.,100.)-50.);
 float street=min(edge.x,edge.y),along=edge.x<edge.y?p.y:p.x;
 float grain=hash(floor(p*3.))*.07;
 c=vec3(.38,.41,.42)+grain;
 if(street<10.)c=vec3(.205,.218,.25)+grain;
 if(street<.16||abs(street-4.8)<.12&&mod(along,7.)<3.)c=vec3(.96,.79,.47);
 if(street<9.&&max(edge.x,edge.y)>10.&&max(edge.x,edge.y)<13.&&mod(street,1.2)<.66)c=vec3(.85);
 if(street>14.)c=vec3(.15,.30,.215)+grain;
 if(p.x>100.&&p.x<400.&&abs(mod(p.y+300.,600.)-300.)>11.){
 float wave=noise(p*vec2(.25,1.9)+time*.75);
 c=mix(vec3(.046,.22,.29),vec3(.33,.51,.58),wave*.75)+vec3(1.,.63,.29)*pow(max(0.,dot(reflect(d,vec3(0,1,0)),sun)),24.)*wave;
 }
 c*=light;
 }else{
 c*=light;
 if(tag==1.||tag==2.){
 float u=tag==1.?pos.x:pos.z;
 vec2 pane=vec2(u*.44,pos.y*.29);
 vec2 g=fract(pane);
 float r=hash(floor(pane));
 if(g.x>.105&&g.y>.17&&g.y<.94){
 c=mix(c,vec3(.25,.44,.59)*light,.48)+vec3(.27,.23,.22)*light*(r*.4+.6*pow(glow,5.));
 if(r>.84)c=day?vec3(.91,.75,.54):vec3(1.,.72,.34)*(.55+.45*r);
 }else if(g.y<.06)c*=.56;
 }
 if(tag==3.)c=tint;
 if(tag==4.)c*=.8+.24*hash(floor(pos.xz*2.));
 }
 c=mix(c,fog,1.-exp(-pow(dist*.00072,1.5)));
 frag=vec4(c,1.);
 }`;
 const program=gl.createProgram();
 for(const [kind,src] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
  const s=gl.createShader(kind);gl.shaderSource(s,src);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));gl.attachShader(program,s)
 }
 gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);
 const U=name=>gl.getUniformLocation(program,name),fixed=gl.createBuffer(),moving=gl.createBuffer();
 let mesh=[],count=0,obstacles=[];
 function quad(a,b,c,d,col,k=0){
  for(const v of [a,b,c,a,c,d])mesh.push(v[0],v[1],v[2],col[0],col[1],col[2],k)
 }
 function box(X,Z,w,l,h,col,k=0,base=0){
  const a=X-w/2,b=X+w/2,m=Z-l/2,n=Z+l/2,H=h+base;
  const A=[a,base,m],B=[b,base,m],C=[b,base,n],D=[a,base,n],E=[a,H,m],F=[b,H,m],G=[b,H,n],J=[a,H,n];
  const shade=f=>k===3?col:col.map(v=>v*f);
  quad(A,B,F,E,shade(1.1),k);quad(C,D,J,G,shade(.63),k);
  quad(D,A,E,J,shade(.78),k===1?2:k);quad(B,C,G,F,shade(1.25),k===1?2:k);
  quad(E,F,G,J,shade(1.36),k===1?4:k)
 }
 function rand(i,j){return mod(Math.sin(i*17.29+j*91.713+city*8.51)*18991,1)}
 function build(cx,cz,era){
  mesh=[];obstacles=[];
  for(let i=cx-17;i<=cx+17;i++)for(let j=cz-17;j<=cz+17;j++){
   if(i>=1&&i<4)continue;
   const a=i*100,b=j*100,r=rand(i,j),near=Math.hypot(i-cx,j-cz)<5;
   const park=r<.13||i===-1&&j%6===0;
   const peak=Math.exp(-((i+3)**2+mod(j+10,22)**2)*.044)+Math.exp(-((i-6)**2+(j+3)**2)*.08);
   if(!park){
    for(let n=0;n<4;n++){
     const X=a+31+n%2*38,Z=b+31+(n>>1)*38,q=rand(i*4+n,j+8),w=24+q*9;
     const h=(10+q*q*48+peak*(45+r**4*205))*(.75+era*.11);
     const color=r>.57?[.36+q*.24,.33+q*.22,.31+q*.21]:[.24+q*.18,.31+q*.18,.39+q*.15];
     box(X,Z,w,31,h,color,1);if(near)obstacles.push([X,Z,w/2+1,16.5,h]);
     if(near||h>74){
      box(X,Z,w*.72,22,h*.13,color,1,h);
      box(X+3,Z,7,8,3,[.43,.44,.48],0,h*1.13);
      if(h>120)box(X,Z,.9,.9,21,[.73,.72,.69],0,h*1.13);
     }
     if(near)quad([X-w/2,.02,Z-15],[X+w/2,.02,Z+15],[X+w/2-15,.02,Z+31],[X-w/2-15,.02,Z+1],[.13,.16,.19])
    }
   }
   if(near){
    for(let n=0;n<(park?32:6);n++){
     const X=a+(park?15+rand(i+n,j)*70:12+n*15),Z=b+(park?15+rand(i,j+n)*70:13);
     box(X,Z,.5,.5,4,[.25,.19,.15]);box(X,Z,4,4,4+r*3,[.09,.27+rand(n,i)*.15,.19],4,3);
    }
    for(let n=0;n<3;n++){box(a+10,b+20+n*30,.26,.26,7,[.15,.19,.22]);box(a+9,b+20+n*30,2.4,.6,.4,[1,.82,.5],3,7)}
   }
  }
  for(let j=Math.round(cz/6)-3;j<=Math.round(cz/6)+3;j++){
   for(let side of [-10,10]){
    const Z=j*600+side;
    for(let X of [165,335])box(X,Z,5,4,60,[.74,.39,.22]);
    for(let i=0;i<60;i++){
     const X=100+i*5,h=6+51*(Math.min(Math.abs(X-250),Math.abs(X-420),Math.abs(X-80))/85)**2;
     box(X,Z,.36,.36,h,[.65,.36,.25]);box(X,Z,5.3,.7,1,[.83,.45,.25],0,h)
    }
   }
  }
  count=mesh.length/7;upload(fixed,gl.STATIC_DRAW);mesh=[]
 }
 function upload(buf,usage){gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(mesh),usage)}
 function render(buf,n){
  gl.bindBuffer(gl.ARRAY_BUFFER,buf);
  for(let i=0;i<3;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,i===2?1:3,gl.FLOAT,false,28,i*12)}
  gl.drawArrays(gl.TRIANGLES,0,n)
 }
 function traffic(cx,cz){
  mesh=[];
  for(let i=cx-5;i<=cx+5;i++)for(let j=0;j<12+Math.min(18,pop/260);j++){
   const sign=j%2?1:-1,offset=mod(rand(i,j)*1000+t*sign*13,1000)-500;
   const across=j%4<2,X=across?cx*100+offset:i*100+sign*3,Z=across?(i-cx+cz)*100-sign*3:cz*100+offset;
   if(X>100&&X<400&&Math.abs(Z-Math.round(Z/600)*600)>10)continue;
   const paint=[[.92,.32,.16],[.9,.9,.92],[.08,.14,.22],[.97,.72,.25]][j%4];
   box(X,Z,across?4.8:2,across?2:4.8,1,paint);box(X,Z,across?2.6:1.8,across?1.8:2.6,.7,[.1,.2,.29],0,1);
   box(X+(across?2.42*sign:0),Z+(across?0:2.42*sign),across?.1:1.7,across?1.7:.1,.22,[1,.92,.63],3,.6)
  }
  const [a,b]=points3[target];box(a,b,1,1,70,[1,.73,.31],3);
  upload(moving,gl.DYNAMIC_DRAW)
 }
 function land(){
  walk=!walk;
  if(walk){x=Math.round(x/100)*100;if(x>100&&x<400)x=100;y=2.1;pitch=0;yaw=0}
  else{y=140;pitch=-.32}
 }
 function reset(){walk=false;x=-187;z=340;y=154;yaw=.40;pitch=-.32;target=0;score=0;sector=''}
 const actions={KeyF:land,KeyR:reset,KeyN:()=>day=!day,KeyM:()=>toggle(false),KeyT:()=>move(year===limit?0:year+100)};
 addEventListener('keydown',e=>{if(!open||e.ctrlKey||e.metaKey||e.altKey)return;held.add(e.code);if(!e.repeat&&actions[e.code])actions[e.code]()});
 addEventListener('keyup',e=>held.delete(e.code));addEventListener('blur',()=>held.clear());
 canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId);
 canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){yaw+=e.movementX*.004;pitch=clamp(pitch-e.movementY*.004,-1.32,1.17)}};
 canvas.onwheel=e=>{if(!walk)y=clamp(y-e.deltaY*.28,5,900)};
 el('landBtn').onclick=land;el('nightBtn').onclick=actions.KeyN;el('century').onclick=actions.KeyT;el('recenter').onclick=reset;
 for(const b of root.querySelectorAll('[data-key]')){
  b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);held.add(b.dataset.key)};
  b.onlostpointercapture=()=>held.delete(b.dataset.key)
 }
 let lastFrame=0;
 function frame(now){
  requestAnimationFrame(frame);const dt=Math.min(.08,(now-lastFrame)/1000);lastFrame=now;
  if(!open||document.hidden)return;t+=dt;
  const scale=Math.min(1.5,1600/innerWidth,devicePixelRatio);
  if(canvas.width!==Math.round(innerWidth*scale)||canvas.height!==Math.round(innerHeight*scale)){
   canvas.width=Math.round(innerWidth*scale);canvas.height=Math.round(innerHeight*scale);gl.viewport(0,0,canvas.width,canvas.height)
  }
  const k=v=>+held.has(v),turn=k('ArrowRight')-k('ArrowLeft');
  yaw+=turn*dt*1.4;pitch=clamp(pitch+(k('ArrowUp')-k('ArrowDown'))*dt,-1.32,1.17);
  const s=Math.sin(yaw),c=Math.cos(yaw),u=Math.sin(pitch),v=Math.cos(pitch);
  const speed=dt*(walk?6:85)*(k('ShiftLeft')?2.6:1);
  const a=(k('KeyW')-k('KeyS'))*speed,b=(k('KeyD')-k('KeyA'))*speed;
  function clear(X,Z){return !(X>100&&X<400&&Math.abs(Z-Math.round(Z/600)*600)>10)&&!obstacles.some(([i,j,w,l])=>Math.abs(X-i)<w&&Math.abs(Z-j)<l)}
  const X=x+a*s+b*c,Z=z-a*c+b*s;
  if(!walk||clear(X,z))x=X;if(!walk||clear(x,Z))z=Z;
  if(!walk)y=clamp(y+(k('KeyE')-k('KeyQ'))*100*dt,5,900);
  const cx=Math.round(x/100),cz=Math.round(z/100),local=data[year].cities[city];
  pop=local.p;const era=Math.min(6,Math.floor(local.t)+Math.floor(pop/2000));
  const key=[cx,cz,era,city].join('/');
  if(key!==sector){build(cx,cz,era);sector=key}
  if(!walk)for(const [i,j,w,l,h] of obstacles)if(Math.abs(x-i)<w&&Math.abs(z-j)<l)y=Math.max(y,h*1.13+6);
  const dx=points3[target][0]-x,dz=points3[target][1]-z,distance=Math.hypot(dx,dz);
  if(distance<24){score++;target=(target+1)%points3.length}
  const angle=Math.atan2(dx,-dz)-yaw;
  el('bearing').style.transform='rotate('+angle+'rad)';
  el('routeText').textContent=['Harbor','East bank','North pier','Gardens'][target]+'　'+Math.round(distance)+' m　·　'+score+' reached';
  el('landBtn').textContent=walk?'Fly':'Land';el('nightBtn').textContent=day?'Night':'Sunrise';
  el('location').textContent=ports[city][0];el('readout').textContent='YEAR '+fmt(year)+'　 /　 '+fmt(pop)+' RESIDENTS　 /　 '+fmt(y)+' M';
  gl.uniformMatrix3fv(U('basis'),false,[c,0,s,-s*u,v,c*u,s*v,u,-c*v]);
  gl.uniform3f(U('eye'),x,y,z);gl.uniform1f(U('aspect'),canvas.width/canvas.height);
  gl.uniform1i(U('day'),day);gl.uniform1f(U('time'),t);gl.uniform1i(U('sky'),1);
  gl.disable(gl.DEPTH_TEST);gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.bindVertexArray(null);for(let n=0;n<3;n++)gl.disableVertexAttribArray(n);
  gl.drawArrays(gl.TRIANGLES,0,3);gl.uniform1i(U('sky'),0);gl.enable(gl.DEPTH_TEST);
  render(fixed,count);traffic(cx,cz);render(moving,mesh.length/7)
 }
 move(0);requestAnimationFrame(frame)
})();
