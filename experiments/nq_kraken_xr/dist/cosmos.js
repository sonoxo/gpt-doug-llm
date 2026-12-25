/* Curated scientific targets; illustrations, not ephemerides or complete universe. */
(function(root,factory){const api=factory();if(typeof module==='object')module.exports=api;else root.CosmosXR=api;})(typeof globalThis==='object'?globalThis:this,function(){
const rows=[
['sun','Sun','Solar system','G-type star','Solar system center','#ffd278','star'],
['mercury','Mercury','Solar system','Rocky planet','0.39 AU','#a39d90','rock'],
['venus','Venus','Solar system','Rocky planet','0.72 AU','#e9bb7b','cloud'],
['earth','Earth','Solar system','Rocky planet','1 AU','#74dcff','earth'],
['moon','Moon','Solar system','Natural satellite','384,400 km from Earth (mean)','#c2c3c0','rock'],
['mars','Mars','Solar system','Rocky planet','1.52 AU','#d27d51','rock'],
['jupiter','Jupiter','Solar system','Gas giant','5.2 AU','#d5ac85','band'],
['saturn','Saturn','Solar system','Gas giant','9.5 AU','#e5d0a4','ring'],
['uranus','Uranus','Solar system','Ice giant','19 AU','#9ddcd7','band'],
['neptune','Neptune','Solar system','Ice giant','30 AU','#537bdf','band'],
['pluto','Pluto','Solar system','Dwarf planet','39.5 AU (mean)','#c4a78e','rock'],
['proxima','Proxima Centauri','Nearby stars','Red dwarf star','4.25 light-years','#e99262','star'],
['sirius','Sirius','Nearby stars','Binary star system','8.6 light-years','#c2dfff','star'],
['trappist','TRAPPIST-1','Nearby stars','Red dwarf planetary system','About 40 light-years','#df9254','star'],
['orion','Orion Nebula','Milky Way','Stellar nursery','About 1,500 light-years','#daa0e5','nebula'],
['milky','Milky Way','Milky Way','Barred spiral galaxy','About 100,000 light-years across','#b8c7ff','galaxy'],
['andromeda','Andromeda (M31)','Deep cosmos','Spiral galaxy','About 2.5 million light-years','#f0cbb0','galaxy'],
['virgo','Virgo Cluster','Deep cosmos','Galaxy cluster','About 50 million light-years','#aecfff','cluster'],
['horizon','Observable universe','Deep cosmos','Cosmological horizon','About 92 billion light-years across','#c3b5ff','web']
];
const targets=rows.map(([id,name,scope,kind,distance,color,style])=>({id:'cosmos:'+id,name,scope,kind,distance,color,style,type:'CelestialTarget',source:'curated astronomy catalog',detail:kind+' · '+distance+' · illustrative non-live scene'}));
function next(i,step){return (i+step+targets.length)%targets.length;}
function addGraph(base){return {...base,entities:[...base.entities,...targets],relationships:[...base.relationships,...targets.map(t=>({from:'module:skydive',to:t.id,relation:'catalogs_celestial_target'}))]};}
function color(hex){return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255);}
function random(seed){return()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};}
function particles(t,count=3800){const rnd=random(t.id.split('').reduce((a,k)=>a+k.charCodeAt(0),0)),p=[];for(let i=0;i<count;i++){let x,y,z;const a=rnd()*Math.PI*2,r=Math.sqrt(rnd())*1.4;if(t.style==='galaxy'){const a2=(i%4)*Math.PI/2+r*3.3+(rnd()-.5)*.8;x=r*Math.cos(a2);z=r*Math.sin(a2);y=(rnd()-.5)*(.12+.2*Math.exp(-r*2));}else if(t.style==='web'){let s=(i%12)*Math.PI/6+.36*Math.sin(r*8);x=r*Math.cos(s)+(rnd()-.5)*.13;y=r*Math.sin(s)*.75+(rnd()-.5)*.15;z=(rnd()-.5)*1.2;}else if(t.style==='cluster'){const c=i%9,theta=c*2.39996,radius=(c%4)*.26+.18;x=Math.cos(theta)*radius+(rnd()-.5)*.34;y=Math.sin(theta)*radius+(rnd()-.5)*.34;z=(rnd()-.5)*1.6;}else{x=r*Math.cos(a);y=r*Math.sin(a)*.8;z=(rnd()-.5)*.8+.25*Math.sin(a*3);}p.push(x,y,z);}return p;}
return {targets,next,addGraph,color,random,particles};
});
