/* Civilian synthetic digital twin lab. No actuator, private location, or targeting interfaces. */
(function(root,factory){const api=factory();if(typeof module==='object')module.exports=api;else root.CL1Training=api;})(typeof globalThis==='object'?globalThis:this,function(){
'use strict';
const assets=[
 {id:'asset:relief-rover',name:'IX Relief Rover',kind:'VehicleTwin',detail:'Survey and supply delivery (simulation)',color:[.82,.62,.29,1]},
 {id:'asset:atlas-mech',name:'ATLAS Service Mech',kind:'MechTwin',detail:'Infrastructure maintenance (simulation)',color:[.53,.73,.81,1]},
 {id:'asset:zyra-android',name:'ZYRA Android',kind:'AndroidTwin',detail:'Environmental inspection (simulation)',color:[.55,.87,.7,1]}
];
const sites=['Coastal research','Mountain ecology','Urban resilience'];
const tasks=['Survey terrain','Inspect sensor','Return to station'];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const elev=(x,z,site)=>.11*Math.sin(x*3.8+site)*Math.cos(z*3.1)+.035*Math.sin(z*12+x*4)+.12*site*Math.exp(-((x-1.4)**2+(z+1.0)**2)*1.2);
function create(){return {asset:0,site:0,tick:0,time:0,distance:0,battery:100,progress:0,task:0,run:false,replay:false,cursor:0,history:[],quality:2,fps:0,frameMs:0,samples:[],lastFrame:null,low:0,high:0,audit:[],candidate:null};}
function record(s,msg){s.audit.push({tick:s.tick,message:msg});if(s.audit.length>60)s.audit.shift();}
function reset(s){s.tick=0;s.time=0;s.distance=0;s.battery=100;s.progress=0;s.task=0;s.run=false;s.replay=false;s.cursor=0;s.history=[];s.candidate=null;record(s,'Scenario reset');}
function selectAsset(s,step=1){s.asset=(s.asset+step+assets.length)%assets.length;reset(s);record(s,'Selected '+assets[s.asset].name);}
function selectSite(s){s.site=(s.site+1)%sites.length;reset(s);record(s,'Selected '+sites[s.site]);}
function snapshot(s){return {tick:s.tick,time:s.time,distance:s.distance,battery:s.battery,progress:s.progress,task:s.task};}
function evaluate(s){
 // Four bounded simulation candidates, deterministic score and independent invariant gate.
 const choices=[.45,.67,.88,1.15].map(speed=>({speed,energy:speed*speed*.42,score:speed*3-speed*speed*1.6}));
 const allowed=choices.filter(c=>c.energy<=.4&&s.battery>5).sort((a,b)=>b.score-a.score);
 const best=allowed[0]||null,valid=!!best&&Number.isFinite(best.score)&&best.speed<=1&&best.energy>=0&&best.energy<=.4;
 s.candidate=valid?best:null;record(s,valid?'NQ evaluated 4 · RSI accepted bounded simulation candidate':'RSI rejected all candidates');return s.candidate;
}
function step(s,dt){if(!s.run||s.replay)return;dt=clamp(dt,0,.15);if(!s.candidate&&!evaluate(s)){s.run=false;return;}s.tick++;s.time+=dt;s.distance+=s.candidate.speed*dt;s.battery=clamp(s.battery-s.candidate.energy*dt,0,100);s.progress=clamp(s.progress+dt*7*s.candidate.speed,0,100);if(s.progress===100){s.task++;s.progress=0;s.candidate=null;if(s.task>=tasks.length){s.task=tasks.length-1;s.progress=100;s.run=false;record(s,'Scenario complete');}}if(s.battery<=5){s.run=false;record(s,'Energy reserve stop');}if(s.tick%3===0){s.history.push(snapshot(s));if(s.history.length>600)s.history.shift();}}
function toggle(s){if(s.replay){s.replay=false;return;}if(s.progress===100)reset(s);s.run=!s.run;if(s.run&&!evaluate(s))s.run=false;}
function replay(s){s.run=false;if(!s.history.length)return false;s.replay=!s.replay;s.cursor=0;return s.replay;}
function seek(s,step=1){if(!s.history.length)return;s.replay=true;s.run=false;s.cursor=clamp(s.cursor+step,0,s.history.length-1);}
function current(s){return s.replay?s.history[s.cursor]||snapshot(s):snapshot(s);}
function frame(s,t){if(s.lastFrame!==null){const ms=t-s.lastFrame;if(ms>0&&ms<150){s.samples.push(ms);if(s.samples.length>90)s.samples.shift();s.frameMs=s.samples.reduce((a,b)=>a+b,0)/s.samples.length;s.fps=1000/s.frameMs;if(s.samples.length>=45){if(s.frameMs>18){s.low++;s.high=0;}else if(s.frameMs<11.5){s.high++;s.low=0;}else{s.low=s.high=0;}if(s.low>=45&&s.quality>0){s.quality--;s.low=0;record(s,'RSI reduced visual detail');}if(s.high>=90&&s.quality<2){s.quality++;s.high=0;record(s,'RSI increased visual detail');}}}}s.lastFrame=t;}
function terrain(site,quality){const verts=[],lines=[],n=[16,24,36][quality],size=3.5;for(let iz=0;iz<n;iz++)for(let ix=0;ix<n;ix++){const x=(ix/n-.5)*size,z=(iz/n-.5)*size,d=size/n,pts=[[x,elev(x,z,site),z],[x+d,elev(x+d,z,site),z],[x+d,elev(x+d,z+d,site),z+d],[x,elev(x,z+d,site),z+d]];let target=verts;for(let k of [0,1,2,0,2,3])target.push(...pts[k]);if((ix+iz)%3===0)lines.push(...pts[0],...pts[1],...pts[0],...pts[3]);}return {verts,lines};}
function box(a,x,y,z,w,h,d){const q=[[x-w/2,y-h/2,z-d/2],[x+w/2,y-h/2,z-d/2],[x+w/2,y+h/2,z-d/2],[x-w/2,y+h/2,z-d/2],[x-w/2,y-h/2,z+d/2],[x+w/2,y-h/2,z+d/2],[x+w/2,y+h/2,z+d/2],[x-w/2,y+h/2,z+d/2]];for(const i of [0,1,2,0,2,3,4,6,5,4,7,6,0,4,5,0,5,1,3,2,6,3,6,7,0,3,7,0,7,4,1,5,6,1,6,2])a.push(...q[i]);}
function mesh(s){const colors=[[],[],[]],v=current(s),x=Math.sin(v.distance*.37)*.85,z=Math.cos(v.distance*.29)*.66,y=elev(x,z,s.site),B=(i,dx,dy,dz,w,h,d)=>box(colors[i],x+dx,y+dy,z+dz,w,h,d);if(s.asset===0){B(0,0,.22,0,.78,.27,1.12);B(1,0,.42,-.12,.52,.28,.54);B(2,0,.57,-.12,.42,.035,.44);for(const a of [-1,1])for(const b of [-1,1])B(1,a*.43,.16,b*.36,.20,.30,.31);B(2,0,.25,.58,.52,.065,.025);}else {const h=s.asset===1?1.36:1.08,w=s.asset===1?.46:.30;B(0,0,h*.62,0,w,h*.32,w*.66);B(1,0,h*.88,0,w*.62,h*.19,w*.52);B(2,0,h*.90,w*.27,w*.48,.035,.025);B(1,0,h*.43,0,w*.8,h*.15,w*.58);for(const side of [-1,1]){B(0,side*w*.29,h*.21,0,w*.39,h*.39,w*.56);B(1,side*w*.29,.065,.035,w*.48,.13,w*.79);B(0,side*w*.72,h*.59,0,w*.34,h*.35,w*.35);B(1,side*w*.72,h*.37,0,w*.27,h*.11,w*.28);}B(2,0,h*.64,w*.34,w*.26,.07,.025);}return colors;}
function graph(s){return {entities:[...assets.map(a=>({id:a.id,type:a.kind,name:a.name,detail:a.detail,source:'simulation'})),{id:'scenario:training',type:'Scenario',name:sites[s.site],detail:tasks[current(s).task],source:'simulation'}],relationships:[...assets.map(a=>({from:'module:cl1',to:a.id,relation:'models'})),{from:'module:kraken',to:'scenario:training',relation:'hosts_training'},{from:'scenario:training',to:assets[s.asset].id,relation:'simulates'}]};}
return {assets,sites,tasks,create,reset,selectAsset,selectSite,evaluate,step,toggle,replay,seek,current,frame,terrain,mesh,graph};
});
