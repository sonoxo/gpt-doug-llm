'use strict';
const T=THREE,$=s=>document.querySelector(s),V=T.Vector3,scene=new T.Scene(),camera=new T.PerspectiveCamera(55,1,.45,16000);
const renderer=new T.WebGLRenderer({antialias:true}),canvas=renderer.domElement;
document.body.append(canvas);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
const sun=new T.DirectionalLight(0xffdfb2,1.6),ambient=new T.HemisphereLight(0xfff5eb,0x827889,.88);
sun.position.set(600,350,-800);sun.castShadow=true;
Object.assign(sun.shadow.camera,{left:-850,right:850,top:850,bottom:-850,near:1,far:2400});
sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.35;
scene.add(sun,ambient);scene.fog=new T.FogExp2(0xf5d6bc,.00083);
const light={value:.5};
const sky=new T.Mesh(new T.SphereGeometry(10000,40,24),new T.ShaderMaterial({
 side:T.BackSide,depthWrite:false,uniforms:{day:light},
 vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',
 fragmentShader:`varying vec3 p;uniform float day;
 float hash(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.54);}
 float noise(vec2 p){vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);}
 void main(){vec3 d=normalize(p);float y=max(0.,d.y);
 vec3 horizon=mix(vec3(.11,.14,.25),vec3(1.,.84,.71),min(day*2.,1.));
 vec3 col=mix(horizon,vec3(.16,.44,.7)*day,pow(min(y*1.45,1.),.52));
 vec2 uv=d.xz/(y+.04)*1.5;float n=0.,a=.5;
 for(int i=0;i<6;i++){n+=a*noise(uv);uv=uv*2.12+3.;a*=.51;}
 col=mix(col,vec3(.96,.94,.91)*(.2+day),smoothstep(.47,.79,n)*smoothstep(0.,.17,y));
 float s=distance(d,normalize(vec3(.48,day*.24,-1.)));
 col+=vec3(1.,.7,.36)*min(day*2.,1.)*(.32*exp(-4.*s)+.7*exp(-22.*s)+1.-smoothstep(.019,.022,s));
 gl_FragColor=vec4(col,1.);}`
}));
scene.add(sky);
let world,cars=[],roads=[],mode=0,yaw=0,pitch=0,clock=0,seed=43,focus=0;
function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const buttons=[...document.querySelectorAll('nav button')];
function setMode(m){
 mode=m;buttons.slice(0,4).forEach((b,i)=>b.classList.toggle('active',i===m));
 if(!m){yaw=.42;pitch=.38}
 if(m===2){const r=roads.reduce((a,b)=>a.a.lengthSq()<b.a.lengthSq()?a:b);camera.position.set(r.a.x,2.4,r.a.z);yaw=Math.atan2(r.dir.x,-r.dir.z);pitch=-.08}
 if(m===3)focus=(focus+1)%Math.max(cars.length,1)
}
function cycle(){
 light.value=light.value===.5?0:light.value===0?1:.5;
 let l=light.value;
 $('#time').textContent=l===0?'Night':l===1?'Day':'Sunset';
 scene.fog.color.setHex(l===0?0x1c253f:l===1?0xcce0ed:0xf5d6bc);
 sun.intensity=l*1.75+.13;sun.position.y=150+l*650;ambient.intensity=.25+l*.9;
 sun.color.setHex(l===1?0xfffffa:0xffd5a2);
 ambient.color.setHex(l===0?0x8199d9:0xfff5eb);
}
buttons.forEach((b,i)=>b.onclick=i===4?cycle:()=>setMode(i));
function sample(){
 const blocks=[],paths=[];
 for(let i=-10;i<=10;i++){
  paths.push([Array.from({length:21},(_,k)=>[i*87,(k-10)*93]),true],[Array.from({length:21},(_,k)=>[(k-10)*87,i*93]),true]);
  for(let j=-10;j<10&&i<10;j++){
   const tall=Math.exp(-.068*(i*i+j*j));
   for(let n=0;n<4;n++){
    let x=i*87+9+n%2*36,z=j*93+10+(n>>1)*38,w=20+rand()*14,d=22+rand()*13;
    let h=6+rand()*24+tall*(20+rand()**4*230);
    blocks.push([[[x,z],[x+w,z],[x+w,z+d],[x,z+d],[x,z]],h]);
   }
  }
 }
 return {roads:paths,blocks,photos:[],source:'Demo'};
}
function material(color){return new T.MeshStandardMaterial({color,roughness:.78,side:T.DoubleSide})}
function add(geo,mat,cast=false){
 const mesh=new T.Mesh(geo,mat);mesh.castShadow=cast;mesh.receiveShadow=true;world.add(mesh);return mesh;
}
function build(data){
 if(world){scene.remove(world);world.traverse(o=>{if(o.geometry){o.geometry.dispose();o.material.map?.dispose();o.material.dispose()}})}
 world=new T.Group();scene.add(world);cars=[];roads=[];seed=123;
 const ground=add(new T.PlaneGeometry(20000,20000),material(data.source==='Demo'?0x416e80:0x738174));
 ground.rotation.x=-Math.PI/2;ground.position.y=-1;
 if(!data.photos.length){
  const base=add(new T.PlaneGeometry(1760,1890),material(0x60665d));base.rotation.x=-Math.PI/2;base.position.y=-.25;
 }
 data.photos.forEach((p,i)=>{
  const mat=new T.MeshPhongMaterial({map:p.texture,transparent:true,depthWrite:false});
  const tile=add(new T.PlaneGeometry(p.size,p.size),mat);
  tile.rotation.x=-Math.PI/2;tile.position.set(p.x,-.2+i*.08,p.z);tile.renderOrder=i-4;
 });
 const pos=[],uv=[],colors=[],indices=[],roofUV=[];
 const photo=data.photos[data.photos.length-1];
 function face(pts,c,u=0,v=0){
  const k=pos.length/3;
  pts.forEach((p,i)=>{
   if(photo&&v===0&&pts.length===3)roofUV.push(.5+(p[0]-photo.x)/photo.size,.5-(p[2]-photo.z)/photo.size);
   else roofUV.push(-1,-1);
   pos.push(...p);colors.push(...c);uv.push(i===1||i===2?u:0,i>=2?v:0)});
  indices.push(k,k+1,k+2);if(pts.length===4)indices.push(k,k+2,k+3)
 }
 function block(ring,h){
  const poly=ring.slice(0,-1).map(([x,y])=>new T.Vector2(x,-y));
  if(poly.length<3)return;
  if(!T.ShapeUtils.isClockWise(poly))poly.reverse();
  const c=new T.Color([0x77818a,0x506371,0x9a8875,0xb7a995,0x87929a,0x566b76,0x858383][Math.floor(rand()*7)]).toArray();
  poly.forEach((p,i)=>{
   let q=poly[(i+1)%poly.length];
   face([[p.x,0,p.y],[q.x,0,q.y],[q.x,h,q.y],[p.x,h,p.y]],c,Math.max(1,Math.round(p.distanceTo(q)/2.4)),Math.max(1,Math.round(h/3.55)))
  });
  for(const tri of T.ShapeUtils.triangulateShape(poly,[]))face(tri.reverse().map(i=>[poly[i].x,h,poly[i].y]),c.map(v=>v*1.2+.04))
 }
 for(const [ring,h] of data.blocks){
  block(ring,h);
  if(h>16&&ring.length===5){
   let x=0,y=0;for(const p of ring.slice(0,4)){x+=p[0]/4;y+=p[1]/4}
   block(ring.map(([a,b])=>[x+(a-x)*.38,y+(b-y)*.38]),h+2+rand()*3)
  }
 }
 const nodes=new Map();
 function node(p){let k=p.x.toFixed(1)+','+p.z.toFixed(1);if(!nodes.has(k))nodes.set(k,[]);return nodes.get(k)}
 for(const [path,motor] of data.roads){
  for(let i=1;i<path.length;i++){
   const a=new V(path[i-1][0],0,-path[i-1][1]),b=new V(path[i][0],0,-path[i][1]);
   let len=a.distanceTo(b);if(len<.5)continue;
   const dir=b.clone().sub(a).normalize(),side=new V(-dir.z,0,dir.x);
   function strip(w,y,c,off=0){
    face([[a,-w],[b,-w],[b,w],[a,w]].map(([p,f])=>[p.x+side.x*(f+off),y,p.z+side.z*(f+off)]),c)
   }
   if(motor){
    strip(5.8,0,[.26,.25,.24]);strip(4.2,.04,[.067,.073,.082]);strip(.075,.08,[.72,.59,.31]);
    for(const sign of [-1,1]){
     strip(.08,.08,[.7,.7,.68],sign*3.8);
     let r={a:sign===1?a:b,b:sign===1?b:a,len,dir:dir.clone().multiplyScalar(sign),side:side.clone().multiplyScalar(sign),lane:[]};
     roads.push(r);node(r.a).push(r)
    }
   }else if(!data.photos.length)strip(1,0,[.39,.36,.32]);
  }
 }
 const geo=new T.BufferGeometry();
 for(const [name,arr,n] of [['position',pos,3],['color',colors,3],['uv',uv,2],['roofCoords',roofUV,2]])geo.setAttribute(name,new T.Float32BufferAttribute(arr,n));
 geo.setIndex(indices);geo.computeVertexNormals();
 const mat=material(0xffffff);mat.vertexColors=true;
 mat.onBeforeCompile=s=>{
  s.uniforms.day=light;
  s.uniforms.aerial={value:photo?.texture||null};
  s.vertexShader='attribute vec2 roofCoords;varying vec2 roof;varying vec2 facade;\n'+s.vertexShader.replace('#include <uv_vertex>','#include <uv_vertex>\nfacade=uv;roof=roofCoords;');
  s.fragmentShader='uniform sampler2D aerial; varying vec2 roof; uniform float day; varying vec2 facade;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
   if(roof.x>0.&&roof.y>0.&&roof.x<1.&&roof.y<1.){
    vec4 sampleColor=texture2D(aerial,roof);
    diffuseColor.rgb=mix(diffuseColor.rgb,sampleColor.rgb,sampleColor.a*.88);
   }
   vec2 pane=fract(facade);
   if(pane.x>.13&&pane.x<.89&&pane.y>.22&&pane.y<.9){
    float r=fract(sin(dot(floor(facade),vec2(31.27,67.11)))*48932.);
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.055,.109,.165)+.1*r,.79);
    if(r>.71+day*.29)totalEmissiveRadiance+=vec3(1.,.68,.32)*(.78-day*.7);
   }`)
 };
 add(geo,mat,true);
 roads.sort((a,b)=>b.len-a.len);
 const usable=roads.filter(r=>r.len>10).length,count=Math.min(200,usable);
 const fleet=new T.InstancedMesh(new T.BoxGeometry(1.85,1.45,4.3),new T.MeshStandardMaterial(),count);
 fleet.castShadow=true;fleet.frustumCulled=false;world.add(fleet);
 const body=new T.Object3D();
 const glass=new T.InstancedMesh(new T.BoxGeometry(1.62,.55,2.38),new T.MeshStandardMaterial({color:0x293844}),count);
 glass.frustumCulled=false;world.add(glass);
 const lamps=new T.InstancedMesh(new T.BoxGeometry(.34,.23,.14),new T.MeshBasicMaterial({color:0xfff2c9}),count*2);
 lamps.frustumCulled=false;world.add(lamps);
 for(let i=0;i<count;i++){
  const r=roads[Math.floor(i*usable/count)],car={r,d:rand()*r.len,v:6+rand()*7};cars.push(car);r.lane.push(car);
  fleet.setColorAt(i,new T.Color([0xdadad9,0xf3ad32,0x8f291a,0x23324a,0x242329][i%5]))
 }
 world.userData.tick=dt=>cars.forEach((c,i)=>{
  let {r,d}=c;
  let gap=r.lane.reduce((n,t)=>t.d>d?Math.min(n,t.d-d):n,100);
  let next=node(r.b),red=next.length>2&&(Math.floor(clock/6)%2===(Math.abs(r.dir.x)>.7?1:0));
  let step=Math.min(c.v*dt,Math.max(0,gap-6),red?Math.max(0,r.len-d-4):100);
  c.d+=step;
  if(c.d>=r.len){
   let free=next.filter(t=>!t.lane.some(o=>o.d<6)&&(next.length===1||t.b.distanceTo(r.a)>.1));
   if(free.length){
    r.lane.splice(r.lane.indexOf(c),1);c.d-=r.len;r=c.r=free[Math.floor(rand()*free.length)];r.lane.push(c)
   }else c.d=r.len
  }
  body.position.copy(r.a).addScaledVector(r.dir,c.d).addScaledVector(r.side,2);body.position.y=.84;
  body.rotation.y=Math.atan2(r.dir.x,r.dir.z);body.updateMatrix();fleet.setMatrixAt(i,body.matrix);
  body.position.y=1.59;body.updateMatrix();glass.setMatrixAt(i,body.matrix);
  body.position.y=.86;body.position.addScaledVector(r.dir,2.15).addScaledVector(r.side,-.64);
  body.updateMatrix();lamps.setMatrixAt(i*2,body.matrix);
  body.position.addScaledVector(r.side,1.28);body.updateMatrix();lamps.setMatrixAt(i*2+1,body.matrix);
  if(i===0)fleet.instanceMatrix.needsUpdate=glass.instanceMatrix.needsUpdate=lamps.instanceMatrix.needsUpdate=true
 });
 buttons[2].disabled=buttons[3].disabled=!count;
 setMode(0)
}
const keys=new Set();
onkeydown=e=>{if(e.target.tagName!=='INPUT'){keys.add(e.code);if(e.code==='KeyR')setMode(0)}};
onkeyup=e=>keys.delete(e.code);onblur=()=>keys.clear();
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);document.activeElement.blur();if(mode!==2)setMode(1)};
canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){yaw+=e.movementX*.004;pitch=T.MathUtils.clamp(pitch+e.movementY*.004,-1.45,1.5)}};
canvas.onwheel=e=>{setMode(1);camera.position.y=T.MathUtils.clamp(camera.position.y-e.deltaY*.52,2,3200)};
let scale=1,frames=0,elapsed=0;
onresize=()=>{renderer.setPixelRatio(Math.min(1.6,devicePixelRatio)*scale);renderer.setSize(innerWidth,innerHeight);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix()};
onresize();
let prev=performance.now();
function render(t){
 const raw=Math.max(0,(t-prev)/1000),dt=Math.min(.1,raw);prev=t;clock+=dt;
 world.userData.tick(dt);
 if(keys.size&&mode!==2)setMode(1);
 const p=camera.position;
 if(!mode){
  yaw+=dt*.034;p.set(-Math.sin(yaw)*670,325,Math.cos(yaw)*670)
 }else if(mode===3){
  const c=cars[focus%cars.length];p.copy(c.r.a).addScaledVector(c.r.dir,c.d-12).addScaledVector(c.r.side,2);p.y=6;
  yaw=Math.atan2(c.r.dir.x,-c.r.dir.z);pitch=.22
 }else{
  const v=dt*(mode===2?6:Math.max(25,p.y*.6));
  const x=(keys.has('KeyD')-keys.has('KeyA'))*v,z=(keys.has('KeyW')-keys.has('KeyS'))*v;
  p.x+=Math.cos(yaw)*x+Math.sin(yaw)*z;p.z+=Math.sin(yaw)*x-Math.cos(yaw)*z;
 }
 camera.rotation.set(-pitch,-yaw,0,'YXZ');sky.position.copy(p);
 renderer.render(scene,camera);
 frames++;elapsed+=raw;
 if(elapsed>=1){
  let fps=frames/elapsed;
  $('#info').textContent='NQ SWARM   /   '+cars.length+' SIM CARS   •   '+Math.round(p.y)+' M   •   '+Math.round(fps)+' FPS';
  let s=Math.max(.65,Math.min(1,scale+(fps<28?-.1:fps>52?.05:0)));
  if(s!==scale){scale=s;onresize()}frames=elapsed=0
 }
 requestAnimationFrame(render)
}
build(sample());$('#err').hidden=true;requestAnimationFrame(render);
const input=$('input'),log=$('#log');
async function search(q){return (await fetch('cities?q='+encodeURIComponent(q))).json()}
input.oninput=async()=>{
 const q=input.value,places=await search(q);
 if(input.value===q)$('#places').replaceChildren(...places.map(([,n])=>new Option(n,n)))
};
input.onfocus=()=>input.select();
$('form').onsubmit=async e=>{
 e.preventDefault();const button=$('form button');if(button.disabled)return;
 button.disabled=true;input.blur();
 try{
  const q=input.value.trim(),places=await search(q);
  const hit=places.find(([,n])=>n===q)||places[0];
  if(!q||!hit){log.textContent='Choose a city from the search results.';return}
  log.textContent='Loading streets and imagery for '+hit[1]+'…';
  const data=await (await fetch('map?id='+hit[0])).json();
  if(data.error){log.textContent=data.error;return}
  if(!data.photos.length&&!data.roads.length&&!data.blocks.length)throw Error('No data');
  await Promise.all(data.photos.map(async p=>{p.texture=await new T.TextureLoader().loadAsync(p.url);p.texture.anisotropy=4}));
  build(data);
  $('#city').textContent=hit[1];
  log.textContent=data.source+' • '+data.photos.length+' image layers • '+data.blocks.length+' buildings • '+data.roads.length+' ways';
  $('#credit').textContent='GeoNames • © OpenStreetMap contributors • Estimated heights / simulated traffic'+(data.source.startsWith('EOX')?' • EOxCloudless https://cloudless.eox.at by EOX IT Services GmbH (modified Copernicus Sentinel data 2016 & 2017) CC BY 4.0':'')
 }catch{log.textContent='Map unavailable • Previous scene retained'}
 finally{button.disabled=false}
};
