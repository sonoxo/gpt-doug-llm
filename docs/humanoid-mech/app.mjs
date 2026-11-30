/* GPT-DOUG-LLM CL1 / HUMAN + MECH — source-derived interactive digital twin.
 * Canvas uses projected 3D idealized kinematics, not real human anatomy data.
 * Public GitHub status is separately fetched, never called neural telemetry.
 */
import {validateBody,poseAt,linkSegments,jointSeries,mechanicalSnapshot,LAYERS,POSES} from "./mechanics.mjs";
import {evaluate} from "../cl1-rsi-lab/model-core.mjs";

const $=id=>document.getElementById(id);
const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
const fmt=(v,d=1)=>Number.isFinite(v)?v.toFixed(d):"—";
const state={
 body:null,ontology:null,selected:"cranium",pose:"idle",view:"hybrid",
 layers:new Set(LAYERS),energy:.68,speed:1,explode:0,
 yaw:-.25,pitch:.10,zoom:1,orbit:true,playing:!matchMedia("(prefers-reduced-motion: reduce)").matches,
 motionTime:0,frame:0,clock:0,lastRender:0,drag:null,
 data:evaluate({seed:113,noise:.38,baseline:10,threshold:1.27,charge:.68,speed:1}),
 series:[],ci:{status:"NOT_CHECKED"}
};
const palette={bone:"#eee7d6",chrome:"#b8d7da",lime:"#c9ff99",cyan:"#88eff2",violet:"#b2a8ff",muscle:"#d98f93",dark:"#152b37"};
const canvas=$("body-canvas"),ctx=canvas.getContext("2d",{alpha:false});
const sample=()=>state.data.series.rates[state.frame%state.data.series.rates.length];
const sampleLevel=()=>Math.min(1.9,sample()/10);
const alphaColor=(hex,a)=>{
 const s=hex.replace("#","");const v=parseInt(s,16);
 return "rgba("+((v>>16)&255)+","+((v>>8)&255)+","+(v&255)+","+clamp(a,0,1)+")";
};
function project(point,layer="skeletal"){
 let [x,y,z]=point;
 if(layer==="mech"&&state.explode>0){const sign=x<0?-1:1;x+=sign*.18*state.explode;z+=.33*state.explode;}
 if(layer==="muscle"&&state.explode>0){x+=(x<0?-1:1)*.09*state.explode;z+=.14*state.explode;}
 const a=Math.cos(state.yaw),b=Math.sin(state.yaw),rx=x*a-z*b,rz=x*b+z*a;
 const cp=Math.cos(state.pitch),sp=Math.sin(state.pitch),ry=y*cp-rz*sp,depth=y*sp+rz*cp;
 const factor=3.6/(3.6-depth*.12);
 return {x:V.w*.50+rx*V.scale*factor,y:V.h*.52-(ry-.18)*V.scale*factor,z:depth,persp:factor};
}
const V={w:900,h:800,scale:113};
function resize(){
 const rect=canvas.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1);
 V.w=Math.max(300,rect.width);V.h=Math.max(400,rect.height);V.scale=Math.min(V.w*.29,V.h*.153)*state.zoom;
 canvas.width=Math.max(1,Math.round(V.w*dpr));canvas.height=Math.max(1,Math.round(V.h*dpr));
 ctx.setTransform(dpr,0,0,dpr,0,0);
}
const rng=(seed)=>{let x=seed>>>0;return ()=>{x=(x*1664525+1013904223)>>>0;return x/4294967296;}};
const starRng=rng(482190),stars=Array.from({length:150},()=>({x:starRng(),y:starRng(),r:starRng()*1.2+.2,a:starRng()*.45+.09}));
function gradient(a,b,colors){
 const g=ctx.createLinearGradient(a.x,a.y,b.x,b.y);
 for(const [t,c] of colors)g.addColorStop(t,c);
 return g;
}
function line(a,b,w,color,shadow=0){
 ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);
 ctx.strokeStyle=color;ctx.lineWidth=w;ctx.lineCap="round";ctx.lineJoin="round";
 if(shadow){ctx.shadowColor=color;ctx.shadowBlur=shadow;}ctx.stroke();ctx.shadowBlur=0;
}
function poly(points,fill,stroke="#9fd7d750",width=1){
 ctx.beginPath();points.forEach((v,i)=>i?ctx.lineTo(v.x,v.y):ctx.moveTo(v.x,v.y));ctx.closePath();
 ctx.fillStyle=fill;ctx.fill();ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke();
}
function ellipse(p,rx,ry,fill,stroke="#87c1ca44",rotation=0){
 ctx.beginPath();ctx.ellipse(p.x,p.y,Math.max(1,rx),Math.max(1,ry),rotation,0,Math.PI*2);
 ctx.fillStyle=fill;ctx.fill();ctx.lineWidth=1.2;ctx.strokeStyle=stroke;ctx.stroke();
}
function rod(a,b,width,base,reflect="#e8ffff",opacity=1){
 const w=Math.max(2,width*V.scale/118),g=ctx.createLinearGradient(a.x-w*.8,a.y,a.x+w*.8,a.y);
 g.addColorStop(0,alphaColor("#152d3b",opacity));g.addColorStop(.18,alphaColor(base,opacity*.85));g.addColorStop(.46,alphaColor(reflect,opacity));g.addColorStop(.75,alphaColor(base,opacity*.7));g.addColorStop(1,alphaColor("#10202e",opacity));
 line(a,b,w+3,"#04111d",0);line(a,b,w,g);
 line({x:a.x-w*.09,y:a.y},{x:b.x-w*.09,y:b.y},Math.max(1,w*.1),alphaColor(reflect,opacity*.8));
}
function drawGrid(){
 ctx.fillStyle="#07101d";ctx.fillRect(0,0,V.w,V.h);
 const glow=ctx.createRadialGradient(V.w*.50,V.h*.47,4,V.w*.5,V.h*.5,V.h*.75);
 glow.addColorStop(0,"#254657");glow.addColorStop(.43,"#0b2636");glow.addColorStop(1,"#050c19");ctx.fillStyle=glow;ctx.fillRect(0,0,V.w,V.h);
 ctx.strokeStyle="#80d6e218";ctx.lineWidth=1;
 for(let x=0;x<V.w;x+=38){line({x,y:0},{x,y:V.h},1,"#7ecfe718");}
 for(let y=0;y<V.h;y+=38){line({x:0,y},{x:V.w,y},1,"#7ecfe718");}
 for(const s of stars){ctx.fillStyle="rgba(198,250,241,"+s.a+")";ctx.beginPath();ctx.arc(s.x*V.w,s.y*V.h,s.r,0,Math.PI*2);ctx.fill();}
 const floor=project([0,-2.92,0]),ring=Math.min(V.w,V.h)*.28;
 ctx.save();ctx.translate(floor.x,floor.y);ctx.strokeStyle="#71e4da48";ctx.lineWidth=1.25;
 for(let i=0;i<5;i++){ctx.beginPath();ctx.ellipse(0,0,ring*(.52+i*.22),ring*(.08+i*.038),0,0,Math.PI*2);ctx.stroke();}
 for(let i=0;i<16;i++){const a=i*Math.PI/8;line({x:0,y:0},{x:Math.cos(a)*ring*1.45,y:Math.sin(a)*ring*.25},1,"#82e5df18");}
 ctx.restore();
 const halo=project([0,.18,0]);ctx.strokeStyle="#9ed9e320";
 for(let i=0;i<3;i++){ctx.beginPath();ctx.ellipse(halo.x,halo.y,V.scale*(1.62+i*.20),V.scale*(2.9+i*.20),0,0,Math.PI*2);ctx.stroke();}
}
function drawRibs(frame,style="skeletal"){
 const ytop=1.63,n=8;
 for(let i=0;i<n;i++){
  const y=ytop-i*.128,span=.30+.30*Math.sin((i+1)/(n+1)*Math.PI),z=.12+Math.sin(i/n*Math.PI)*.04;
  for(const sign of [-1,1]){
   const start=project([0,y,-.04],style),via=project([sign*span*.72,y-.02,z],style),end=project([sign*span,y-.20,z+.11],style);
   ctx.beginPath();ctx.moveTo(start.x,start.y);ctx.quadraticCurveTo(via.x,via.y,end.x,end.y);
   ctx.strokeStyle=style==="skeletal"?"#e9e5d5d6":"#d6a1a37b";ctx.lineWidth=style==="skeletal"?3.7:3;ctx.stroke();
  }
 }
 const sternum0=project([0,1.79,.25],style),sternum1=project([0,.72,.18],style);
 line(sternum0,sternum1,5,style==="skeletal"?"#f3ead5":"#d8a8a6");
}
function drawSkull(){
 const center=project([0,2.50,.02]),height=V.scale*.34,radius=V.scale*.28;
 const skull=ctx.createRadialGradient(center.x-radius*.45,center.y-height*.48,1,center.x,center.y,Math.max(height,radius));
 skull.addColorStop(0,"#f6f5e9");skull.addColorStop(.46,"#a8c6c9");skull.addColorStop(.78,"#567b86");skull.addColorStop(1,"#1d3848");
 ellipse(center,radius,height,skull,"#bcf0e39e");
 const front=Math.max(0,Math.cos(state.yaw));
 if(front>.12){
  for(const sign of [-1,1]){
   const eye=project([sign*.145,2.54,.36]);
   ellipse(eye,Math.max(2,V.scale*.09*front),V.scale*.06*front,"#172f37","#a6fff0b0");
   ctx.fillStyle=alphaColor(palette.lime,.6+state.energy*.32);
   ctx.shadowColor=palette.lime;ctx.shadowBlur=15*state.energy;
   ellipse(eye,V.scale*.026*front,V.scale*.018*front,alphaColor(palette.lime,.6+state.energy*.28));
   ctx.shadowBlur=0;
  }
  const jaw0=project([-.19,2.25,.29]),jaw1=project([0,2.10,.35]),jaw2=project([.19,2.25,.29]);
  ctx.beginPath();ctx.moveTo(jaw0.x,jaw0.y);ctx.lineTo(jaw1.x,jaw1.y);ctx.lineTo(jaw2.x,jaw2.y);
  ctx.strokeStyle="#e5f0e1";ctx.lineWidth=4;ctx.stroke();
  const nasal=project([0,2.35,.40]);line(project([0,2.47,.41]),nasal,3,"#bdd1d1");
  for(let i=0;i<5;i++){const t=(i-2)*.060;const a=project([t,2.21,.36]),b=project([t,2.18,.36]);line(a,b,1.3,"#233942");}
 }
}
function drawMyofibers(segments){
 for(const link of segments){
  const id=link.to;
  if(id==="cranium"||id==="cervical_spine"||id.includes("clavicle"))continue;
  const p=project(link.pointA,"muscle"),q=project(link.pointB,"muscle");
  const dx=q.x-p.x,dy=q.y-p.y,len=Math.hypot(dx,dy)||1,nx=-dy/len,ny=dx/len;
  const thick=(id==="thoracic_cage"?18:id.includes("femur")?13:id.includes("humerus")?10:7)*V.scale/115;
  for(let i=-2;i<=2;i++){
   const offset=i*thick*.37;
   const a={x:p.x+nx*offset,y:p.y+ny*offset},b={x:q.x+nx*offset,y:q.y+ny*offset};
   ctx.strokeStyle=alphaColor(i%2?palette.violet:palette.muscle,.36+state.energy*.24);
   ctx.lineWidth=2.0+thick*.095;ctx.beginPath();ctx.moveTo(a.x,a.y);
   ctx.quadraticCurveTo((a.x+b.x)*.5+nx*thick*.5,(a.y+b.y)*.5+ny*thick*.5,b.x,b.y);ctx.stroke();
  }
 }
 drawRibs(null,"muscle");
}
function drawAnatomy(frame,segments){
 const points=frame.points;
 if(state.layers.has("organs")){
  for(const x of [-.29,.29]){
   const p=project([x,1.30,.24],"organs");
   const grad=ctx.createRadialGradient(p.x-V.scale*.08,p.y-V.scale*.12,2,p.x,p.y,V.scale*.33);
   grad.addColorStop(0,"#bf9e9f99");grad.addColorStop(1,"#763c6d18");
   ellipse(p,V.scale*.25,V.scale*.46,grad,"#f5d6d94b",x*.2);
  }
  const heart=project([-.06,1.18,.42]);
  const rad=(.16+.04*Math.sin(state.motionTime*.004))*V.scale;
  ctx.shadowColor="#a1fff0";ctx.shadowBlur=25+35*state.energy;
  ellipse(heart,rad*.85,rad,alphaColor("#73f4ee",.15+.33*state.energy),"#c5fff9ac");ctx.shadowBlur=0;
  ctx.strokeStyle="#baffdf";ctx.lineWidth=2;ctx.beginPath();ctx.arc(heart.x,heart.y,rad*.55,-1,3.5);ctx.stroke();
 }
 if(state.layers.has("muscle"))drawMyofibers(segments);
 if(state.layers.has("skeletal")){
  for(const link of segments){
   const p=project(link.pointA),q=project(link.pointB);
   const isCore=/spine|cage|cranium|pelvis/.test(link.to);
   rod(p,q,isCore?13:link.to.includes("femur")?14:10,"#b6c9cb","#fffbea",.96);
  }
  drawRibs(frame);
  const hip=project(points.pelvis);
  for(const sign of [-1,1]){
   const waist=project([sign*.40,-.24,.20]);
   ctx.beginPath();ctx.moveTo(hip.x,hip.y);ctx.quadraticCurveTo(project([sign*.56,.01,.21]).x,project([sign*.56,.01,.21]).y,waist.x,waist.y);
   ctx.strokeStyle="#e5e0cd";ctx.lineWidth=6;ctx.stroke();
  }
  drawSkull();
 }
}
function platedLink(a,b,width,active=false){
 const p=project(a,"mech"),q=project(b,"mech"),dx=q.x-p.x,dy=q.y-p.y,len=Math.hypot(dx,dy)||1,nx=-dy/len,ny=dx/len;
 const w=Math.max(3,width*V.scale/115);
 const q0=.13,q1=.79,at=t=>({x:p.x+dx*t,y:p.y+dy*t});
 const A=at(q0),B=at(q1);
 const polygon=[
  {x:A.x+nx*w*.7,y:A.y+ny*w*.7},{x:B.x+nx*w,y:B.y+ny*w},
  {x:B.x-nx*w*.7,y:B.y-ny*w*.7},{x:A.x-nx*w,y:A.y-ny*w}
 ];
 const grad=ctx.createLinearGradient(polygon[0].x,polygon[0].y,polygon[3].x,polygon[3].y);
 grad.addColorStop(0,"#edf6ed");grad.addColorStop(.22,"#8cb1bd");grad.addColorStop(.51,"#213b4e");grad.addColorStop(.8,"#5e8b9b");grad.addColorStop(1,"#173143");
 poly(polygon,grad,active?"#d6ffab":"#8bb7bc",1.7);
 line({x:A.x+nx*w*.42,y:A.y+ny*w*.42},{x:B.x+nx*w*.42,y:B.y+ny*w*.42},1.6,"#edfffb9b");
 const mark=at(.43);line({x:mark.x-nx*w*.55,y:mark.y-ny*w*.55},{x:mark.x+nx*w*.55,y:mark.y+ny*w*.55},1.1,"#bdfadea0");
}
function drawMech(frame,segments){
 if(!state.layers.has("mech"))return;
 const pts=frame.points;
 for(const link of segments){
  if(link.to==="cranium"||link.to==="lumbar_spine"||link.to==="thoracic_cage"||link.to==="cervical_spine"||link.to==="pelvis")continue;
  const thick=link.to.includes("femur")?23:link.to.includes("humerus")?19:link.to.includes("lower_leg")?20:link.to.includes("clavicle")?9:link.to.includes("hand")?8:15;
  platedLink(link.pointA,link.pointB,thick,link.to===state.selected);
 }
 for(const s of [-1,1]){
  const a=project([s*.04,1.65,.42],"mech"),b=project([s*.54,1.48,.30],"mech"),c=project([s*.49,.93,.39],"mech"),d=project([s*.07,.92,.45],"mech");
  const g=ctx.createLinearGradient(a.x,a.y,c.x,c.y);
  g.addColorStop(0,"#dbeae6e8");g.addColorStop(.34,"#6798a6dc");g.addColorStop(.65,"#1a4052dd");g.addColorStop(1,"#a2ccd2bc");
  poly([a,b,c,d],g,"#b4e5df9c",2);
  line(a,c,1.1,"#aaffd279");
  const hip=project([s*.36,-.13,.30],"mech"),edge=project([s*.55,-.32,.28],"mech"),centre=project([s*.11,-.29,.34],"mech");
  poly([hip,edge,centre],gradient(hip,edge,[[0,"#a9d6d5"],[1,"#214656"]]),"#e2f7db7e",1.4);
 }
 const neck=project([0,1.91,.11],"mech");ellipse(neck,V.scale*.17,V.scale*.12,"#365567","#b1f9e6");
 for(const key of ["left_humerus","right_humerus","left_forearm","right_forearm","left_femur","right_femur","left_lower_leg","right_lower_leg"]){
  const p=project(pts[key],"mech"),r=V.scale*.065;
  ellipse(p,r,r,"#183746","#80e8d6");
  ctx.strokeStyle="#d5fcf299";ctx.lineWidth=2;ctx.beginPath();ctx.arc(p.x,p.y,r*.68,0,Math.PI*2);ctx.stroke();
  for(let i=0;i<4;i++){const a=i*Math.PI/2+state.motionTime*.0004;
   line({x:p.x+Math.cos(a)*r*.25,y:p.y+Math.sin(a)*r*.25},{x:p.x+Math.cos(a)*r*.62,y:p.y+Math.sin(a)*r*.62},1.6,"#c5e4e2");
  }
 }
}
function drawCircuits(frame,segments){
 if(!state.layers.has("circuit"))return;
 const strength=state.energy*(.35+.65*sampleLevel()/1.9),phase=state.motionTime*.0008;
 ctx.save();ctx.globalCompositeOperation="screen";
 for(let k=0;k<segments.length;k++){
  const edge=segments[k],p=project(edge.pointA,"mech"),q=project(edge.pointB,"mech");
  line(p,q,2,alphaColor(palette.cyan,.16+.35*strength));
  const t=(phase+k*.173)%1,x=p.x+(q.x-p.x)*t,y=p.y+(q.y-p.y)*t;
  ctx.shadowColor=palette.lime;ctx.shadowBlur=13+10*strength;
  ellipse({x,y},2.2+2*strength,2.2+2*strength,alphaColor(palette.lime,.45+.48*strength),"#d2ffca44");
  ctx.shadowBlur=0;
 }
 const brain=project([0,2.59,.35]);ctx.strokeStyle="#a4ffffa0";ctx.lineWidth=1.3;
 for(let i=0;i<7;i++){
  ctx.beginPath();ctx.ellipse(brain.x,brain.y,V.scale*(.10+i*.018),V.scale*(.06+i*.018),i*.58,0,Math.PI*2);ctx.stroke();
 }
 ctx.restore();
}
function drawPlanes(frame){
 ctx.save();ctx.font="800 9px monospace";
 for(let i=0;i<state.body.ecosystem_planes.length;i++){
  const plane=state.body.ecosystem_planes[i],node=frame.points[plane.body_segment];
  if(!node)continue;
  const p=project(node,"mech"),sign=(i%2===0?-1:1);
  const end={x:p.x+sign*(30+(i%3)*8),y:p.y+(i%3-1)*8};
  const selected=plane.body_segment===state.selected;
  line(p,end,1.2,selected?"#caff8a":"#82ced19e");
  ctx.beginPath();ctx.arc(p.x,p.y,3,0,Math.PI*2);
  ctx.fillStyle=selected?palette.lime:"#9fced0";ctx.fill();
  ctx.textAlign=sign>0?"left":"right";
  ctx.fillStyle=selected?"#d3ff96":"#9cc5cb";
  ctx.fillText(plane.id.toUpperCase().replaceAll("-"," "),end.x+sign*6,end.y-2);
 }
 ctx.restore();
}
function drawSelection(frame){
 const c=state.body.components.find(c=>c.id===state.selected);
 if(!c)return;
 const p=project(frame.points[c.id],"mech"),pulse=8+Math.abs(Math.sin(state.motionTime*.004))*5;
 ctx.save();ctx.shadowColor=palette.lime;ctx.shadowBlur=15;ctx.strokeStyle=palette.lime;ctx.lineWidth=1.6;
 ctx.beginPath();ctx.arc(p.x,p.y,pulse,0,Math.PI*2);ctx.stroke();ctx.shadowBlur=0;
 line({x:p.x+pulse,y:p.y},{x:p.x+pulse+20,y:p.y-23},1.3,palette.lime);
 ctx.fillStyle="#e4fff7";ctx.font="800 11px monospace";ctx.textAlign="left";
 ctx.fillText(c.id.toUpperCase(),clamp(p.x+pulse+24,12,V.w-210),clamp(p.y-26,15,V.h-20));
 ctx.restore();
}
function drawBody(){
 if(!state.body)return;
 ctx.save();drawGrid();
 const frame=poseAt(state.body,state.motionTime,state.pose,state.energy),links=linkSegments(state.body,frame);
 const sorted=links.slice().sort((a,b)=>(project(a.pointA).z+project(a.pointB).z)-(project(b.pointA).z+project(b.pointB).z));
 if(state.view==="mechanical")drawMech(frame,sorted);
 else{drawAnatomy(frame,sorted);drawMech(frame,sorted);}
 drawCircuits(frame,sorted);drawPlanes(frame);drawSelection(frame);ctx.restore();
}
function renderEmpty(msg){
 ctx.fillStyle="#0a1d2b";ctx.fillRect(0,0,V.w,V.h);ctx.fillStyle="#dfefa6";ctx.font="14px monospace";ctx.textAlign="center";
 ctx.fillText(msg,V.w/2,V.h/2);ctx.textAlign="left";
}
function inspection(){
 const c=state.body?.components.find(x=>x.id===state.selected);
 if(!c)return;
 const plane=state.body.ecosystem_planes.find(p=>p.body_segment===c.id);
 $("plane-name").textContent=plane?plane.label:"NO DIRECT PLANE AT THIS JOINT";
 $("plane-description").textContent=plane?plane.role.toUpperCase()+" / "+plane.repo+" / DECLARED MAPPING ONLY":"Component linked to the CL1 research ontology; no separate canonical ecosystem plane mapped to this exact joint.";
 $("inspect-id").textContent=c.label.toUpperCase();
 $("inspect-joint").textContent=c.joint_type.replaceAll("_"," ").toUpperCase();
 $("inspect-dof").textContent=String(c.degrees_of_freedom);
 $("inspect-length").textContent=fmt(c.nominal_length_m,3)+" m";
 $("inspect-mass").textContent=fmt(c.estimated_bone_proxy_mass_kg,3)+" kg";
 $("inspect-truth").textContent="SOURCE-DERIVED / SIMULATED";
 const axes=$("inspect-axes");axes.replaceChildren();
 if(!c.axes_limits_deg.length)axes.textContent="FIXED LINK · NO ROTATION";
 for(const axis of c.axes_limits_deg){
  const row=document.createElement("div");row.className="axis-line";
  const label=document.createElement("span");label.textContent=axis.axis.toUpperCase().replaceAll("_"," ");
  const value=document.createElement("strong");value.textContent=axis.min+"° TO "+axis.max+"°";
  row.append(label,value);axes.append(row);
 }
 const linked=state.ontology?.nodes.find(n=>n.id===c.ontology_id);
 $("system-name").textContent=linked?.name||"CL1 OBJECT NOT VERIFIED";
 $("system-description").textContent=linked?.detail||"Original CL1 ontology unavailable; refusing to invent subsystem details.";
 const href=linked?.source_path?"https://github.com/sonoxo/gpt-doug-llm/blob/main/"+linked.source_path:"https://github.com/sonoxo/gpt-doug-llm/tree/main/docs/cl1-rsi-lab";
 $("system-source").href=href;
 const sel=$("segment");sel.value=c.id;
 for(const b of $("mapping").querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.id===c.id));
 for(const b of $("plane-controls").querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.segment===c.id));
}
function selectBody(id){
 if(!state.body?.components.some(x=>x.id===id))return;
 state.selected=id;inspection();drawBody();
}
function selectAt(x,y){
 const frame=poseAt(state.body,state.motionTime,state.pose,state.energy);
 const matches=state.body.components.map(c=>({id:c.id,p:project(frame.points[c.id],"mech")}));
 const near=matches.map(a=>({...a,d:Math.hypot(a.p.x-x,a.p.y-y)})).sort((a,b)=>a.d-b.d)[0];
 if(near?.d<Math.max(25,18*state.zoom))selectBody(near.id);
}
function axes(ctx,w,h,top=27,bottom=38,left=45,right=24){
 const x0=left,x1=w-right,y0=top,y1=h-bottom;
 ctx.fillStyle="#0a1927";ctx.fillRect(0,0,w,h);ctx.strokeStyle="#6c9baf3d";
 for(let i=0;i<=5;i++){
  const y=y0+(y1-y0)*i/5;line({x:x0,y},{x:x1,y},1,"#7294a23b");
 }
 for(let i=0;i<=8;i++){
  const x=x0+(x1-x0)*i/8;line({x,y:y0},{x,y:y1},1,"#7095ac1c");
 }
 return {x0,x1,y0,y1};
}
function chartCanvas(el){
 const dpr=Math.min(2,window.devicePixelRatio||1),w=el.clientWidth||600,h=Math.max(210,Math.round(w*.34));
 el.style.height=h+"px";el.width=Math.round(w*dpr);el.height=Math.round(h*dpr);
 const c=el.getContext("2d",{alpha:false});c.setTransform(dpr,0,0,dpr,0,0);return {c,w,h};
}
function drawMotionChart(){
 const {c,w,h}=chartCanvas($("motion-chart")),{x0,x1,y0,y1}=axes(c,w,h);
 const ser=state.series.length?state.series:[],colors={leftElbow:palette.lime,rightElbow:palette.cyan,leftKnee:palette.violet,rightKnee:palette.orange};
 for(const [key,color] of Object.entries(colors)){
  c.beginPath();
  ser.forEach((d,i)=>{const x=x0+i*(x1-x0)/(ser.length-1),y=y1-d[key]/95*(y1-y0);i?c.lineTo(x,y):c.moveTo(x,y);});
  c.strokeStyle=color;c.lineWidth=2.2;c.stroke();
 }
 c.fillStyle="#a7c4ca";c.font="10px monospace";c.fillText("MODELED DEGREES",x0,y0-10);
 for(const n of [0,30,60,90])c.fillText(n+"°",8,y1-n/95*(y1-y0)+4);
 c.fillText("0",x0,h-13);c.fillText(String(ser.length||0)+" SAMPLES",Math.max(x0,w-130),h-13);
}
function drawActivityChart(){
 const {c,w,h}=chartCanvas($("signal-chart")),{x0,x1,y0,y1}=axes(c,w,h);
 const rates=state.data.series.rates,hi=Math.max(22,...rates)*1.12;
 c.beginPath();rates.forEach((v,i)=>{const x=x0+i*(x1-x0)/(rates.length-1),y=y1-v/hi*(y1-y0);i?c.lineTo(x,y):c.moveTo(x,y);});
 c.strokeStyle=palette.cyan;c.lineWidth=2;c.stroke();
 const limit=state.data.config.threshold*state.data.config.baseline;
 const thresholdY=y1-limit/hi*(y1-y0);
 c.strokeStyle="#c0ff92";c.setLineDash([6,6]);line({x:x0,y:thresholdY},{x:x1,y:thresholdY},1.3,"#baff8a");c.setLineDash([]);
 const frameX=x0+(state.frame%rates.length)*(x1-x0)/(rates.length-1);
 line({x:frameX,y:y0},{x:frameX,y:y1},1.6,palette.violet);
 c.fillStyle="#a7c4ca";c.font="10px monospace";c.fillText("GENERATED RATE / BIN",x0,y0-9);c.fillText("0",x0,h-13);c.fillText("BIN 255",w-100,h-13);
}
function refresh(){
 $("pose-readout").textContent=state.pose.toUpperCase();
 $("body-state").textContent=state.view.toUpperCase();
 $("neural-readout").textContent=fmt(sample(),2)+" au";
 $("energy-out").textContent=Math.round(state.energy*100)+"%";
 $("speed-out").textContent=fmt(state.speed,2)+"×";
 $("explode-out").textContent=Math.round(state.explode*100)+"%";
 $("frame-number").textContent="FRAME "+String(state.frame).padStart(4,"0");
 $("simulation-mode").textContent=state.playing?"PLAYING / SYNTHETIC":"PAUSED / SYNTHETIC";
 $("pause").textContent=state.playing?"Ⅱ PAUSE SIMULATION":"▶ RESUME SIMULATION";
 $("orbit").textContent=state.orbit?"ORBIT ON":"ORBIT OFF";
 $("orbit").setAttribute("aria-pressed",String(state.orbit));
 $("camera-state").textContent=state.orbit?"AUTO ORBIT":"MANUAL";
}
function saveObject(blob,name){
 const u=URL.createObjectURL(blob),a=document.createElement("a");a.href=u;a.download=name;document.body.append(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(u),1000);
}
function bindings(){
 $("segment").addEventListener("change",e=>selectBody(e.target.value));
 $("pose").addEventListener("change",e=>{if(POSES.includes(e.target.value)){state.pose=e.target.value;state.series=jointSeries(state.body,state.pose,state.energy);drawMotionChart();refresh();}});
 $("viewmode").addEventListener("change",e=>{state.view=e.target.value;applyView();refresh();});
 $("energy").addEventListener("input",e=>{state.energy=Number(e.target.value)/100;state.series=jointSeries(state.body,state.pose,state.energy);drawMotionChart();refresh();});
 $("speed").addEventListener("input",e=>{state.speed=Number(e.target.value)/100;refresh();});
 $("explode").addEventListener("input",e=>{state.explode=Number(e.target.value)/100;refresh();});
 for(const b of $("layer-controls").querySelectorAll("button")){
  b.addEventListener("click",()=>{const layer=b.dataset.layer;if(!LAYERS.includes(layer))return;
   if(state.layers.has(layer))state.layers.delete(layer);else state.layers.add(layer);
   b.setAttribute("aria-pressed",String(state.layers.has(layer)));state.view="hybrid";$("viewmode").value="hybrid";drawBody();refresh();
  });
 }
 $("pause").addEventListener("click",()=>{state.playing=!state.playing;refresh();});
 $("step").addEventListener("click",()=>{state.playing=false;state.motionTime+=85;state.frame=(state.frame+1)%256;refresh();drawBody();drawActivityChart();});
 $("orbit").addEventListener("click",()=>{state.orbit=!state.orbit;refresh();});
 $("front").addEventListener("click",()=>{state.yaw=0;state.pitch=0;state.orbit=false;refresh();drawBody();});
 $("side").addEventListener("click",()=>{state.yaw=Math.PI/2;state.pitch=0;state.orbit=false;refresh();drawBody();});
 $("reset").addEventListener("click",()=>{state.yaw=-.25;state.pitch=.1;state.zoom=1;state.explode=0;state.speed=1;state.energy=.68;state.view="hybrid";state.pose="idle";state.orbit=true;state.motionTime=0;state.frame=0;state.layers=new Set(LAYERS);
  $("pose").value="idle";$("viewmode").value="hybrid";$("energy").value="68";$("speed").value="100";$("explode").value="0";
  for(const b of $("layer-controls").querySelectorAll("button"))b.setAttribute("aria-pressed","true");
  state.series=jointSeries(state.body,state.pose,state.energy);drawMotionChart();refresh();drawBody();
 });
 $("refresh-ci").addEventListener("click",refreshCi);
 $("download-json").addEventListener("click",()=>{
  const pose=poseAt(state.body,state.motionTime,state.pose,state.energy);
  const payload=mechanicalSnapshot(state.body,pose,state.selected,{kind:"GENERATED_CL1_RATE",value:sample(),classification:state.data.filtered[state.frame]},state.ci);
  payload.ontology_object_count=state.ontology.nodes.length;payload.hardware_connected=false;
  saveObject(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}),"gpt-doug-human-mech-snapshot.json");
 });
 $("download-png").addEventListener("click",()=>canvas.toBlob(blob=>{if(blob)saveObject(blob,"gpt-doug-llm-cl1-human-mech.png");},"image/png"));
 canvas.addEventListener("pointerdown",e=>{state.drag={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false};canvas.setPointerCapture(e.pointerId);});
 canvas.addEventListener("pointermove",e=>{
  if(!state.drag||e.pointerId!==state.drag.id)return;
  const dx=e.clientX-state.drag.x,dy=e.clientY-state.drag.y;
  if(Math.abs(dx)+Math.abs(dy)>2){state.drag.moved=true;state.yaw+=dx*.008;state.pitch=clamp(state.pitch+dy*.0045,-1.1,1.1);state.orbit=false;refresh();}
  state.drag.x=e.clientX;state.drag.y=e.clientY;
 });
 canvas.addEventListener("pointerup",e=>{
  if(state.drag&&e.pointerId===state.drag.id&&!state.drag.moved){
   const rect=canvas.getBoundingClientRect();selectAt(e.clientX-rect.left,e.clientY-rect.top);
  }
  state.drag=null;
 });canvas.addEventListener("pointercancel",()=>{state.drag=null;});
 canvas.addEventListener("wheel",e=>{e.preventDefault();state.zoom=clamp(state.zoom-e.deltaY*.001,0.58,1.65);resize();drawBody();},{passive:false});
 canvas.addEventListener("keydown",e=>{
  if(e.key===" "){e.preventDefault();state.playing=!state.playing;refresh();}
  else if(["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(e.key)){
   e.preventDefault();state.orbit=false;
   state.yaw+=e.key==="ArrowLeft"?-.13:e.key==="ArrowRight"?.13:0;
   state.pitch=clamp(state.pitch+(e.key==="ArrowUp"?-.12:e.key==="ArrowDown"?.12:0),-1.1,1.1);
   refresh();drawBody();
  }
 });
 window.addEventListener("resize",()=>{resize();drawBody();drawMotionChart();drawActivityChart();});
 document.addEventListener("visibilitychange",()=>{state.clock=0;});
}
function applyView(){
 const preset={hybrid:LAYERS,anatomical:["skeletal","muscle","organs"],mechanical:["skeletal","mech","circuit"],network:["skeletal","circuit","organs"]};
 state.layers=new Set(preset[state.view]||LAYERS);
 for(const b of $("layer-controls").querySelectorAll("button"))b.setAttribute("aria-pressed",String(state.layers.has(b.dataset.layer)));
}
function initSelections(){
 const selector=$("segment"),map=$("mapping");
 selector.replaceChildren();map.replaceChildren();
 for(const c of state.body.components){
  const opt=document.createElement("option");opt.value=c.id;opt.textContent=c.label.toUpperCase();selector.append(opt);
  const b=document.createElement("button");b.type="button";b.dataset.id=c.id;
  b.textContent=c.label.toUpperCase();
  const sub=document.createElement("span");
  const node=state.ontology.nodes.find(n=>n.id===c.ontology_id);
  sub.textContent=node?.name||"UNKNOWN OBJECT";b.append(sub);
  b.addEventListener("click",()=>selectBody(c.id));map.append(b);
 }
 const planeButtons=$("plane-controls");
 planeButtons.replaceChildren();
 for(const p of state.body.ecosystem_planes){
  const button=document.createElement("button");button.type="button";button.dataset.segment=p.body_segment;button.textContent=p.id.toUpperCase().replaceAll("-"," ");
  button.addEventListener("click",()=>selectBody(p.body_segment));planeButtons.append(button);
 }
 selector.value=state.selected;inspection();
}
const CI_API="https://api.github.com/repos/sonoxo/gpt-doug-llm/actions/workflows/cl1-rsi.yml/runs?per_page=1";
async function refreshCi(){
 const btn=$("refresh-ci");btn.disabled=true;$("ci-status").textContent="CHECKING PUBLIC CI";
 const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),11000);
 try{
  const r=await fetch(CI_API,{cache:"no-store",headers:{"Accept":"application/vnd.github+json"},signal:abort.signal});
  if(!r.ok)throw new Error("GitHub HTTP "+r.status);
  const data=await r.json(),run=data?.workflow_runs?.[0];
  if(!run||!/^https:\/\/github\.com\/sonoxo\/gpt-doug-llm\/actions\/runs\/\d+$/.test(run.html_url)||!Number.isFinite(Date.parse(run.updated_at)))throw new Error("No valid official CI observation");
  state.ci={source:"PUBLIC_GITHUB_ACTIONS_ONLY",status:run.conclusion||run.status,updated_at:run.updated_at,run:run.html_url};
  $("ci-status").textContent=String(state.ci.status).toUpperCase();
  $("ci-timestamp").textContent="GitHub run · "+new Date(run.updated_at).toLocaleString()+" · not body telemetry";
 }catch(e){
  state.ci={status:"UNAVAILABLE",source:"PUBLIC_GITHUB_ACTIONS_ONLY"};
  $("ci-status").textContent="UNAVAILABLE / NOT VERIFIED";
  $("ci-timestamp").textContent="GitHub API not accessible. Mechanical model remains a simulation.";
 }finally{clearTimeout(timer);btn.disabled=false;}
}
function animate(t){
 const delta=state.clock?clamp(t-state.clock,0,100):0;state.clock=t;
 if(document.visibilityState!=="hidden" && t-state.lastRender>28){
  state.lastRender=t;
  if(state.playing){
   state.motionTime+=delta*state.speed;
   const newFrame=Math.floor(state.motionTime/90)%256;
   if(newFrame!==state.frame){state.frame=newFrame;refresh();drawActivityChart();}
   if(state.orbit)state.yaw+=delta*.00019;
  }
  drawBody();
 }
 requestAnimationFrame(animate);
}
async function init(){
 resize();renderEmpty("LOADING SOURCE-DERIVED MECHANICAL ONTOLOGY");
 try{
  const [a,b]=await Promise.all([fetch("./body-ontology.json",{cache:"no-store"}),fetch("../cl1-rsi-lab/ontology.json",{cache:"no-store"})]);
  if(!a.ok||!b.ok)throw new Error("Required source ontology unavailable");
  const [body,ontology]=await Promise.all([a.json(),b.json()]);
  state.body=validateBody(body,ontology);state.ontology=ontology;
  $("map-title").textContent=body.components.length+" MECH LINKS → "+ontology.nodes.length+" CL1 SYSTEMS";
  initSelections();state.series=jointSeries(state.body);bindings();refresh();drawMotionChart();drawActivityChart();drawBody();
  requestAnimationFrame(animate);refreshCi();
 }catch(e){
  $("simulation-mode").textContent="SOURCE ERROR / NOT STARTED";
  $("body-state").textContent="UNAVAILABLE";
  renderEmpty("VALIDATED BODY SOURCE UNAVAILABLE");
  $("system-description").textContent="Required source ontology unavailable. Interactive body disabled; no synthetic substitute was fabricated. "+(e instanceof Error?e.message:"Unknown source failure");
  for(const b of document.querySelectorAll("button,input,select"))if(b.id!=="refresh-ci")b.disabled=true;
 }
}
init();
