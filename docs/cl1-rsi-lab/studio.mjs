/* XUNIA CL1 CHARGE CORE — calculated synthetic signal visualization.
   No remote CL1 device, biology, camera, microphone, or model inference.
   All quality values on the simulator are computed from model-core.mjs. */
import {DEFAULT_CONFIG,ONTOLOGY,ONTOLOGY_EDGES,seededRandom,evaluate,noiseSweep,validateConfig,validateEvidence,validateOntologyGraph,snapshot} from "./model-core.mjs";

const $=id=>document.getElementById(id);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const fmt=(v,n=1)=>Number.isFinite(v)?v.toFixed(n):"—";
const percent=v=>v===null?"—":(100*v).toFixed(1)+"%";
const el=(tag,className,value)=>{
 const node=document.createElement(tag);
 if(className)node.className=className;
 if(value!==undefined)node.textContent=String(value);
 return node;
};
const state={
 config:{...DEFAULT_CONFIG},evaluation:evaluate(DEFAULT_CONFIG),sweep:noiseSweep(DEFAULT_CONFIG),
 playing:!window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches,
 orbit:!window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches,
 yaw:-.30,pitch:.32,zoom:1,frame:0,progress:0,lastTime:0,drawTime:0,drag:null,
 selectedNode:"source",ci:{state:"NOT_CHECKED"},evidence:null
};
const nodes=makeMesh(104),edges=makeEdges(nodes),stars=makeStars();
const fallbackCoords={source:[92,130],neural:[254,55],decoder:[276,205],denoiser:[440,205],metrics:[604,205],rsi:[677,330],ci:[432,335]};
let graphData={
 schema:"FALLBACK_UNVERIFIED",
 nodes:ONTOLOGY.map(node=>({...node,truth:"REPOSITORY_FALLBACK",source_path:"docs/cl1-rsi-lab/model-core.mjs",xy:fallbackCoords[node.id]})),
 edges:ONTOLOGY_EDGES.map(([from,to])=>({from,to,type:"legacy-fallback"}))
};
const SVGNS="http://www.w3.org/2000/svg";
function svg(tag,props={}){
 const node=document.createElementNS(SVGNS,tag);
 for(const [name,value] of Object.entries(props))node.setAttribute(name,String(value));
 return node;
}
function makeMesh(count){
 const points=[],rng=seededRandom(9871);
 for(let i=0;i<count;i++){
  const y=1-2*(i+.5)/count,theta=i*Math.PI*(3-Math.sqrt(5)),radial=Math.sqrt(1-y*y);
  const r=.76+.26*rng();
  points.push({x:Math.cos(theta)*radial*r,y:y*r,z:Math.sin(theta)*radial*r,phase:rng()*Math.PI*2,index:i});
 }
 return points;
}
function makeEdges(points){
 const lines=new Set();
 for(let i=0;i<points.length;i++){
  const a=points[i];
  const near=points.map((b,j)=>({j,d:(a.x-b.x)**2+(a.y-b.y)**2+(a.z-b.z)**2})).filter(x=>x.j!==i).sort((x,y)=>x.d-y.d).slice(0,3);
  for(const {j} of near)lines.add([Math.min(i,j),Math.max(i,j)].join(":"));
 }
 return [...lines].map(pair=>pair.split(":").map(Number));
}
function makeStars(){
 const rng=seededRandom(6421);
 return Array.from({length:115},()=>({x:rng(),y:rng(),size:.4+rng()*1.3,alpha:.11+rng()*.33}));
}
function currentFrame(){return state.frame%state.evaluation.series.rates.length;}
function refreshOutputs(){
 const c=state.config,v=state.evaluation;
 $("raw-score").textContent=percent(v.baseline.balancedAccuracy);
 $("filtered-score").textContent=percent(v.candidate.balancedAccuracy);
 $("gain-score").textContent=v.gain===null?"—":(v.gain>=0?"+":"")+(v.gain*100).toFixed(1)+"pp";
 $("error-count").textContent=String(v.candidate.fp+v.candidate.fn);
 $("frame-value").textContent=String(currentFrame()).padStart(3,"0");
 for(const [id,value] of [["seed-out",c.seed],["noise-out",fmt(c.noise,2)+" × baseline"],["threshold-out",fmt(c.threshold,2)+" × baseline"],["baseline-out",fmt(c.baseline,1)+" units"],["speed-out",fmt(c.speed,2)+"×"],["charge-out",Math.round(c.charge*100)+"%"]])$(id).textContent=String(value);
 const d=v.gain===null?null:v.gain*100;
 $("scenario-note").textContent=d===null?"INSUFFICIENT DATA":d>=.01?"IMPROVED IN THIS SCENARIO":d<-.01?"REGRESSION IN THIS SCENARIO":"NEAR BASELINE";
 $("scenario-note").style.color=d!==null&&d<-.01?"#ffbf81":"";
 $("scenario-description").textContent=
  "Seed "+c.seed+" · "+(v.candidate.tp+v.candidate.tn)+" / "+v.series.rates.length+
  " correctly classified synthetic bins · "+(v.candidate.fp+v.candidate.fn)+" errors. These are local, generated results, not held-out CI measurements.";
 $("simulation-status").textContent=state.playing?"RUNNING · SYNTHETIC":"PAUSED · SYNTHETIC";
 $("pause").textContent=state.playing?"Ⅱ PAUSE":"▶ RESUME";
 $("pause").setAttribute("aria-pressed",String(!state.playing));
 $("orbit").textContent=state.orbit?"ORBIT ON":"ORBIT OFF";
 $("orbit").setAttribute("aria-pressed",String(state.orbit));
}
function getInputs(){
 const seed=Number($("seed").value);
 return validateConfig({
  seed,noise:Number($("noise").value)/100,threshold:Number($("threshold").value)/100,
  baseline:Number($("baseline").value),charge:Number($("charge").value)/100,speed:Number($("speed").value)/100
 });
}
function recalc(){
 try{
  state.config=getInputs();
  state.evaluation=evaluate(state.config);
  state.sweep=noiseSweep(state.config);
  state.frame=0;state.progress=0;
  refreshOutputs();drawGraphs();
  $("seed").setCustomValidity("");
 }catch(err){
  $("scenario-note").textContent="INVALID INPUT / MODEL NOT CHANGED";
  $("scenario-description").textContent=err instanceof Error?err.message:"Input outside validation limits";
  $("seed").setCustomValidity("Seed must be an integer from 1 to 9999999");
 }
}
function sizeCanvas(canvas){
 const box=canvas.getBoundingClientRect(),dpr=Math.min(2,window.devicePixelRatio||1),w=Math.max(1,Math.floor(box.width)),h=Math.max(1,Math.floor(box.height));
 const pw=Math.round(w*dpr),ph=Math.round(h*dpr);
 if(canvas.width!==pw||canvas.height!==ph){canvas.width=pw;canvas.height=ph;}
 const ctx=canvas.getContext("2d",{alpha:false});
 ctx.setTransform(dpr,0,0,dpr,0,0);
 return {ctx,w,h};
}
function project(point,cx,cy,scale){
 const cyaw=Math.cos(state.yaw),syaw=Math.sin(state.yaw),cp=Math.cos(state.pitch),sp=Math.sin(state.pitch);
 const x=point.x*cyaw-point.z*syaw,depth=point.x*syaw+point.z*cyaw;
 const y=point.y*cp-depth*sp,z=point.y*sp+depth*cp;
 const perspective=2.9/(2.9-z*.38);
 return {x:cx+x*scale*perspective,y:cy-y*scale*perspective,z,r:perspective};
}
function drawNeural(time){
 const {ctx,w,h}=sizeCanvas($("neural-canvas")),cx=w*.5,cy=h*.52,R=Math.min(w,h)*.36*state.zoom;
 ctx.fillStyle="#06101d";ctx.fillRect(0,0,w,h);
 const bg=ctx.createRadialGradient(cx,cy,5,cx,cy,Math.max(w,h)*.68);
 bg.addColorStop(0,"#1d4051");bg.addColorStop(.52,"#0b2135");bg.addColorStop(1,"#060d19");
 ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
 ctx.save();ctx.strokeStyle="#5694a31e";ctx.lineWidth=1;
 for(let x=0;x<w;x+=42){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();}
 for(let y=0;y<h;y+=42){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}
 ctx.restore();
 for(const s of stars){ctx.fillStyle="rgba(190,245,249,"+s.alpha+")";ctx.beginPath();ctx.arc(s.x*w,s.y*h,s.size,0,Math.PI*2);ctx.fill();}
 ctx.save();ctx.strokeStyle="rgba(105,238,236,.17)";ctx.lineWidth=1.1;
 for(let i=0;i<4;i++){
  ctx.save();ctx.translate(cx,cy);ctx.rotate(.24+i*.42+state.yaw*.12);
  ctx.beginPath();ctx.ellipse(0,0,R*(1.16+i*.11),R*(.23+i*.055),0,0,Math.PI*2);ctx.stroke();ctx.restore();
 }
 ctx.restore();
 const points=nodes.map(node=>project(node,cx,cy,R));
 const decoded=state.evaluation.filtered[currentFrame()];
 const rate=state.evaluation.series.rates[currentFrame()]/state.config.baseline;
 const power=state.config.charge;
 const pulse=.30+.55*Math.min(2.7,rate)/2.7;
 ctx.save();ctx.globalCompositeOperation="screen";
 for(const [a,b] of edges){
  const p=points[a],q=points[b],activity=.4+.6*Math.abs(Math.sin(time*.0015+nodes[a].phase+nodes[b].phase));
  ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);
  ctx.strokeStyle="rgba(99,205,221,"+(.075+.15*power*activity)+")";
  ctx.lineWidth=Math.max(.5,(p.r+q.r)*.5);ctx.stroke();
  if(state.playing&&power>.03){
   const offset=(time*.00026*state.config.speed+nodes[a].phase*.08)%1;
   const t=offset,px=p.x+(q.x-p.x)*t,py=p.y+(q.y-p.y)*t;
   ctx.fillStyle="rgba(190,255,180,"+(.13+.5*power*activity)+")";
   ctx.beginPath();ctx.arc(px,py,1.1+power*1.2,0,Math.PI*2);ctx.fill();
  }
 }
 const sorted=points.map((p,i)=>({...p,i})).sort((a,b)=>a.z-b.z);
 for(const p of sorted){
  const active=(Math.sin(nodes[p.i].phase+currentFrame()*.1)+Math.cos(nodes[p.i].x*6+currentFrame()*.2))*.25+.5;
  const glow=power*(.18+.6*active)*(decoded?1:.5);
  const radius=(1.3+p.r*1.6)+glow*3;
  if(glow>.13){ctx.shadowColor=decoded?"#bdff8d":"#88e7ff";ctx.shadowBlur=8+glow*18;}
  ctx.fillStyle=decoded?"rgba(204,255,168,"+(.3+glow*.7)+")":"rgba(146,238,244,"+(.24+glow*.7)+")";
  ctx.beginPath();ctx.arc(p.x,p.y,radius,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;
 }
 ctx.restore();
 ctx.save();ctx.beginPath();ctx.arc(cx,cy,R*.53,0,Math.PI*2);
 const core=ctx.createRadialGradient(cx,cy,1,cx,cy,R*.62);
 core.addColorStop(0,"rgba(169,241,233,.21)");core.addColorStop(.7,"rgba(108,146,245,.045)");core.addColorStop(1,"rgba(78,191,221,0)");
 ctx.fillStyle=core;ctx.fill();
 ctx.font=Math.max(10,w/75)+"px monospace";ctx.textAlign="center";
 ctx.fillStyle="rgba(216,251,245,.8)";ctx.fillText("CL1 · SOFTWARE NEURAL TWIN",cx,cy-12);
 ctx.fillStyle="rgba(180,255,164,.93)";ctx.font="bold "+Math.max(14,w/42)+"px monospace";
 ctx.fillText(decoded?"STATE / HIGH":"STATE / LOW",cx,cy+22);
 ctx.restore();
}
function frameCharts(){
 drawSignal();drawNoise();
}
function chartGrid(ctx,w,h,x0,y0,x1,y1,stepsY=4){
 ctx.save();ctx.lineWidth=1;ctx.strokeStyle="rgba(113,153,167,.25)";ctx.fillStyle="#92adbd";ctx.font="11px monospace";
 for(let i=0;i<=stepsY;i++){const y=y0+(y1-y0)*i/stepsY;ctx.beginPath();ctx.moveTo(x0,y);ctx.lineTo(x1,y);ctx.stroke();}
 for(let i=0;i<=8;i++){const x=x0+(x1-x0)*i/8;ctx.beginPath();ctx.moveTo(x,y0);ctx.lineTo(x,y1);ctx.stroke();}
 ctx.restore();
}
function drawSignal(){
 const {ctx,w,h}=sizeCanvas($("signal-canvas"));
 ctx.fillStyle="#0b1d2b";ctx.fillRect(0,0,w,h);
 const x0=50,y0=25,x1=w-21,y1=h-43,series=state.evaluation.series,c=state.config;
 chartGrid(ctx,w,h,x0,y0,x1,y1);
 const max=Math.max(c.baseline*2.4,c.threshold*c.baseline*1.2,...series.rates);
 const toX=i=>x0+i*(x1-x0)/(series.rates.length-1);
 const toY=value=>y1-clamp(value/max,0,1)*(y1-y0);
 ctx.strokeStyle="rgba(200,255,160,.38)";ctx.lineWidth=1.2;
 for(let i=0;i<series.truth.length;i++){
  if(series.truth[i]!==1)continue;
  const x=toX(i);ctx.beginPath();ctx.moveTo(x,y0+1);ctx.lineTo(x,y0+10);ctx.stroke();
 }
 const thresholdY=toY(c.threshold*c.baseline);
 ctx.setLineDash([7,5]);ctx.strokeStyle="#c5ff8a88";ctx.beginPath();ctx.moveTo(x0,thresholdY);ctx.lineTo(x1,thresholdY);ctx.stroke();ctx.setLineDash([]);
 ctx.save();ctx.strokeStyle="#84f6fb";ctx.lineWidth=1.55;ctx.beginPath();
 series.rates.forEach((value,i)=>i?ctx.lineTo(toX(i),toY(value)):ctx.moveTo(toX(i),toY(value)));ctx.stroke();
 ctx.strokeStyle="#b69dff";ctx.lineWidth=2;ctx.beginPath();
 state.evaluation.filtered.forEach((value,i)=>{const y=y1-14-value*16;i?ctx.lineTo(toX(i),y):ctx.moveTo(toX(i),y);});ctx.stroke();
 for(let i=0;i<series.truth.length;i++){
  if(state.evaluation.filtered[i]===series.truth[i])continue;
  ctx.strokeStyle="#ffc28a";ctx.beginPath();ctx.moveTo(toX(i),y1-32);ctx.lineTo(toX(i),y1-9);ctx.stroke();
 }
 const xx=toX(currentFrame());ctx.strokeStyle="#f6f9ff";ctx.lineWidth=1.6;ctx.beginPath();ctx.moveTo(xx,y0);ctx.lineTo(xx,y1);ctx.stroke();
 ctx.restore();
 ctx.font="11px monospace";ctx.fillStyle="#9dc1c8";
 ctx.fillText("RATE / SYNTHETIC",x0,y0-8);ctx.fillText("BIN 0",x0,h-12);ctx.fillText("BIN 255",Math.max(x0,x1-57),h-12);
 ctx.textAlign="right";ctx.fillText("T = "+(c.threshold*c.baseline).toFixed(1),x1-5,Math.max(y0+12,thresholdY-7));ctx.textAlign="left";
}
function drawNoise(){
 const {ctx,w,h}=sizeCanvas($("noise-canvas"));
 ctx.fillStyle="#0c1e2c";ctx.fillRect(0,0,w,h);
 const x0=51,x1=w-25,y0=35,y1=h-42;
 chartGrid(ctx,w,h,x0,y0,x1,y1,5);
 const data=state.sweep;
 const toX=v=>x0+v/1.4*(x1-x0);
 const toY=v=>y1-(v-.4)/.6*(y1-y0);
 ctx.font="10px monospace";ctx.fillStyle="#9bb8c4";
 for(const v of [.4,.6,.8,1])ctx.fillText(Math.round(v*100)+"%",4,toY(v)+4);
 for(const [key,color] of [["baseline","#70edf6"],["candidate","#bfff8d"]]){
  ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=2.6;
  data.forEach((d,i)=>i?ctx.lineTo(toX(d.noise),toY(d[key])):ctx.moveTo(toX(d.noise),toY(d[key])));ctx.stroke();
  data.forEach(d=>{ctx.fillStyle=color;ctx.beginPath();ctx.arc(toX(d.noise),toY(d[key]),3.5,0,Math.PI*2);ctx.fill();});
 }
 const x=toX(state.config.noise);ctx.strokeStyle="#bb9eff";ctx.setLineDash([5,6]);ctx.beginPath();ctx.moveTo(x,y0);ctx.lineTo(x,y1);ctx.stroke();ctx.setLineDash([]);
 ctx.fillStyle="#adcccf";ctx.fillText("NOISE / BASELINE",x0,h-10);ctx.fillText("1.4×",x1-28,h-10);
 ctx.fillStyle="#d3f5d5";ctx.fillText("SCENARIOS × 6 / POINT",x0+5,y0+13);
}
function drawGraphs(){frameCharts();}
function graph(){
 const root=$("ontology-graph"),buttons=$("ontology-buttons");
 root.replaceChildren();buttons.replaceChildren();
 const lookup=new Map(graphData.nodes.map(node=>[node.id,node]));
 for(const edge of graphData.edges){
  const a=lookup.get(edge.from).xy,b=lookup.get(edge.to).xy;
  const line=svg("line",{class:"edge",x1:a[0],y1:a[1],x2:b[0],y2:b[1]});
  const tooltip=svg("title");tooltip.textContent=edge.from+" → "+edge.to+" / "+edge.type;line.append(tooltip);
  root.append(line);
 }
 for(const node of graphData.nodes){
  const xy=node.xy,g=svg("g",{class:"node",transform:"translate("+xy.join(",")+")",role:"button",tabindex:"0","aria-label":node.name});
  const large=graphData.nodes.length<10;
  g.append(svg("circle",{r:large?36:26,cx:0,cy:0}));
  const title=svg("text",{x:0,y:3});title.textContent=node.id.toUpperCase();g.append(title);
  const name=svg("text",{x:0,y:large?54:40,class:"sub"});name.textContent=node.name;g.append(name);
  g.addEventListener("click",()=>selectNode(node.id));
  g.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();selectNode(node.id);}});
  root.append(g);g.dataset.nodeId=node.id;
  const button=el("button",null,node.name);button.type="button";button.dataset.nodeId=node.id;button.addEventListener("click",()=>selectNode(node.id));buttons.append(button);
 }
 selectNode(graphData.nodes.some(n=>n.id===state.selectedNode)?state.selectedNode:"source");
}
function selectNode(id){
 const node=graphData.nodes.find(n=>n.id===id);
 if(!node)return;
 state.selectedNode=id;
 $("node-title").textContent=node.name;
 $("node-kind").textContent=node.kind.toUpperCase()+" / "+node.truth;
 $("node-description").textContent=node.detail;
 const link=$("node-source");
 if(link){
  link.href="https://github.com/sonoxo/gpt-doug-llm/blob/main/"+node.source_path;
  link.textContent="VIEW ATTRIBUTED SOURCE / "+node.source_path+" ↗";
 }
 for(const element of $("ontology-graph").querySelectorAll(".node"))element.classList.toggle("selected",element.dataset.nodeId===id);
 for(const element of $("ontology-buttons").querySelectorAll("button"))element.setAttribute("aria-pressed",String(element.dataset.nodeId===id));
}
async function loadOntology(){
 const status=$("ontology-state");
 try{
  const response=await fetch("./ontology.json",{cache:"no-store"});
  if(!response.ok)throw new Error("HTTP "+response.status);
  graphData=validateOntologyGraph(await response.json());
  graph();
  status.textContent=graphData.nodes.length+" OBJECTS / "+graphData.edges.length+" DIRECTED LINKS";
 }catch{
  graph();
  status.textContent="7-OBJECT FALLBACK / VERSIONED ONTOLOGY UNAVAILABLE";
 }
}
async function loadEvidence(){
 const box=$("evidence-chart");
 try{
  const response=await fetch("./ci-evidence.json",{cache:"no-store"});
  if(!response.ok)throw new Error("HTTP "+response.status);
  const evidence=validateEvidence(await response.json());
  state.evidence=evidence;
  const frag=document.createDocumentFragment();
  for(const m of evidence.measurements){
   const row=el("div","evidence-row"),line=el("div"),name=el("span",null,m.label),value=el("strong",null,(m.quality*100).toFixed(2)+"%");
   line.append(name,value);row.append(line);
   const track=el("div","evidence-track"),fill=el("div","evidence-fill");
   fill.style.width=(m.quality*100).toFixed(2)+"%";track.append(fill);row.append(track);
   const a=el("a",null,"VIEW VERIFIED SOURCE RUN ↗");a.href=m.run;a.target="_blank";a.rel="noopener noreferrer";row.append(a);
   frag.append(row);
  }
  box.replaceChildren(frag);
  $("evidence-note").textContent=evidence.limit;
 }catch{
  box.replaceChildren(el("p",null,"Historical CI evidence unavailable. No historical scores can be verified here."));
  $("evidence-note").textContent="This panel intentionally does not substitute simulated measurements for missing official CI evidence.";
 }
}
const CI_URL="https://api.github.com/repos/sonoxo/gpt-doug-llm/actions/workflows/cl1-rsi.yml/runs?per_page=1";
async function refreshCI(){
 const button=$("refresh-ci");button.disabled=true;$("ci-status").textContent="FETCHING PUBLIC CI";
 const ac=new AbortController(),timer=setTimeout(()=>ac.abort(),12000);
 try{
  const res=await fetch(CI_URL,{headers:{"Accept":"application/vnd.github+json"},cache:"no-store",signal:ac.signal});
  if(!res.ok)throw new Error("GitHub HTTP "+res.status);
  const data=await res.json(),run=data?.workflow_runs?.[0];
  if(!run||typeof run.status!=="string"||!/^https:\/\/github\.com\/sonoxo\/gpt-doug-llm\/actions\/runs\/\d+$/.test(run.html_url))throw new Error("No valid workflow run in public response");
  const when=Date.parse(run.updated_at);
  if(!Number.isFinite(when))throw new Error("Unusable source timestamp");
  state.ci={state:"PUBLIC_GITHUB_WORKFLOW",conclusion:run.conclusion||null,status:run.status,updatedAt:new Date(when).toISOString(),url:run.html_url,id:run.id};
  $("ci-status").textContent=(run.conclusion||run.status).toUpperCase();
  $("ci-detail").textContent="Workflow #"+run.id+" · updated "+new Date(when).toLocaleString()+" · public GitHub API";
 }catch(err){
  state.ci={state:"UNAVAILABLE",error:err instanceof Error?err.message:"Unknown error"};
  $("ci-status").textContent="UNAVAILABLE / UNVERIFIED";
  $("ci-detail").textContent="Public CI lookup failed. No previous run is displayed as fresh. "+state.ci.error;
 }finally{
  clearTimeout(timer);button.disabled=false;
 }
}
function bind(){
 for(const id of ["noise","threshold","baseline","speed"])$(id).addEventListener("input",recalc);
 $("seed").addEventListener("change",recalc);
 $("charge").addEventListener("input",()=>{const charge=Number($("charge").value)/100;state.config.charge=charge;$("charge-out").textContent=Math.round(charge*100)+"%";});
 $("rerun").addEventListener("click",recalc);
 $("randomize").addEventListener("click",()=>{$("seed").value=String(1+Math.floor(Math.random()*9999998));recalc();});
 $("pause").addEventListener("click",()=>{state.playing=!state.playing;refreshOutputs();});
 $("step").addEventListener("click",()=>{state.playing=false;state.frame=(currentFrame()+1)%256;refreshOutputs();drawSignal();drawNeural(performance.now());});
 $("orbit").addEventListener("click",()=>{state.orbit=!state.orbit;refreshOutputs();});
 $("recenter").addEventListener("click",()=>{state.yaw=-.3;state.pitch=.32;state.zoom=1;state.orbit=true;refreshOutputs();});
 const canvas=$("neural-canvas");
 canvas.addEventListener("pointerdown",e=>{state.drag={x:e.clientX,y:e.clientY,id:e.pointerId};canvas.setPointerCapture(e.pointerId);});
 canvas.addEventListener("pointermove",e=>{
  if(!state.drag||e.pointerId!==state.drag.id)return;
  state.yaw+=((e.clientX-state.drag.x)*.008);
  state.pitch=clamp(state.pitch+((e.clientY-state.drag.y)*.006),-1.25,1.25);
  state.drag.x=e.clientX;state.drag.y=e.clientY;state.orbit=false;
  $("camera-text").textContent="MANUAL";
  refreshOutputs();
 });
 canvas.addEventListener("pointerup",()=>{state.drag=null;});
 canvas.addEventListener("pointercancel",()=>{state.drag=null;});
 canvas.addEventListener("wheel",e=>{e.preventDefault();state.zoom=clamp(state.zoom-e.deltaY*.001,0.7,1.45);},{passive:false});
 canvas.addEventListener("keydown",e=>{
  if(e.code==="Space"){e.preventDefault();state.playing=!state.playing;refreshOutputs();}
  else if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();state.orbit=false;state.yaw+=(e.key==="ArrowLeft"?-.12:.12);refreshOutputs();}
  else if(e.key==="ArrowUp"||e.key==="ArrowDown"){e.preventDefault();state.pitch=clamp(state.pitch+(e.key==="ArrowUp"?-.12:.12),-1.25,1.25);}
 });
 $("refresh-ci").addEventListener("click",refreshCI);
 $("export").addEventListener("click",()=>{
  const data=snapshot(state.evaluation,state.sweep,state.ci);
  data.historicalPublicCIMeasurements=state.evidence?.measurements??null;
  data.ontologyLineage={schema:graphData.schema,nodeCount:graphData.nodes.length,edgeCount:graphData.edges.length,repository:"sonoxo/gpt-doug-llm",source:"docs/cl1-rsi-lab/ontology.json",hardwareConnected:false};
  const blob=new Blob([JSON.stringify(data,null,2)],{type:"application/json"});
  saveURL(URL.createObjectURL(blob),"gpt-doug-cl1-rsi-synthetic-snapshot.json",true);
 });
 $("save").addEventListener("click",()=>{
  $("neural-canvas").toBlob(blob=>{if(blob)saveURL(URL.createObjectURL(blob),"gpt-doug-cl1-charge-core.png",true);},"image/png");
 });
 document.addEventListener("visibilitychange",()=>{state.lastTime=0;});
 window.addEventListener("resize",()=>{drawGraphs();drawNeural(performance.now());});
}
function saveURL(url,filename,revoke){
 const a=document.createElement("a");a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();
 if(revoke)setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function animate(time){
 const dt=state.lastTime?clamp(time-state.lastTime,0,100):0;
 state.lastTime=time;
 if(document.visibilityState!=="hidden"&&time-state.drawTime>28){
  state.drawTime=time;
  if(state.playing){
   state.progress+=dt/90*state.config.speed;
   if(state.progress>=1){
    const advance=Math.floor(state.progress);
    state.frame=(state.frame+advance)%256;
    state.progress-=advance;
    $("frame-value").textContent=String(state.frame).padStart(3,"0");
    drawSignal();
   }
   if(state.orbit){state.yaw+=dt*.00017;$("camera-text").textContent="ORBITAL";}
  }
  drawNeural(time);
 }
 requestAnimationFrame(animate);
}
graph();bind();refreshOutputs();drawGraphs();drawNeural(0);loadOntology();loadEvidence();refreshCI();
setInterval(()=>{if(document.visibilityState==="visible"&&!$("refresh-ci").disabled)refreshCI();},180000);
requestAnimationFrame(animate);
