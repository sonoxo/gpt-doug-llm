/* XUNIA global operations: read-only ontology; no vehicle control or external writes. */
(function(root,factory){const api=factory();if(typeof module==='object')module.exports=api;else root.XuniaOntology=api;})(typeof globalThis==='object'?globalThis:this,function(){
'use strict';
const hubs=[
 ['na','North America',39,-100,'Civilian relief training'],['sa','South America',-15,-60,'Environmental survey training'],
 ['eu','Europe',50,15,'Logistics training'],['af','Africa',4,21,'Water and resilience training'],
 ['as','Asia',38,95,'Infrastructure simulation'],['oc','Oceania',-24,137,'Remote research training'],['pa','Pacific',5,-151,'Ocean research simulation']
].map(([id,name,lat,lon,detail])=>({id:'hub:'+id,type:'Region',name,lat,lon,detail,source:'simulation',locationAccuracy:'schematic region anchor'}));
const units=[
 ['doug','GPT-DOUG','Orchestrator'],['nq','NQ','Candidate evaluation'],['rsi','RSI','Bounded validation loop'],['skydive','SKYDIVE','Public science observation'],['zyra','ZYRA','Ontology and policy'],['glass','GLASS ONION','Data provenance'],['cl1','CL1','Rover digital twin'],['nxyz','NXYZ','Local data layer'],['kraken','KRAKEN','Simulation world']
].map(([id,name,detail])=>({id:'module:'+id,type:'Module',name,detail,source:'conceptual'}));
const links=[['doug','nq','uses'],['nq','rsi','validates_with'],['doug','kraken','orchestrates_simulation'],['kraken','cl1','contains'],['doug','zyra','uses'],['zyra','glass','checks_provenance'],['skydive','zyra','supplies_read_only_observations'],['zyra','nxyz','models_storage']].map(([a,b,relation])=>({from:'module:'+a,to:'module:'+b,relation})).concat(hubs.map(h=>({from:'module:kraken',to:h.id,relation:'models_region'})));
const number=(v,a,b)=>typeof v==='number'&&Number.isFinite(v)&&v>=a&&v<=b;
const iso=v=>typeof v==='string'&&Number.isFinite(Date.parse(v))?new Date(v).toISOString():null;
const safeText=(v,len=120)=>typeof v==='string'?v.slice(0,len):'';
function rover(value,now=Date.now()){
 if(!value||value.source!=='simulation'||!['WA','CA','CO','TX','VA','FL'].includes(value.region)||!iso(value.time)||Math.abs(now-Date.parse(value.time))>30000||!number(value.speed_kmh,-200,200)||!number(value.battery,0,100)||!number(value.distance_km,0,1e6)||!number(value.heading_deg,0,360)||!number(value.x,-1000,1000)||!number(value.z,-1000,1000))return null;
 return {id:'asset:ix',type:'VehicleTwin',name:'IX Rover',source:'simulation',time:iso(value.time),region:value.region,speed_kmh:value.speed_kmh,battery:value.battery,distance_km:value.distance_km,heading_deg:value.heading_deg,phase:safeText(value.phase,50),x:value.x,z:value.z};
}
function events(data,received=new Date().toISOString()){
 if(!data||!Array.isArray(data.events))throw Error('Unexpected NASA EONET schema');
 const result=[],seen=new Set();
 for(const e of data.events.slice(0,40)){
  if(!e||!Array.isArray(e.geometry)||!Array.isArray(e.categories))continue;
  const g=e.geometry.filter(v=>v&&v.type==='Point'&&Array.isArray(v.coordinates)&&number(v.coordinates[0],-180,180)&&number(v.coordinates[1],-90,90)&&iso(v.date)).sort((a,b)=>Date.parse(b.date)-Date.parse(a.date))[0];
  const id='eonet:'+safeText(e.id,64);if(!g||id==='eonet:'||seen.has(id))continue;seen.add(id);
  result.push({id,type:'Observation',name:safeText(e.title)||'Natural event',category:safeText(e.categories[0]?.title)||'Natural event',lat:g.coordinates[1],lon:g.coordinates[0],time:iso(g.date),received,source:'NASA EONET public observation',detail:'Public natural event; not a real-time tracking or dispatch instruction'});
 }
 return result;
}
function kp(data,received=new Date().toISOString()){
 if(!Array.isArray(data))throw Error('Unexpected NOAA schema');
 for(let i=data.length-1;i>=0;i--){const row=data[i];if(!Array.isArray(row)||typeof row[1]!=='string'&&typeof row[1]!=='number')continue;const v=Number(row[1]),time=iso(typeof row[0]==='string'?row[0].replace(' ','T').replace(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?)$/,'$1Z'):'');if(number(v,0,9)&&time&&String(row[1]).trim()!=='')return {id:'obs:kp',type:'SpaceWeather',name:'Planetary Kp',value:v,time,received,source:'NOAA SWPC public observation'};}
 throw Error('No valid Kp sample');
}
function age(time,now=Date.now()){const t=Date.parse(time);return Number.isFinite(t)?Math.max(0,Math.floor((now-t)/1000)):Infinity;}
function status(time,ttl,now=Date.now()){return !time?'UNAVAILABLE':age(time,now)>ttl?'STALE':'RECEIVED';}
function graph(observations=[],vehicle=null,k=null){const entities=[...units,...hubs,...observations];const edges=links.map(x=>({...x}));if(vehicle){entities.push(vehicle);edges.push({from:'module:cl1',to:vehicle.id,relation:'models'}, {from:vehicle.id,to:'hub:na',relation:'simulated_region'});}if(k)entities.push(k);for(const o of [...observations,...(k?[k]:[])])edges.push({from:'module:skydive',to:o.id,relation:'observes_public_data'});return {schema:'xunia.global.ontology.v1',scope:'civilian research and training simulation',entities,relationships:edges};}
function position(lat,lon,r=1){const a=lat*Math.PI/180,b=lon*Math.PI/180;return [r*Math.cos(a)*Math.sin(b),r*Math.sin(a),r*Math.cos(a)*Math.cos(b)];}
return {hubs,units,links,rover,events,kp,age,status,graph,position};
});
