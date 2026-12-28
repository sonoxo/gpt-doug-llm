/* KRAKEN Internet Studio: deterministic, original, offline site generator. */
(function(root){
"use strict";
const PROFILES=Object.freeze([
 {id:"compact",name:"Compact phone",width:320,height:640,target:1},
 {id:"phone",name:"Mobile · iOS / Android",width:390,height:844,target:1},
 {id:"tablet",name:"Tablet",width:768,height:1024,target:2},
 {id:"quest",name:"Quest browser panel",width:1024,height:720,target:2},
 {id:"desktop",name:"Desktop · Mac / Windows / Linux",width:1440,height:900,target:3},
 {id:"wide",name:"Wide desktop",width:1920,height:1080,target:4}
]);
const THEMES=Object.freeze({
 ocean:{name:"Deep ocean",bg:"#101b27",panel:"#1a2c3b",text:"#f5f8fa",muted:"#b8c9d4",accent:"#8bf3ce",ink:"#10241e"},
 paper:{name:"Ivory & ink",bg:"#f6f3ec",panel:"#ffffff",text:"#202923",muted:"#4c6157",accent:"#286947",ink:"#ffffff"},
 plum:{name:"Ultraviolet",bg:"#1e182b",panel:"#302743",text:"#fcf6ff",muted:"#d6c7e6",accent:"#e5baff",ink:"#281134"}
});
const TEMPLATES=Object.freeze({
 archive:{name:"Knowledge archive",title:"Atlas of everyday science",tagline:"A field guide to discover, compare and revisit ideas.",action:"Explore the archive",section:"Reference collection",items:[
 ["Oceans & currents","Earth","Water movement and the climate system."],["Solar energy","Engineering","A primer on turning sunlight into electricity."],["Urban gardens","Ecology","Small systems for more resilient communities."],["Orbital mechanics","Space","An introduction to trajectories and gravity."],["Open data literacy","Research","How to interpret source dates and uncertainty."],["Materials lab","Engineering","Explore the properties of common materials."]]},
 market:{name:"Product catalog",title:"Fieldwork supply",tagline:"Explore a fictional collection of tools for creative and everyday projects.",action:"Browse the collection",section:"Sample catalog · no transactions",items:[
 ["Field notebook","Stationery","A compact paper notebook for observations."],["Modular desk tray","Workspace","A configurable organizer for everyday supplies."],["Travel mug","Everyday","A reusable insulated drink container."],["Canvas tote","Everyday","A simple carryall for daily errands."],["Desk lamp","Workspace","Adjustable task lighting for focused work."],["Sketch set","Stationery","A small selection of drawing materials."]]},
 media:{name:"Media library",title:"Signal library",tagline:"Curate your own creative projects and reading list.",action:"Open the library",section:"Collection · sample metadata",items:[
 ["Field notes: winter","Article","An original journal entry placeholder."],["City light studies","Photo series","A collection descriptor; no images supplied."],["Orbit journal","Article","An example long-form entry."],["Design notebook","Project","Notes for an original visual design."],["Sound sketches","Project","A listing placeholder for your own recordings."],["Studio conversations","Interview","An example interview entry."]]},
 community:{name:"Community bulletin",title:"Common ground",tagline:"A local community board for ideas, events and shared projects.",action:"Read the bulletin",section:"Sample posts · local-only",items:[
 ["Community garden","Project","Plan a volunteer planting day."],["Open studio","Event","Share work with fellow makers."],["Repair meetup","Event","Learn basic repair skills together."],["Book exchange","Project","Organize a neighborhood book swap."],["Design discussion","Ideas","Collect suggestions for public spaces."],["Learning circle","Ideas","Discuss topics for the next workshop."]]},
 dashboard:{name:"Civilian dashboard",title:"XUNIA resource observatory",tagline:"An illustrative snapshot of fictional community services.",action:"Inspect simulated indicators",section:"Demonstration data · not live",items:[
 ["Water reserve","Resources","72% · fictional sample."],["Solar supply","Energy","81% · fictional sample."],["Food reserve","Resources","65% · fictional sample."],["Learning access","Community","89% · fictional sample."],["Workshop capacity","Community","54% · fictional sample."],["Storage buffer","Energy","76% · fictional sample."]]}
});
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const clean=(s,max)=>typeof s==="string"?s.trim().slice(0,max):"";
function defaults(template="archive"){
 if(!own(TEMPLATES,template))throw Error("Unknown template");
 const t=TEMPLATES[template];
 return {version:1,template,theme:"ocean",title:t.title,tagline:t.tagline,items:t.items.map(x=>x.slice())};
}
function validate(input){
 if(!input||input.version!==1||typeof input.template!=="string"||typeof input.theme!=="string"||!own(TEMPLATES,input.template)||!own(THEMES,input.theme))throw Error("Unsupported recipe");
 if(!Array.isArray(input.items)||input.items.length<1||input.items.length>30)throw Error("Use 1–30 entries");
 const title=clean(input.title,70),tagline=clean(input.tagline,180);
 if(!title||!tagline)throw Error("Title and introduction are required");
 const items=input.items.map(row=>{
  if(!Array.isArray(row)||row.length!==3)throw Error("Each entry needs title, category and notes");
  const out=[clean(row[0],90),clean(row[1],32),clean(row[2],220)];
  if(out.some(x=>!x))throw Error("Entries cannot be blank");
  return out;
 });
 return {version:1,template:input.template,theme:input.theme,title,tagline,items};
}
const escape=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function contrast(a,b){
 const lum=h=>{const c=h.slice(1).match(/../g).map(v=>parseInt(v,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return c[0]*.2126+c[1]*.7152+c[2]*.0722;};
 const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);
}
// Bounded layout search. Geometry estimates, not a browser benchmark.
const CANDIDATES=[{card:250,gap:14,max:1320},{card:300,gap:18,max:1480},{card:340,gap:22,max:1480},{card:400,gap:24,max:1600}];
function predict(c,p){
 const inner=Math.min(p.width-32,c.max);
 return Math.max(1,Math.floor((inner+c.gap)/(c.card+c.gap)));
}
function evaluate(recipe){
 const r=validate(recipe),theme=THEMES[r.theme];
 const scores=CANDIDATES.map((c,i)=>{
  const profiles=PROFILES.map(p=>({id:p.id,name:p.name,width:p.width,target:p.target,columns:predict(c,p)}));
  const loss=profiles.reduce((s,p)=>s+Math.abs(p.columns-p.target),0);
  return {id:i,card:c.card,gap:c.gap,max:c.max,loss,profiles};
 }).sort((a,b)=>a.loss-b.loss||a.id-b.id);
 return {best:scores[0],candidates:scores,textContrast:contrast(theme.text,theme.panel),mutedContrast:contrast(theme.muted,theme.panel),buttonContrast:contrast(theme.ink,theme.accent)};
}
function generate(recipe){
 const r=validate(recipe),t=TEMPLATES[r.template],theme=THEMES[r.theme],c=evaluate(r).best;
 const cats=[...new Set(r.items.map(x=>x[1]))];
 const cards=r.items.map(x=>'<article class="entry" data-category="'+escape(x[1])+'"><div class="entry-meta">'+escape(x[1])+'</div><h2>'+escape(x[0])+'</h2><p>'+escape(x[2])+'</p><button class="save" type="button" aria-pressed="false" aria-label="Save '+escape(x[0])+'">Save entry</button></article>').join("");
 return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>'+escape(r.title)+'</title><style>'+
 ':root{color-scheme:'+(r.theme==="paper"?"light":"dark")+';--bg:'+theme.bg+';--panel:'+theme.panel+';--text:'+theme.text+';--muted:'+theme.muted+';--accent:'+theme.accent+';--ink:'+theme.ink+';--gap:'+c.gap+'px;--card:'+c.card+'px;--max:'+c.max+'px}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 system-ui,sans-serif;overflow-wrap:anywhere}a{color:var(--accent)}button,input,select{font:inherit;min-height:44px;max-width:100%;border-radius:8px;padding:9px 12px;border:1px solid var(--muted);background:var(--panel);color:var(--text)}button{cursor:pointer}button[aria-pressed=true],.cta{background:var(--accent);color:var(--ink);font-weight:700}button:focus-visible,input:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid var(--accent);outline-offset:3px}.wrap{width:calc(100% - 32px);max-width:var(--max);margin:auto}header{border-bottom:1px solid var(--muted);padding:16px 0}header .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.mark{font-weight:800;letter-spacing:.12em;font-size:12px}.hero{padding:clamp(32px,7vw,96px) 0 34px}.hero p{color:var(--muted);max-width:700px;font-size:clamp(16px,2vw,20px)}h1{font-size:clamp(30px,6vw,68px);line-height:1.12;letter-spacing:-.05em;max-width:850px;margin:0}.cta{display:inline-flex;align-items:center;min-height:44px;padding:10px 16px;border-radius:8px;text-decoration:none}.tools{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0;align-items:end}.tools label{display:grid;gap:4px;flex:1 1 180px;min-width:0;color:var(--muted)}.tools #saved{flex:0 0 auto}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,var(--card)),1fr));gap:var(--gap)}.entry{display:flex;flex-direction:column;min-width:0;padding:clamp(16px,2vw,26px);border-radius:12px;border:1px solid var(--muted);background:var(--panel)}.entry h2{font-size:clamp(19px,2.2vw,25px);line-height:1.3;margin:8px 0 0}.entry p{color:var(--muted);flex:1}.entry-meta{font-size:13px;color:var(--accent);font-weight:700}.save{align-self:start}.entry[hidden]{display:none}.section-title{font-size:22px;margin:0}.count{color:var(--muted)}footer{padding:30px 0;color:var(--muted);font-size:14px}'+
 '</style></head><body><header><div class="wrap"><span class="mark">'+escape(t.name.toUpperCase())+'</span><a href="#collection">Collection</a></div></header><main class="wrap"><section class="hero"><h1>'+escape(r.title)+'</h1><p>'+escape(r.tagline)+'</p><a class="cta" href="#collection">'+escape(t.action)+'</a></section><section id="collection" aria-labelledby="section"><h2 class="section-title" id="section">'+escape(t.section)+'</h2><div class="tools"><label>Search entries<input id="query" type="search" maxlength="100" placeholder="Search title or notes"></label><label>Category<select id="category"><option value="">All categories</option>'+cats.map(x=>'<option>'+escape(x)+'</option>').join("")+'</select></label><button id="saved" type="button" aria-pressed="false">Saved only</button></div><p id="count" class="count" role="status">'+r.items.length+' entries</p><div class="grid">'+cards+'</div></section></main><footer class="wrap">Original local demonstration · No accounts, tracking, payments or external requests. Saved entries last for this session.</footer><script>(function(){const q=document.getElementById("query"),cat=document.getElementById("category"),saved=document.getElementById("saved"),cards=Array.from(document.querySelectorAll(".entry"));function show(){let n=0;for(const card of cards){const visible=card.textContent.toLowerCase().includes(q.value.toLowerCase())&&(!cat.value||card.dataset.category===cat.value)&&(saved.getAttribute("aria-pressed")==="false"||card.querySelector("button").getAttribute("aria-pressed")==="true");card.hidden=!visible;if(visible)n++;}document.getElementById("count").textContent=n+" of "+cards.length+" entries";}q.addEventListener("input",show);cat.addEventListener("change",show);saved.addEventListener("click",()=>{saved.setAttribute("aria-pressed",saved.getAttribute("aria-pressed")==="false");show();});for(const card of cards){const b=card.querySelector("button");b.addEventListener("click",()=>{const on=b.getAttribute("aria-pressed")==="false";b.setAttribute("aria-pressed",on);b.textContent=on?"Saved":"Save entry";show();});}})();<'+ '/script></body></html>';
}
const api={PROFILES,THEMES,TEMPLATES,defaults,validate,evaluate,generate};
if(typeof module!=="undefined"&&module.exports)module.exports=api;
else root.KrakenStudio=api;
})(typeof globalThis!=="undefined"?globalThis:this);
