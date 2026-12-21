import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {validateBody} from "../docs/humanoid-mech/mechanics.mjs";
import {validateOntologyGraph} from "../docs/cl1-rsi-lab/model-core.mjs";
import {BASELINE,PARTITIONS,runRSI,approveLocal,parameters,evaluateGate,score} from "../docs/mech-rsi-xr/rsi.mjs";
import {hitTest,perspective,lookAt} from "../docs/mech-rsi-xr/xr.mjs";
test("canonical body and neural ontologies join without redefining divisions",()=>{
 const load=p=>JSON.parse(readFileSync(new URL(p,import.meta.url)));
 const cl1=validateOntologyGraph(load("../docs/cl1-rsi-lab/ontology.json"));
 const body=validateBody(load("../docs/humanoid-mech/body-ontology.json"),cl1);
 assert.equal(body.components.length,19);assert.equal(body.ecosystem_planes.length,8);
});
test("partitions are disjoint and fixed",()=>{
 const seeds=Object.values(PARTITIONS).flat();assert.equal(new Set(seeds).size,seeds.length);
 assert.throws(()=>score(BASELINE,"bad"),RangeError);
});
test("bounded deterministic optimization and both gates",()=>{
 const r=runRSI();assert.deepEqual(r,runRSI());assert.ok(r.history.length<=5);
 assert.ok(r.history.every((x,i)=>i===0||x.training>=r.history[i-1].training));
 assert.equal(r.gate,"AWAITING_HUMAN_REVIEW");assert.ok(r.holdout.gate.gain>.05);
 assert.equal(r.validation.candidate.scenarios,30);assert.equal(r.holdout.candidate.scenarios,30);
 assert.equal(r.source_code_modified,false);assert.equal(r.physical_hardware_connected,false);
});
test("explicit approval only; altered report and no-gain candidate rejected",()=>{
 const r=runRSI();assert.throws(()=>approveLocal(r,false));assert.deepEqual(approveLocal(r,true),r.candidate);
 assert.throws(()=>approveLocal({...r,holdout:{...r.holdout,gate:{pass:true,gain:.99}}},true));
 assert.throws(()=>parameters({window:999,threshold:1.27,median:true}));
 assert.equal(evaluateGate(r.holdout.baseline,r.holdout.baseline).pass,false);
});
test("ray picks nearest joint and rejects behind-view objects",()=>{
 assert.equal(hitTest([0,0,0],[0,0,-1],{far:[0,0,-4],near:[.01,0,-2],behind:[0,0,2]}),"near");
 assert.equal(hitTest([0,0,0],[0,0,-1],{miss:[2,0,-2]}),null);
 assert.equal(perspective(.6,1).length,16);assert.ok(lookAt([0,1,3],[0,1,0]).every(Number.isFinite));
});
