import {initial,action,advance,metrics,scenarios,services,sectors} from "./core.mjs";
const $=id=>document.getElementById(id);
let state=initial(),selected=sectors[0];
const elem=(tag,txt,cls)=>{const el=document.createElement(tag);if(txt!==undefined)el.textContent=txt;if(cls)el.className=cls;return el;};
for(const [key,s] of Object.entries(scenarios)){const o=elem("option",s.label);o.value=key;$("scenario").append(o);}
function render(){
 const m=metrics(state);
 $("kpis").replaceChildren(...[["Continuity",m.continuity+"%"],["PQ migration",m.pq+"%"],["Support credits",state.budget],["Round",state.turn+"/12"]].map(([a,b])=>{const x=elem("div",undefined,"kpi");x.append(elem("small",a),elem("strong",b));return x;}));
 $("grid").replaceChildren(...state.rows.map(r=>{const b=elem("button",r.id,"zone");b.type="button";b.setAttribute("aria-pressed",String(r.id===selected));b.append(elem("span","Continuity "+Math.round(r.levels.reduce((a,b)=>a+b,0)/4)+"%"),elem("span","PQ "+r.pq+"%"));b.onclick=()=>{selected=r.id;render();};return b;}));
 const row=state.rows.find(r=>r.id===selected);
 $("selected").textContent=selected+" · "+m.critical+" zones with service below 50%";
 $("bars").replaceChildren(...[...services,"pq"].map((name,i)=>{const v=i===4?row.pq:row.levels[i];const b=elem("div",undefined,"bar"),p=elem("progress");p.max=100;p.value=v;p.setAttribute("aria-label",name);b.append(elem("span",name),p,elem("span",v+"%"));return b;}));
 $("actions").replaceChildren(...[...services,"pq"].map((name,i)=>{const b=elem("button",name==="pq"?"Allocate migration support":"Restore "+name);b.disabled=state.budget===0||state.turn>=12||(i===4?row.pq:row.levels[i])===100;b.onclick=()=>{state=action(state,selected,name);render();};return b;}));
 $("log").replaceChildren(...state.log.slice(-20).reverse().map(x=>elem("li",x)));
 $("next").disabled=state.turn>=12;
}
$("reset").onclick=()=>{state=initial($("scenario").value);selected=sectors[0];render();};
$("next").onclick=()=>{state=advance(state);render();};
$("export").onclick=()=>{const data={exercise_only:true,model:"fictional civil-support tabletop",...state,metrics:metrics(state)};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=elem("a");a.href=url;a.download="xunia-exercise-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
render();