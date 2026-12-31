// Offline Starfall renderer. One batched city mesh, one dynamic mesh and a sky/ground pass.
(()=>{
 const root=el('roam'),canvas=el('viewport'),gl=canvas.getContext('webgl2',{antialias:false,alpha:false});
 let open=true,city=1,x=-187,z=340,y=154,yaw=.40,pitch=-.32,walk=false,day=true,t=0,sector='',pop=0,bank=0;
 let target=0,score=0,points3=[[0,0],[500,-600],[0,-1200],[-600,-600]];
 const held=new Set(),mod=(v,n)=>((v%n)+n)%n;
 function toggle(active){
  open=active;root.hidden=!active;document.body.classList.toggle('immersed',active);
  held.clear();if(active)playing=false;if(!active){move(year);scrollTo(0,0)}
  else if(city!==+el('place').value){const i=+el('place').value;arrive(i,ports[i].slice(1),ports[i][0],online)}
 }
 el('place').value=1;
 el('atlasBtn').onclick=()=>toggle(false);el('enter').onclick=()=>toggle(true);
 toggle(true);
 if(!gl){toggle(false);el('enter').textContent='Enable WebGL 2 for 3D';return}
 const vertex=`#version 300 es
 precision highp float;
 layout(location=0) in vec3 p;layout(location=1) in vec3 color;layout(location=2) in float kind;
 uniform vec3 eye;uniform mat3 basis;uniform float aspect,lens;uniform bool sky;
 out vec3 pos,tint;flat out float tag;
 void main(){
 tag=kind;tint=color;
 if(sky){vec2 a=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;pos=basis*vec3(a.x*aspect,a.y,lens);gl_Position=vec4(a,1.,1.);return;}
 pos=p;vec3 q=(p-eye)*basis;
 gl_Position=vec4(q.x*lens/aspect,q.y*lens,q.z*1.00005-.32,q.z);
 }`;
 const fragment=`#version 300 es
 precision highp float;
 in vec3 pos,tint;flat in float tag;out vec4 frag;
 uniform vec3 eye;uniform bool sky,day;uniform float time;uniform vec3 mosaicArea,zone;uniform sampler2D imagery;uniform float blur;uniform vec4 breach;
 float hash(vec2 p){vec3 a=fract(p.xyx*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
 float noise(vec2 p){vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);}
 void main(){
 if(blur>0.){
 vec2 uv=gl_FragCoord.xy/vec2(textureSize(imagery,0));
 vec2 ray=uv-.5;vec3 sum=vec3(0.);
 for(int i=0;i<6;i++)sum+=texture(imagery,uv-ray*dot(ray,ray)*blur*float(i)).rgb;
 frag=vec4(sum/6.,1.);return;
 }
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
 if(zone.z>0.)c=vec3(.28,.33,.31)+grain;
 if(mosaicArea.z>0.){
 vec2 uvMap=(p-mosaicArea.xy)/mosaicArea.z;
 if(all(greaterThanEqual(uvMap,vec2(0)))&&all(lessThanEqual(uvMap,vec2(1)))){
 vec4 im=texture(imagery,uvMap);
 float edgeFade=smoothstep(0.,.035,min(min(uvMap.x,uvMap.y),min(1.-uvMap.x,1.-uvMap.y)));
 c=mix(c,im.rgb,im.a*edgeFade);
 }}
 c*=light;
 }else{
 c*=light;
 if(tag==1.||tag==2.){
 if((dist<11.&&eye.y>4.)||(breach.w>0.&&length(pos-breach.xyz)<breach.w))discard;
 float u=tag==1.?pos.x:pos.z;
 vec2 pane=vec2(u*.44,pos.y*.29);
 vec2 g=fract(pane);
 float r=hash(floor(pane));
 if(g.x>.105&&g.y>.17&&g.y<.94){
 c=mix(c,vec3(.25,.44,.59)*light,.48)+vec3(.27,.23,.22)*light*(r*.4+.6*pow(glow,5.));
 if(r>.84)c=day?vec3(.91,.75,.54):vec3(1.,.72,.34)*(.55+.45*r);
 }else if(g.y<.06)c*=.56;
 }
 if(tag==5.){
  vec2 uv=(pos.xz-mosaicArea.xy)/max(1.,mosaicArea.z);
  if(mosaicArea.z>0.&&all(greaterThanEqual(uv,vec2(0)))&&all(lessThanEqual(uv,vec2(1)))){
   vec4 photo=texture(imagery,uv);c=mix(c,photo.rgb*light,photo.a);
  }
  vec3 normal=normalize(cross(dFdx(pos),dFdy(pos)));
  c*=.91+.32*dot(normal*sign(normal.y),sun);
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
  base+=ground(X,Z);const a=X-w/2,b=X+w/2,m=Z-l/2,n=Z+l/2,H=h+base;
  const A=[a,base,m],B=[b,base,m],C=[b,base,n],D=[a,base,n],E=[a,H,m],F=[b,H,m],G=[b,H,n],J=[a,H,n];
  const shade=f=>k===3?col:col.map(v=>v*f);
  quad(A,B,F,E,shade(1.1),k);quad(C,D,J,G,shade(.63),k);
  quad(D,A,E,J,shade(.78),k===1?2:k);quad(B,C,G,F,shade(1.25),k===1?2:k);
  quad(E,F,G,J,shade(1.36),k===1?4:k)
 }
 function rand(i,j){return mod(Math.sin(i*17.29+j*91.713+city*8.51)*18991,1)}
 function build(cx,cz,era){
  mesh=[];obstacles=[];
  if(tiles||geo||dem)terrain(cx,cz);
  if(geo)district();
  if(tiles||geo||dem){count=mesh.length/7;upload(fixed,gl.STATIC_DRAW);mesh=[];return}
  for(let i=cx-13;i<=cx+13;i++)for(let j=cz-13;j<=cz+13;j++){
   if(geo&&Math.hypot(i*100+50-geo.center[0],j*100+50-geo.center[1])<820)continue;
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
      if(h>65)box(X,Z,w*.74,22.3,.62,[.19,.87,1],3,h*1.13);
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
   if(geo&&Math.hypot(250-geo.center[0],j*600-geo.center[1])<870)continue;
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
 const hud=el('fx'),ctx=hud.getContext('2d'),dialog=el('flightPlan');
 const towns=ports.map((p,i)=>Jet.crew(i)),coasts=rings.map(r=>r.map(([lon,lat])=>Jet.vector([lat/100,lon/100])));
 let originLL=ports[city].slice(1),title=ports[city][0],online=false,trip=null,tripTime=0,turn=0;
 let tiles=null,source='',geo=null,mapped='',version=0,refresh=0,cool=0,busy=false;
 const streak=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,streak);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
 const texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4));
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 const localMap=/*LOCAL_MAP*/false;
 let dem=null,landStatus='',retry=0,attempt=0;
 async function request(key,url,ms){
  const response=await fetch(localMap?'map/'+key:url,{signal:AbortSignal.timeout(localMap?Math.max(ms,30000):ms),referrerPolicy:'no-referrer',credentials:'omit'});
  if(!response.ok)throw Error('HTTP '+response.status);
  return response
 }
 async function imageTile(kind,z,col,row){
  const url={
   us:'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/'+[z,row,col].join('/'),
   earth:'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-3857/default/g/'+[z,row,col].join('/')+'.jpg',
   dem:'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/'+[z,col,row].join('/')+'.png'
  }[kind];
  const r=await request([kind,z,col,row].join('/'),url,13000);
  const bitmap=await createImageBitmap(await r.blob(),{colorSpaceConversion:'none'});
  if(bitmap.width!==256||bitmap.height!==256){bitmap.close();throw Error('invalid dimensions')}
  return bitmap
 }
 async function mosaic(center,us,id){
  let error='missing center';
  for(const [provider,zoom] of (us?[['us',15],['earth',13],['earth',12]]:[['earth',13],['earth',12]])){
   const m=Jet.tiles(center,zoom),sheet=document.createElement('canvas');
   sheet.width=sheet.height=768;
   const pen=sheet.getContext('2d');let got=0;
   async function one(i,j){
    const row=m.row+j,col=mod(m.col+i,m.n);
    if(row<0||row>=m.n||id!==version)return;
    const im=await imageTile(provider,zoom,col,row);
    pen.drawImage(im,i*256,j*256);im.close();got++
   }
   try{await one(1,1)}catch(e){error=e.message;continue}
   if(id!==version)return;
   await Promise.all([0,1,2].map(async i=>{
    for(let j=0;j<3;j++)if(i!==1||j!==1)await one(i,j).catch(()=>{})
   }));
   if(id!==version)return;
   const [X,Z]=Jet.project(originLL,center);
   tiles=[X+m.x,Z+m.z,m.size*3];source=(provider==='us'?'USGS aerial':'EOX 2016')+' '+got+'/9';
   gl.bindTexture(gl.TEXTURE_2D,texture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,sheet);
   gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
   sector='';return got===9
  }
  if(id===version)source=(tiles?'Previous imagery':'No imagery')+' ('+error+')';
  return false
 }
 async function elevation(center,id){
  const m=Jet.tiles(center,12),[X,Z]=Jet.project(originLL,center);
  const sheet=document.createElement('canvas');sheet.width=sheet.height=768;
  const pen=sheet.getContext('2d',{willReadFrequently:true});
  try{
   const jobs=[];
   for(let j=0;j<3;j++)for(let i=0;i<3;i++){
    const a=m.x+i*m.size,b=m.z+j*m.size;
    if(a>2600||a+m.size< -2600||b>2600||b+m.size< -2600)continue;
    jobs.push([i,j])
   }
   for(const [i,j] of jobs){
    if(id!==version)return;
    const im=await imageTile('dem',12,mod(m.col+i,m.n),m.row+j);
    pen.drawImage(im,i*256,j*256);im.close()
   }
   if(id!==version)return;
   dem={data:pen.getImageData(0,0,768,768).data,x:X+m.x,z:Z+m.z,scale:256/m.size};
   sector='';landStatus='Mapzen 3D';return true
  }catch(e){if(id===version)landStatus=(dem?'Previous terrain':'Flat terrain')+' ('+e.message+')';return false}
 }
 function ground(a,b){
  if(!dem)return 0;
  const U=(a-dem.x)*dem.scale-.5,V=(b-dem.z)*dem.scale-.5;
  if(U<0||V<0||U>=767||V>=767)return 0;
  const i=Math.floor(U),j=Math.floor(V),k=4*(j*768+i);
  function sample(n){return dem.data[n+3]?Math.max(0,dem.data[n]*256+dem.data[n+1]+dem.data[n+2]/256-32768):0}
  const f=U-i,g=V-j;
  return (1-g)*((1-f)*sample(k)+f*sample(k+4))+g*((1-f)*sample(k+3072)+f*sample(k+3076))
 }
 function terrain(cx,cz){
  const step=dem?32:250;const reach=Math.ceil(2000/step);
  function point(a,b){return [a,ground(a,b),b]}
  for(let i=-reach;i<reach;i++)for(let j=-reach;j<reach;j++){
   const a=cx*100+i*step,b=cz*100+j*step;
   quad(point(a,b),point(a+step,b),point(a+step,b+step),point(a,b+step),[.23,.32,.23],5)
  }
 }
 async function streets(center,id){
  const ring='(around:780,'+center.map(n=>n.toFixed(5)).join(',')+')';
  const query='[out:json][timeout:15];(way["highway"]'+ring+';way["building"]'+ring+';);out geom;';
  try{
   const r=await request('osm/'+center.map(n=>n.toFixed(5)).join('/'),'https://overpass-api.de/api/interpreter?data='+encodeURIComponent(query),25000);
   if(!r.ok)throw Error();
   const json=await r.json();if(id!==version)return;
   const g=Jet.geometry(originLL,json.elements);if(!g.paths.length&&!g.blocks.length)throw Error();
   geo={...g,center:Jet.project(originLL,center)};
   mapped='OSM '+g.blocks.length+' buildings / '+g.paths.length+' ways';sector='';return true
  }catch{if(id===version)mapped=geo?'Previous OSM':'OSM unavailable';return false}
 }
 let anchor=[0,0];
 function loadEarth(center){
  if(!online||busy||performance.now()<cool)return;
  if(Math.abs(center[0])>=85){source='Outside satellite grid';mapped='';cool=performance.now()+30000;return}
  busy=true;anchor=Jet.project(originLL,center);cool=performance.now()+30000;
  const id=++version,[a,b]=center;
  mapped='Requesting streets';source='Loading imagery';
  landStatus='Loading relief';
  Promise.allSettled([mosaic(center,a>24&&a<50&&b>-125&&b<-66,id),streets(center,id),elevation(center,id)]).then(results=>{
   if(id!==version)return;
   busy=false;retry=0;
   if(results.some(r=>!r.value)&&attempt<2)retry=performance.now()+30000*2**attempt++;
   else attempt=0
  })
 }
 function arrive(index,destination,name,useMap){
  city=index;el('place').value=city;originLL=destination;title=name;online=useMap;
  el('credit').hidden=!online;version++;tiles=null;geo=null;source=mapped='';busy=false;
  anchor=[0,0];cool=retry=attempt=0;dem=null;landStatus="";reset();if(online)loadEarth(originLL)
 }
 ports.forEach(([n],i)=>el('dest').add(new Option(n,i)));
 el('travel').onclick=()=>{held.clear();el('dest').value=city;el('coords').value='';el('online').checked=online;dialog.showModal()};
 el('cancelTrip').onclick=()=>dialog.close();
 el('coords').oninput=e=>e.target.setCustomValidity('');
 el('plan').onsubmit=e=>{
  e.preventDefault();
  const input=el('coords'),v=input.value.trim(),d=v.split(',').map(Number);
  if(v&&(d.length!==2||v.split(',').some(s=>!s.trim())||!(Math.abs(d[0])<=90&&Math.abs(d[1])<=180))){
   input.setCustomValidity('Enter latitude from −90 to 90 and longitude from −180 to 180.');input.reportValidity();return
  }
  const index=v?ports.map((p,i)=>[Jet.course(d,p.slice(1)).km,i]).sort((a,b)=>a[0]-b[0])[0][1]:+el('dest').value;
  const stop=v?d:ports[index].slice(1),name=v?d.map(n=>n.toFixed(3)).join(' / '):ports[index][0];
  dialog.close();held.clear();tripTime=0;
  trip={path:Jet.course(Jet.position(originLL,x,z),stop),args:[index,stop,name,el('online').checked]};
 };
 function orbit(dt,w,h){
  tripTime+=dt;const q=Math.min(1,tripTime/3.6),p=trip.path.at(q*q*(3-2*q)),[a,b]=p.map(v=>v*Math.PI/180);
  const ca=Math.cos(a),sa=Math.sin(a),cb=Math.cos(b),sb=Math.sin(b);
  ctx.save();ctx.fillStyle='#020b19';ctx.fillRect(0,0,w,h);
  ctx.translate(w/2,h/2);
  const r=Math.min(w,h)*(.33+1.2*(2*q-1)**8);
  const halo=ctx.createRadialGradient(0,0,0,0,0,r*1.12);
  ['#103754','#0b284c','#4cb5e3','#06213a00'].forEach((c,i)=>halo.addColorStop([0,.81,.89,1][i],c));
  ctx.fillStyle=halo;ctx.fillRect(-w,-h,w*2,h*2);ctx.strokeStyle='#64e6d7';ctx.lineWidth=1.3;ctx.beginPath();
  for(const ring of coasts){
   let draw=false;
   for(const [u,v,z] of ring){
    const x=u*cb+v*sb;if(x*ca+z*sa<0){draw=false;continue}
    ctx[draw?'lineTo':'moveTo'](r*(v*cb-u*sb),r*(x*sa-z*ca));draw=true
   }
  }
  ctx.stroke();ctx.beginPath();ctx.arc(0,0,6,0,Math.PI*2);ctx.fillStyle='#ffdd79';ctx.fill();ctx.restore();
  el('location').textContent='→ '+trip.args[2];el('readout').textContent=fmt(trip.path.km*(1-q*q*(3-2*q)))+' KM LEFT';
  el('tele').textContent=p.map(n=>n.toFixed(3)).join('  /  ');
  if(q===1){arrive(...trip.args);trip=null}
 }
 function district(){
  for(const [pts,h] of geo.blocks){
   const xs=pts.map(p=>p[0]),zs=pts.map(p=>p[1]),mx=Math.min(...xs),mz=Math.min(...zs);
   const base=pts.reduce((n,[a,b])=>n+ground(a,b),0)/pts.length;const w=(Math.max(...xs)-mx)/2,l=(Math.max(...zs)-mz)/2;
   obstacles.push([mx+w,mz+l,w,l,h,pts]);
   pts.forEach(([X,Z],i)=>{
    const [u,v]=pts[(i+1)%pts.length],tone=.31+.18*rand(h,Math.floor(X/10));
    quad([X,ground(X,Z)-1,Z],[u,ground(u,v)-1,v],[u,h+base,v],[X,h+base,Z],[tone,tone+.04,tone+.07],Math.abs(X-u)>Math.abs(Z-v)?1:2)
   });
   for(const tri of Jet.roof(pts)){
    const [u,v,w]=tri.map(([a,b])=>[a,h+base,b]);quad(u,v,w,w,[.49,.49,.48],4)
   }
  }
  for(const [pts,motor] of geo.paths)for(let i=1;i<pts.length;i++){
   const [X,Z]=pts[i-1],[u,v]=pts[i],d=Math.hypot(X-u,Z-v)||1,a=(Z-v)/d,b=(u-X)/d;
   function strip(w,y,color){
    const n=Math.min(128,Math.ceil(d/12));
    function point(j,k){const A=X+(u-X)*j/n+a*w*k,B=Z+(v-Z)*j/n+b*w*k;return [A,ground(A,B)+y+.18,B]}
    for(let j=0;j<n;j++)quad(point(j,1),point(j+1,1),point(j+1,-1),point(j,-1),color)
   }
   strip(motor?4:1,.07,motor?[.21,.22,.24]:[.54,.51,.47]);if(motor)strip(.08,.10,[.94,.81,.49])
  }
 }
 // Aster, a jointed flight suit built from tapered rings in camera space.
 let speed=0,lean=0,steer=0,flash=0,breaks=0,inside=false,view=[],drag=0;
 function hero(){
  const blue=[.035,.27,.87],ink=[.03,.08,.23],glow=[.23,.95,1],gold=[1,.64,.17],steel=[.36,.61,.9];
  const twist=lean*.5,ct=Math.cos(twist),st=Math.sin(twist),pulse=Math.sin(t*3)*.045;
  function point(a,b,d){
   const u=a*ct-b*st,v=b*ct+a*st-.86;
   return [x,y+ground(x,z),z].map((n,i)=>n+u*view[i]+v*view[3+i]+(d+4.05)*view[6+i])
  }
  function skin(rings,color,lit=false){
   const ring=([a,b,d,w,h])=>Array.from({length:12},(_,i)=>point(a+w*Math.cos(i*Math.PI/6),b+h*Math.sin(i*Math.PI/6),d));
   let prev=ring(rings[0]);
   for(const spec of rings.slice(1)){
    const next=ring(spec);
    for(let i=0;i<12;i++){
     const j=(i+1)%12,f=.54+.46*Math.sin((i+.5)*Math.PI/6)+.22*Math.cos(i*Math.PI/6);
     quad(prev[i],prev[j],next[j],next[i],lit?color:color.map(n=>n*Math.max(.28,f)),3)
    }
    prev=next
   }
  }
  skin([[0,-.03,-.46,0,0],[0,0,-.36,.19,.14],[0,.04,-.12,.15,.12],[0,.12,.31,.32,.19],[0,.17,.46,.22,.13],[0,.2,.51,0,0]],blue);
  skin([[0,.04,-.12,0,0],[0,.18,.2,.22,.15],[0,.17,.44,.25,.16],[0,.2,.47,0,0]],ink);
  skin([[0,.28,.28,0,0],[0,.31,.39,.144,.157],[0,.34,.53,.16,.16],[0,.33,.69,.135,.12],[0,.31,.74,0,0]],blue);
  skin([[0,.435,.365,0,0],[0,.47,.425,.08,.018],[0,.505,.55,.018,.01]],glow,true);
  skin([[0,.175,-.13,0,0],[0,.341,.25,.065,.017],[0,.333,.36,.018,.02]],gold,true);
  for(const k of [-1,1]){
   const a=.165*k,b=-.18+k*pulse,d=.58*k;
   skin([[a,b,-1.34,0,0],[a,b,-1.24,.064,.06],[a,b+.05,-.94,.09,.1],[a*.84,-.13,-.80,.078,.08],[a*.69,0,-.43,.113,.12],[a*.58,0,-.25,.095,.08]],blue);
   skin([[a,b,-1.46,0,0],[a,b,-1.385,.062,.052],[a,b,-1.25,.075,.075],[a,b+.04,-1.06,.079,.08]],ink);
   skin([[a,b,-1.47,0,0],[a,b,-1.41,.055,.044],[a,b,-1.39,0,0]],glow,true);
   const lift=.14+lean*k*.21;
   skin([[d*1.4,lift,-.48,0,0],[d*1.28,lift,-.36,.069,.072],[d,lift,-.16,.077,.083],[d*.84,.1,.03,.066,.07],[d*.5,.14,.32,.126,.13],[d*.45,.14,.4,0,0]],blue);
   skin([[d*1.4,lift,-.5,0,0],[d*1.32,lift,-.41,.064,.067],[d*1.15,lift,-.254,.092,.09]],steel);
   skin([[d*.56,.24,.18,0,0],[d*.49,.26,.32,.083,.018],[d*.28,.295,.39,0,0]],glow,true);
   if(speed>12)skin([[a,b,-1.52-Math.min(.65,speed/210),0,0],[a,b,-1.45,.033,.028]],glow,true)
  }
 }
 function effects(w,h){
  const power=clamp(speed/140,0,1);
  ctx.save();ctx.translate(w*.5,h*.48);
  for(let i=0;i<100*power;i++){
   const a=i*2.399,r=mod(t*(.58+power)+i*.319,1),u=Math.cos(a)*w,v=Math.sin(a)*h;
   ctx.strokeStyle='rgba(190,240,255,'+power*r*.48+')';ctx.lineWidth=.5+power;
   ctx.beginPath();ctx.moveTo(u*(.23+r*.5),v*(.23+r*.5));ctx.lineTo(u*(.23+r*.5+.13*power),v*(.23+r*.5+.13*power));ctx.stroke()
  }
  if(flash>0){
   const f=1-flash;
   ctx.fillStyle='rgba(140,230,255,'+flash**6*.55+')';ctx.fillRect(-w,-h,w*2,h*2);
   for(let i=0;i<92;i++){
    ctx.rotate(2.4);const d=h*(.04+f*(.33+rand(i,12))),l=h*(.01+.03*rand(i,11));
    ctx.fillStyle='rgba(185,235,255,'+flash*.92+')';ctx.beginPath();ctx.moveTo(d,-l);ctx.lineTo(d+l,l);ctx.lineTo(d+2*l,0);ctx.fill()
   }
  }
  ctx.restore()
 }
 function citizens(cx,cz){
  for(const a of towns[city]){
   const i=a.id,phase=mod(i*37+t*(a.job===1?2.3:1.3),190),off=phase<95?phase:190-phase;
   let X=(cx-2+i%5)*100+Math.sign(i%2-.5)*11.6,Z=(cz-3+Math.floor(i/5))*100+off;
   if(!geo&&(tiles||dem))continue;
   if(geo&&geo.paths.length){
    const [p]=geo.paths[i%geo.paths.length],q=off/95;
    X=p[0][0]*(1-q)+p[1][0]*q;Z=p[0][1]*(1-q)+p[1][1]*q
   }else if(X>100&&X<400)continue;
   box(X,Z,.42,.31,.8,[[.16,.65,.49],[.95,.49,.16],[.23,.45,.86]][a.job],0,.7);
   box(X,Z,.32,.32,.33,[.69,.47,.34],0,1.5);
   for(const k of [-1,1])box(X+k*.1,Z+k*Math.sin(t*6+i)*.14,.16,.15,.7,[.11,.15,.22])
  }
 }

 function traffic(cx,cz){
  mesh=[];
  citizens(cx,cz);
  if(geo)for(const [i,[p,motor]] of geo.paths.slice(0,350).entries()){
   if(!motor)continue;
   const s=mod(t*.21+i,2*(p.length-1)),q=Math.min(s,2*(p.length-1)-s),j=Math.min(Math.floor(q),p.length-2);
   const [u,v]=p[j],[a,b]=p[j+1],X=u+(a-u)*(q-j),Z=v+(b-v)*(q-j),ew=Math.abs(a-u)>Math.abs(b-v);
   box(X,Z,ew?4:2,ew?2:4,1.4,i%2?[.95,.6,.16]:[.27,.39,.53])
  }
  if(!geo&&!tiles&&!dem)for(let i=cx-5;i<=cx+5;i++)for(let j=0;j<12+Math.min(18,pop/260);j++){
   const sign=j%2?1:-1,offset=mod(rand(i,j)*1000+t*sign*13,1000)-500;
   const across=j%4<2,X=across?cx*100+offset:i*100+sign*3,Z=across?(i-cx+cz)*100-sign*3:cz*100+offset;
   if(geo&&Math.hypot(X-geo.center[0],Z-geo.center[1])<780)continue;
   if(X>100&&X<400&&Math.abs(Z-Math.round(Z/600)*600)>10)continue;
   const paint=[[.92,.32,.16],[.9,.9,.92],[.08,.14,.22],[.97,.72,.25]][j%4];
   box(X,Z,across?4.8:2,across?2:4.8,1,paint);box(X,Z,across?2.6:1.8,across?1.8:2.6,.7,[.1,.2,.29],0,1);
   box(X+(across?2.42*sign:0),Z+(across?0:2.42*sign),across?.1:1.7,across?1.7:.1,.22,[1,.92,.63],3,.6)
  }
  const [a,b]=points3[target];box(a,b,1,1,70,[1,.73,.31],3);
  upload(moving,gl.DYNAMIC_DRAW)
 }
 function land(){
  speed=0;walk=!walk;
  if(walk){if(!geo&&!tiles&&!dem){x=Math.round(x/100)*100;if(x>100&&x<400)x=100;}if(geo&&geo.paths.length&&Math.hypot(x-geo.center[0],z-geo.center[1])<780){
   let best=Infinity;const here=[x,z];
   for(const [p] of geo.paths)for(const [i,j] of p){
    const d=Math.hypot(i-here[0],j-here[1]);if(d<best){x=i;z=j;best=d}
   }
  }y=2.1;pitch=0;yaw=0}
  else{y=140;pitch=-.32}
 }
 function reset(){points3=[[0,0],[500,-600],[0,-1200],[-600,-600]];gl.uniform4f(U("breach"),0,0,0,0);speed=lean=steer=breaks=flash=0;inside=false;walk=false;x=-187;z=340;y=154;yaw=.40;pitch=-.32;target=0;score=0;sector=''}
 const actions={KeyF:land,KeyR:reset,KeyN:()=>day=!day,KeyM:()=>toggle(false),KeyT:()=>move(year===limit?0:year+100)};
 addEventListener('keydown',e=>{if(dialog.open||trip||!open||e.ctrlKey||e.metaKey||e.altKey)return;held.add(e.code);if(!e.repeat&&actions[e.code])actions[e.code]()});
 addEventListener('keyup',e=>held.delete(e.code));addEventListener('blur',()=>held.clear());
 canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId);
 canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId)){drag=clamp(e.movementX*.027,-.8,.8);yaw+=e.movementX*.004;pitch=clamp(pitch-e.movementY*.004,-1.32,1.17)}};
 canvas.onwheel=e=>{if(!walk)y=clamp(y-e.deltaY*.28,5,900)};
 el('aspectBtn').onclick=()=>{el('aspectBtn').textContent=root.classList.toggle('portrait')?'Fill':'9:16'};
 el('landBtn').onclick=land;el('nightBtn').onclick=actions.KeyN;el('century').onclick=actions.KeyT;el('recenter').onclick=reset;
 for(const b of root.querySelectorAll('[data-key]')){
  b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);held.add(b.dataset.key)};
  b.onlostpointercapture=()=>held.delete(b.dataset.key)
 }
 let lastFrame=0,quality=.55,frames=0,elapsed=0;
 // Use observed frame time, without inspecting graphics hardware identifiers.
 function adapt(delta){
  if(delta<=0||delta>5000)return;
  elapsed+=delta;frames++;
  if(frames>=30||elapsed>=600){
   const ms=elapsed/frames;
   quality=clamp(ms>46?quality*.72:ms<20?quality+.04:quality,.41,1);
   elapsed=frames=0
  }
 }
 function frame(now){
  requestAnimationFrame(frame);if(open&&!document.hidden&&!dialog.open&&lastFrame)adapt(now-lastFrame);const dt=Math.min(.08,(now-lastFrame)/1000);lastFrame=now;
  if(!open||dialog.open||document.hidden)return;t+=dt;
  const w=root.clientWidth,h=root.clientHeight;
  if(!w||!h)return;
  const scale=Math.min(1.5,1500/w,1600/h,devicePixelRatio)*quality;
  if(canvas.width!==Math.round(w*scale)||canvas.height!==Math.round(h*scale)){
   canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);gl.viewport(0,0,canvas.width,canvas.height)
  }
  if(hud.width!==w||hud.height!==h){hud.width=w;hud.height=h}
  ctx.clearRect(0,0,w,h);
  if(trip){orbit(dt,w,h);return}
  if(online&&(!source||(retry&&now>=retry)||Math.hypot(x-anchor[0],z-anchor[1])>480))loadEarth(Jet.position(originLL,x,z));
  const k=v=>+held.has(v),turnKey=k('ArrowRight')-k('ArrowLeft'),boost=k('ShiftLeft')||k('ShiftRight');
  const damp=1-Math.exp(-dt*6);
  steer+=(turnKey-steer)*damp;yaw+=steer*dt*1.66;
  pitch=clamp(pitch+(k('ArrowUp')-k('ArrowDown'))*dt*1.46,-1.46,1.46);
  lean+=(clamp(-steer*.66-drag+(k('KeyZ')-k('KeyC'))*.95,-1.16,1.16)-lean)*damp;drag*=1-damp;
  const s=Math.sin(yaw),c=Math.cos(yaw),u=Math.sin(pitch),v=Math.cos(pitch);
  const throttle=k('KeyW')-k('KeyS');
  speed=walk?throttle*6*(boost?2:1):Jet.velocity(speed,throttle,boost,pitch,dt);
  const a=speed*dt*(walk?1:v),b=(k('KeyD')-k('KeyA'))*dt*(walk?6:46);
  const hit=(X,Z,[i,j,w,l,H,p])=>Math.abs(X-i)<w&&Math.abs(Z-j)<l&&(!p||Jet.inside(X,Z,p));
  function clear(X,Z){return (geo||tiles||dem||!(X>100&&X<400&&Math.abs(Z-Math.round(Z/600)*600)>10))&&!obstacles.some(o=>hit(X,Z,o))}
  const X=x+a*s+b*c,Z=z-a*c+b*s;
  if(!walk||clear(X,z))x=X;if(!walk||clear(x,Z))z=Z;
  if(!walk)y=clamp(y+speed*u*dt+(k('KeyE')-k('KeyQ'))*100*dt,5,900);
  if(online&&Math.hypot(x,z)>10000){
   originLL=Jet.position(originLL,x,z);
   points3=points3.map(([a,b])=>[a-x,b-z]);
   x=z=0;tiles=geo=dem=null;cool=retry=attempt=0;source=mapped=sector='';busy=false;version++;
   city=ports.map((p,i)=>[Jet.course(originLL,p.slice(1)).km,i]).sort((a,b)=>a[0]-b[0])[0][1];
   el('place').value=city;title=originLL.map(n=>n.toFixed(3)).join(' / ')
  }
  const cx=Math.round(x/100),cz=Math.round(z/100),local=data[year].cities[city];
  pop=local.p;const era=Math.min(6,Math.floor(local.t)+Math.floor(pop/2000));
  const key=[cx,cz,era,city].join('/');
  if(key!==sector){build(cx,cz,era);sector=key}
  if(Math.floor(t/3)>turn){turn++;towns.forEach((team,i)=>Jet.tick(team,data[year].cities[i].labor,turn))}
  flash=Math.max(0,flash-dt*2.6);
  const impact=!walk&&obstacles.find(o=>y<o[4]*1.13+3&&hit(x,z,o));
  if(impact&&!inside){
   if(boost||speed>52){breaks++;flash=1;speed*=.85;inside=true;gl.uniform4f(U("breach"),x,y+ground(x,z),z,12)}
   else y=impact[4]*1.13+4
  }
  if(!impact)inside=false;
  const dx=points3[target][0]-x,dz=points3[target][1]-z,distance=Math.hypot(dx,dz);
  if(distance<24){score++;target=(target+1)%points3.length}
  const angle=Math.atan2(dx,-dz)-yaw;
  el('bearing').style.transform='rotate('+angle+'rad)';
  el('routeText').textContent=['Harbor','East bank','North pier','Gardens'][target]+'　'+Math.round(distance)+' m　·　'+score+' reached';
  el('landBtn').textContent=walk?'Fly':'Land';el('nightBtn').textContent=day?'Night':'Sunrise';
  el('location').textContent=title;
  el('source').textContent=online?(source||'Waiting for map')+' · '+(mapped||'Generated scenery')+' · '+landStatus+(!tiles&&!geo&&!dem?' · Simulated city':''):'XUNIA  /  JETSTREAM   •   SIMULATED CITY';
  el('readout').textContent='YEAR '+fmt(year)+'   /   '+fmt(pop)+' RESIDENTS   /   '+fmt(y)+' M';
  el('tele').textContent=fmt(Math.abs(speed)*3.6)+' KM/H   •   '+breaks+' BREAKS   •   '+towns[city].reduce((v,a)=>v+a.trust,0)/2+' TRADES';
  const right=[c,0,s],up=[-s*u,v,c*u],fwd=[s*v,u,-c*v],co=Math.cos(lean),si=Math.sin(lean);
  view=[...right.map((n,i)=>n*co+up[i]*si),...right.map((n,i)=>up[i]*co-n*si),...fwd];
  gl.uniformMatrix3fv(U('basis'),false,view);
  gl.uniform1f(U('lens'),Math.min(1.48,w/h*2.05)-Math.min(.27,Math.max(0,speed)*.0018));
  gl.uniform3fv(U('mosaicArea'),tiles||[0,0,0]);
  gl.uniform3fv(U('zone'),(tiles||geo||dem)?[0,0,1]:[0,0,0]);
  gl.uniform3f(U('eye'),x,y+ground(x,z),z);gl.uniform1f(U('aspect'),canvas.width/canvas.height);
  gl.uniform1i(U('day'),day);gl.uniform1f(U('time'),t);gl.uniform1i(U('sky'),1);
  gl.disable(gl.DEPTH_TEST);gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.bindVertexArray(null);for(let n=0;n<3;n++)gl.disableVertexAttribArray(n);
  gl.drawArrays(gl.TRIANGLES,0,3);gl.uniform1i(U('sky'),0);gl.enable(gl.DEPTH_TEST);
  render(fixed,count);traffic(cx,cz);render(moving,mesh.length/7);
  if(!walk){
   if(speed>72){
    gl.bindTexture(gl.TEXTURE_2D,streak);gl.copyTexImage2D(gl.TEXTURE_2D,0,gl.RGBA,0,0,canvas.width,canvas.height,0);
    gl.disable(gl.DEPTH_TEST);gl.uniform1i(U('sky'),1);gl.uniform1f(U('blur'),(speed-72)*.00019);
    gl.drawArrays(gl.TRIANGLES,0,3);gl.uniform1f(U('blur'),0);gl.uniform1i(U('sky'),0);gl.enable(gl.DEPTH_TEST);
    gl.bindTexture(gl.TEXTURE_2D,texture)
   }
   mesh=[];hero();upload(moving,gl.DYNAMIC_DRAW);gl.clear(gl.DEPTH_BUFFER_BIT);render(moving,mesh.length/7);effects(w,h)
  }
 }
 move(0);if(location.hash==="#richmond")arrive(0,ports[0].slice(1),ports[0][0],true);requestAnimationFrame(frame)
})();
