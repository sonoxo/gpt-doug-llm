// Deterministic, fictional civil-support tabletop. No external I/O.
export const sectors=["ALPHA","BRAVO","CHARLIE","DELTA","ECHO","FOXTROT"];
export const services=["power","communications","medical","supplies"];
export const scenarios={
 storm:{label:"Severe weather",loss:[22,18,12,16]},
 outage:{label:"Regional utility outage",loss:[35,15,10,12]},
 supply:{label:"Supply disruption",loss:[8,10,18,35]},
 migration:{label:"Quantum migration exercise",loss:[5,20,5,5]}
};
const clamp=n=>Math.max(0,Math.min(100,n));
export function initial(scenario="storm"){
 if(!Object.hasOwn(scenarios,scenario))throw Error("Unknown scenario");
 return {scenario,turn:0,budget:12,rows:sectors.map((id,i)=>({id,levels:services.map((_,j)=>clamp(100-scenarios[scenario].loss[j]-(i*7+j*3)%13)),pq:25+(i*11)%45})),log:["Exercise initialized — fictional data."]};
}
export function action(state,id,service){
 if(!sectors.includes(id)||![...services,"pq"].includes(service))throw Error("Invalid action");
 if(state.turn>=12||state.budget<=0)return state;
 const row=state.rows.find(r=>r.id===id),index=services.indexOf(service);
 if((service==="pq"?row.pq:row.levels[index])===100)return state;
 const rows=state.rows.map(r=>r.id!==id?r:{...r,pq:service==="pq"?clamp(r.pq+20):r.pq,levels:r.levels.map((v,j)=>j===index?clamp(v+18):v)});
 return {...state,budget:state.budget-1,rows,log:[...state.log,id+" / "+service+" recovery allocation"]};
}
export function advance(state){
 if(state.turn>=12)return state;
 const next=state.turn+1;
 const rows=state.rows.map((r,i)=>({...r,levels:r.levels.map((v,j)=>clamp(v+((i+j+next)%4===0?-4:2)))}));
 return {...state,turn:next,budget:Math.min(12,state.budget+2),rows,log:[...state.log,"Exercise round "+next]};
}
export function metrics(state){
 const avg=a=>Math.round(a.reduce((x,y)=>x+y,0)/a.length);
 return {continuity:avg(state.rows.flatMap(r=>r.levels)),pq:avg(state.rows.map(r=>r.pq)),critical:state.rows.filter(r=>r.levels.some(v=>v<50)).length};
}
