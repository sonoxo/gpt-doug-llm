import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {BODY_SCHEMA,POSES,LAYERS,validateBody,poseAt,linkSegments,jointSeries,mechanicalSnapshot} from "../docs/humanoid-mech/mechanics.mjs";
const body=JSON.parse(readFileSync(new URL("../docs/humanoid-mech/body-ontology.json",import.meta.url),"utf8"));
const ontology=JSON.parse(readFileSync(new URL("../docs/cl1-rsi-lab/ontology.json",import.meta.url),"utf8"));
test("humanoid model is real source-derived 19-link mechanics and 18 canonical CL1 mappings",()=>{
 const model=validateBody(body,ontology);
 assert.equal(model.schema,BODY_SCHEMA);
 assert.equal(model.components.length,19);
 assert.equal(model.relations.length,18);
 assert.equal(model.components.filter(c=>c.parent===null)[0].id,"pelvis");
 assert.equal(ontology.nodes.length,18);
 assert.ok(model.components.every(c=>ontology.nodes.some(n=>n.id===c.ontology_id)));
 assert.equal(model.hardware_connected,false);
 assert.equal(model.actuation_enabled,false);
 assert.equal(model.biological_measurements,false);
 assert.equal(Number(model.components.reduce((n,c)=>n+c.estimated_bone_proxy_mass_kg,0).toFixed(5)),10.5);
});
test("joint geometry and poses are finite, bounded, and deterministic",()=>{
 for(const name of POSES){
  const a=poseAt(body,1250,name,.7),b=poseAt(body,1250,name,.7);
  assert.deepEqual(a,b);
  assert.equal(a.source,"SYNTHETIC_KINEMATICS");
  assert.equal(a.hardware,false);
  for(const value of Object.values(a.points))assert.ok(value.every(Number.isFinite));
  assert.ok(a.angles.left_forearm>=0&&a.angles.left_forearm<=140);
  assert.ok(a.angles.left_lower_leg>=0&&a.angles.left_lower_leg<=135);
  assert.equal(linkSegments(body,a).length,18);
 }
 assert.notDeepEqual(poseAt(body,500,"walk").points,poseAt(body,2000,"walk").points);
 assert.notDeepEqual(poseAt(body,500,"walk").points,poseAt(body,500,"idle").points);
});
test("joint charts actually derive from simulated kinematic time progression",()=>{
 const series=jointSeries(body,"walk",.68,72);
 assert.equal(series.length,72);
 assert.notEqual(series[4].leftElbow,series[20].leftElbow);
 assert.ok(series.every(x=>Number.isFinite(x.leftElbow)&&Number.isFinite(x.rightKnee)));
 assert.deepEqual(jointSeries(body,"walk",.68,72),series);
 assert.throws(()=>jointSeries(body,"walk",.68,1000));
});
test("invalid kinematics cannot spill into unbounded hardware or graphics state",()=>{
 for(const bad of [[0,"fly",.5],[Infinity,"idle",.5],[0,"idle",-1],[0,"idle",2]]){
  assert.throws(()=>poseAt(body,...bad));
 }
 assert.throws(()=>validateBody({...body,hardware_connected:true},ontology));
 assert.throws(()=>validateBody({...body,actuation_enabled:true},ontology));
 assert.throws(()=>validateBody({...body,biological_measurements:true},ontology));
 assert.throws(()=>validateBody({...body,components:body.components.slice(1)},ontology));
 assert.throws(()=>validateBody({...body,relations:body.relations.slice(1)},ontology));
 assert.throws(()=>validateBody({...body,components:body.components.map(c=>c.id==="pelvis"?{...c,parent:"left_foot"}:c)},ontology));
 assert.throws(()=>validateBody({...body,components:body.components.map(c=>c.id==="cranium"?{...c,ontology_id:"invented"}:c)},ontology));
 assert.throws(()=>validateBody(body,{...ontology,device_state:{physical_cl1_connected:true}}));
});
test("export has honest sources and no private data or synthetic-to-live escalation",()=>{
 const sample=mechanicalSnapshot(body,poseAt(body,65,"scan",.8),"left_forearm",{kind:"GENERATED",value:5},{status:"UNAVAILABLE"});
 assert.equal(sample.simulation_only,true);
 assert.equal(sample.physical_hardware_connected,false);
 assert.equal(sample.biological_measurements,false);
 assert.equal(sample.selected_segment.ontology_id,"source");
 assert.equal(sample.public_github_workflow.status,"UNAVAILABLE");
 assert.equal(sample.pose,"scan");
 assert.ok(sample.note.includes("synthetic"));
});
test("interface has original human+mech canvas controls, provenance and free browser-only runtime",()=>{
 const html=readFileSync(new URL("../docs/humanoid-mech/index.html",import.meta.url),"utf8");
 const js=readFileSync(new URL("../docs/humanoid-mech/app.mjs",import.meta.url),"utf8");
 const css=readFileSync(new URL("../docs/humanoid-mech/style.css",import.meta.url),"utf8");
 for(const id of ["body-canvas","motion-chart","signal-chart","segment","pose","energy","speed","explode","layer-controls","viewmode","pause","step","orbit","front","side","reset","inspect-id","system-name","mapping","refresh-ci","download-json","download-png"]){
  assert.ok(html.includes('id="'+id+'"'),"Missing interactive control: "+id);
 }
 for(const bad of ["localStorage","innerHTML","navigator.usb","getUserMedia(","WebSocket(","eval(","new Function(","navigator.bluetooth"]){
  assert.ok(!js.includes(bad),"Disallowed accidental browser side effect: "+bad);
 }
 assert.ok(html.includes("Content-Security-Policy"));
 assert.ok(html.includes("NOT CONNECTED"));
 assert.ok(css.includes("prefers-reduced-motion"));
 assert.deepEqual(LAYERS,["skeletal","muscle","mech","circuit","organs"]);
});
