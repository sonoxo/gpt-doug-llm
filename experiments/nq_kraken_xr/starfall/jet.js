// Pure navigation, geometry and flight functions. Coordinates are [latitude, longitude].
const Jet=(()=>{
 const rad=Math.PI/180,R=6371000,wrap=a=>((a+540)%360+360)%360-180;
 function project([a,b],[c,d]){
  return [wrap(d-b)*R*rad*Math.cos(a*rad),(a-c)*R*rad]
 }
 function position([a,b],x,z){
  let lat=a-z/(R*rad),lon=b+x/(R*rad*Math.max(.00001,Math.cos(a*rad)));
  while(Math.abs(lat)>90){lat=Math.sign(lat)*180-lat;lon+=180}
  return [lat,wrap(lon)]
 }
 function vector([a,b]){
  return [Math.cos(a*rad)*Math.cos(b*rad),Math.cos(a*rad)*Math.sin(b*rad),Math.sin(a*rad)]
 }
 const dot=(a,b)=>a.reduce((v,n,i)=>v+n*b[i],0);
 function course(start,end){
  const a=vector(start),b=vector(end),c=Math.max(-1,Math.min(1,dot(a,b))),angle=Math.acos(c);
  let n=b.map((v,i)=>v-c*a[i]),len=Math.hypot(...n);
  if(len<1e-10){n=[-Math.sin(start[1]*rad),Math.cos(start[1]*rad),0];len=1}
  return {km:angle*R/1000,at(t){
   if(t>=1)return end;
   const [x,y,z]=a.map((v,i)=>v*Math.cos(t*angle)+n[i]*Math.sin(t*angle)/len);
   return [Math.atan2(z,Math.hypot(x,y))/rad,Math.atan2(y,x)/rad]
  }}
 }
 function tiles([lat,lon],zoom){
  const n=2**zoom,u=(lon+180)/360*n,v=(1-Math.asinh(Math.tan(lat*rad))/Math.PI)/2*n;
  const size=40075016.686*Math.cos(lat*rad)/n;
  return {n,size,col:Math.floor(u)-1,row:Math.floor(v)-1,x:-(1+u%1)*size,z:-(1+v%1)*size}
 }
 function geometry(origin,items){
  const paths=[],blocks=[];
  for(const {tags={},geometry=[],id} of items.slice(0,4800)){
   if(!Array.isArray(geometry)||geometry.length<2||geometry.length>140)continue;
   const pts=geometry.map(p=>project(origin,[p.lat,p.lon]));
   if(pts.some(([x,z])=>!(Math.abs(x)+Math.abs(z)<8000)))continue;
   if(tags.building&&pts.length>=4&&pts[0].join()===pts.at(-1).join()){
    const h=parseFloat(tags.height)||3.3*Number(tags['building:levels'])||10+Math.abs(id%23);
    if(Number.isFinite(h))blocks.push([pts.slice(0,-1),Math.max(3,Math.min(700,h))])
   }else if(tags.highway)paths.push([pts,!/footway|steps|cycleway|path|pedestrian|bridleway/.test(tags.highway)])
  }
  return {paths,blocks}
 }
 function inside(x,z,p){
  let hit=false;
  for(let i=0,j=p.length-1;i<p.length;j=i++){
   const [a,b]=p[i],[c,d]=p[j];
   if((b>z)!==(d>z)&&x<(c-a)*(z-b)/(d-b)+a)hit=!hit
  }
  return hit
 }
 function roof(p){
  const a=p.slice(),out=[],cross=([x,y],[u,v],[i,j])=>(u-x)*(j-y)-(v-y)*(i-x);
  if(a.reduce((s,v,i)=>s+cross([0,0],v,a[(i+1)%a.length]),0)<0)a.reverse();
  while(a.length>2){
   const k=a.findIndex((v,i)=>{
    const u=a.at(i-1),w=a[(i+1)%a.length];
    return cross(u,v,w)>0&&!a.some(q=>q!==u&&q!==v&&q!==w&&cross(u,v,q)>=0&&cross(v,w,q)>=0&&cross(w,u,q)>=0)
   });
   if(k<0)break;
   out.push([a.at(k-1),a[k],a[(k+1)%a.length]]);a.splice(k,1)
  }
  return out
 }
 function velocity(speed,throttle,boost,pitch,dt){
  const goal=boost?155:throttle*63;
  return Math.max(-30,Math.min(202,speed+(goal-speed)*(1-Math.exp(-dt*(speed>goal&&goal>0?.68:2.5)))-Math.sin(pitch)*dt*Math.min(62,Math.abs(speed))))
 }
 // Agents trade surplus food with neighbors and change roles to fill a shortage.
 function crew(seed){
  return Array.from({length:32},(_,i)=>({id:i,food:1+(i*7+seed)%5,cash:8,job:i%3,trust:0}))
 }
 function tick(team,labor,turn){
  for(const a of team){
   const b=team[(a.id+1+turn%7)%team.length];
   a.job=a.food<1||a.id<Math.floor(labor*team.length)?0:(a.id+turn)%2+1;
   a.food=Math.max(0,Math.min(8,a.food+(a.job===0?1.5:-1)));
   if(a.food>=3&&b.food<2&&b.cash>=1){a.food--;b.food++;a.cash++;b.cash--;a.trust++;b.trust++}
  }
 }
 return {course,project,position,tiles,geometry,inside,roof,velocity,crew,tick,vector}
})();
