/* GPT-DOUG-LLM / RSI EVIDENCE ATLAS
 * Read-only, static, sourced research records. Not proof of AGI, not model
 * training data, not auto-deployment, not a privileged integration.
 */
const $=id=>document.getElementById(id);
const NS="http://www.w3.org/2000/svg";
const ROOT="https://github.com/sonoxo/gpt-doug-llm/blob/main/";
const CATALOG="../../intel/sources/rsi-singularity-2026-12-01.json";
const GRAPH="../../ontology/rsi-external-evidence-2026-12.json";
const app={catalog:null,graph:null,selected:null};
function svg(name,attrs={}){
 const el=document.createElementNS(NS,name);
 for(const [key,val] of Object.entries(attrs))el.setAttribute(key,String(val));
 return el;
}
function label(id){
 return id.replace(/^source:/,"").replace(/[-_]/g," ").replace("rsi ","RSI ");
}
function sourceById(id){return app.catalog?.source_records.find(x=>"source:"+x.id===id);}
function openNode(id){
 const node=app.graph?.nodes.find(x=>x.id===id);
 if(!node)return;
 app.selected=id;
 const source=sourceById(id),url=source?.url||ROOT+node.path;
 $("inspect-kind").textContent=(source?.kind||node.type).replaceAll("_"," ").toUpperCase()+" / "+(source?.evidence_grade||node.action);
 $("inspect-title").textContent=source?.title||id.replaceAll("-"," ").toUpperCase();
 $("inspect-claim").textContent=source?.claim||"Existing GPT-DOUG-LLM source module. This node is a documented research connection, not proof that its service is currently running or authorized.";
 $("inspect-limit").textContent=source?.limitation||"Declared repository integration only. Changes must pass isolated benchmarks, policy checks, regression testing and human approval.";
 $("inspect-status").textContent=source?
   "REFERENCE ONLY / LOCAL VERIFICATION UNPERFORMED / LINKED, NOT DOWNLOADED":
   "REPOSITORY CODE SOURCE / NO EXECUTION AUTHORIZED BY THIS WEB INTERFACE";
 $("inspect-source").href=url;
 $("inspect-source").textContent=(source?"OPEN ORIGINAL RESEARCH SOURCE":"OPEN REPOSITORY SOURCE")+" ↗";
 for(const g of $("evidence-graph").querySelectorAll(".graph-node"))g.classList.toggle("active",g.dataset.id===id);
 for(const g of $("evidence-graph").querySelectorAll(".edge"))g.classList.toggle("highlight",g.dataset.from===id||g.dataset.to===id);
 for(const card of $("source-list").querySelectorAll(".source-card"))card.style.borderColor=(card.dataset.id===id)?"#c2ff99":"";
}
function graph(){
 const root=$("evidence-graph"),nodes=app.graph.nodes,targets=nodes.filter(n=>n.type!=="external_evidence"),sources=nodes.filter(n=>n.type==="external_evidence");
 const coords=new Map();
 sources.forEach((n,i)=>{
  const a=-Math.PI/2+i*2*Math.PI/sources.length;
  coords.set(n.id,[460+345*Math.cos(a),305+247*Math.sin(a)]);
 });
 targets.forEach((n,i)=>{
  const a=-Math.PI/2+i*2*Math.PI/targets.length;
  coords.set(n.id,[460+150*Math.cos(a),305+118*Math.sin(a)]);
 });
 root.replaceChildren();
 for(const edge of app.graph.edges){
  const a=coords.get(edge.from),b=coords.get(edge.to);
  if(!a||!b)continue;
  const line=svg("line",{class:"edge",x1:a[0],y1:a[1],x2:b[0],y2:b[1],"data-from":edge.from,"data-to":edge.to});
  line.dataset.from=edge.from;line.dataset.to=edge.to;
  const title=svg("title");title.textContent=edge.relationship+" / NO EXECUTION AUTHORITY";line.append(title);root.append(line);
 }
 for(const item of nodes){
  const [x,y]=coords.get(item.id),isSource=item.type==="external_evidence",r=isSource?19:32;
  const group=svg("g",{class:"graph-node "+(isSource?"source":"target"),role:"button",tabindex:0,transform:"translate("+x+","+y+")","aria-label":isSource?sourceById(item.id)?.title||label(item.id):item.id});
  group.dataset.id=item.id;group.append(svg("circle",{r,cx:0,cy:0}));
  const code=svg("text",{x:0,y:3});code.textContent=isSource?"R":item.id.split("-")[0].toUpperCase().slice(0,5);group.append(code);
  const name=svg("text",{x:0,y:r+14,class:"caption"});name.textContent=isSource?item.id.slice(7).split("-").slice(0,2).join(" ").toUpperCase():item.id.replaceAll("-"," ").toUpperCase().slice(0,24);group.append(name);
  const title=svg("title");title.textContent=sourceById(item.id)?.title||item.id;group.append(title);
  group.addEventListener("click",()=>openNode(item.id));
  group.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();openNode(item.id);}});
  root.append(group);
 }
}
function renderCards(){
 const filter=$("kind-filter").value,q=$("source-search").value.trim().toLowerCase();
 const rows=app.catalog.source_records.filter(r=>
  (filter==="all"||r.kind===filter)&&
  [r.id,r.title,r.claim,r.limitation,r.kind].join(" ").toLowerCase().includes(q));
 const fragment=document.createDocumentFragment();
 for(const r of rows){
  const card=document.createElement("article");card.className="source-card";card.dataset.id="source:"+r.id;
  const kind=document.createElement("span");kind.className="type";kind.textContent=r.kind.replaceAll("_"," ").toUpperCase();
  const title=document.createElement("h3");title.textContent=r.title;
  const date=document.createElement("span");date.className="date";date.textContent=r.published_at?"PUBLISHED "+r.published_at:"DATE NOT VERIFIED · LINK CHECKED IN CATALOG";
  const claim=document.createElement("p");claim.textContent=r.claim;
  const caution=document.createElement("p");caution.className="caution";caution.textContent="LIMIT / "+r.limitation;
  const button=document.createElement("button");button.type="button";button.textContent="INSPECT EVIDENCE ↗";button.addEventListener("click",()=>{openNode("source:"+r.id);$("inspect-title").scrollIntoView({block:"center",behavior:window.matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"});});
  card.append(kind,title,date,claim,caution,button);fragment.append(card);
 }
 $("source-list").replaceChildren(fragment);
 if(!rows.length)$("source-list").textContent="No records match these filters.";
 $("filter-summary").textContent=rows.length+" / "+app.catalog.source_records.length+" MATCHING SOURCES";
}
function basicValidation(catalog,graph){
 if(!catalog||catalog.schema!=="gpt-doug-llm/rsi-evidence-catalog/v1"||catalog.coverage!=="SELECTED_PRIMARY_AND_OPEN_ARTIFACTS_NOT_ALL_INTERNET"||!Array.isArray(catalog.source_records)||catalog.source_records.length!==13||catalog.auto_run!==false||catalog.auto_install!==false||catalog.auto_merge!==false)return false;
 if(!graph||graph.schema!=="gpt-doug-llm/rsi-external-evidence-ontology/v1"||graph.invariants?.requires_human_review!==true||graph.invariants?.claim_singularity_proven!==false||!Array.isArray(graph.nodes)||graph.nodes.length!==19||!Array.isArray(graph.edges)||graph.edges.length!==19)return false;
 const names=new Set(graph.nodes.map(x=>x.id));
 if(names.size!==19||graph.edges.some(e=>!names.has(e.from)||!names.has(e.to)||e.execution_authority!==false))return false;
 if(catalog.source_records.some(s=>!names.has("source:"+s.id)||s.governance_status!=="REFERENCE_ONLY"||s.local_verification!=="UNPERFORMED"||!/^https:\/\/(metr\.org|arxiv\.org|github\.com|forecastingresearch\.org|money\.whatfinger\.com)\//.test(s.url)))return false;
 return true;
}
async function main(){
 try{
  const [r1,r2]=await Promise.all([fetch(CATALOG,{cache:"no-store"}),fetch(GRAPH,{cache:"no-store"})]);
  if(!r1.ok||!r2.ok)throw Error("Evidence files missing");
  const [catalog,ontology]=await Promise.all([r1.json(),r2.json()]);
  if(!basicValidation(catalog,ontology))throw Error("Source integrity contract not satisfied");
  app.catalog=catalog;app.graph=ontology;
  $("total-count").textContent=String(catalog.source_records.length);
  $("node-count").textContent=String(ontology.nodes.length);
  $("edge-count").textContent=String(ontology.edges.length);
  $("fetch-status").textContent="SOURCE VERIFIED";
  $("fetch-status").style.fontSize="clamp(14px,1.6vw,25px)";
  $("source-search").addEventListener("input",renderCards);
  $("kind-filter").addEventListener("change",renderCards);
  graph();renderCards();openNode("source:fox-lipson-20261130");
 }catch{
  $("fetch-status").textContent="UNAVAILABLE";
  $("source-list").textContent="Evidence source unavailable or invalid. No records are presented as verified.";
  $("inspect-kind").textContent="SOURCE VERIFICATION FAILED";
  $("inspect-limit").textContent="The atlas refuses to display unvalidated public sources as authoritative research.";
 }
}
main();
