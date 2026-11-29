import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {
 SCHEMA,SAMPLE_COUNT,DEFAULT_CONFIG,ONTOLOGY,ONTOLOGY_EDGES,
 validateConfig,seededRandom,trace,decodeRaw,medianThree,confusion,evaluate,noiseSweep,validateEvidence,snapshot
} from "../docs/cl1-rsi-lab/model-core.mjs";
const root=new URL("../docs/cl1-rsi-lab/",import.meta.url);

test("CL1 simulation is deterministic, numerical and bounded",()=>{
 const a=trace(),b=trace();
 assert.equal(a.rates.length,SAMPLE_COUNT);
 assert.equal(a.truth.length,SAMPLE_COUNT);
 assert.deepEqual(a,b);
 assert.ok(a.rates.every(v=>Number.isFinite(v)&&v>=0));
 assert.ok(new Set(a.truth).has(0)&&new Set(a.truth).has(1));
 assert.notDeepEqual(trace({seed:114}).rates,a.rates);
 assert.notDeepEqual(trace({noise:.9}).rates,a.rates);
});
test("physical or unbounded configurations cannot be silently accepted",()=>{
 for(const invalid of [{seed:0},{seed:1.2},{seed:NaN},{noise:-1},{noise:Infinity},{noise:9},{threshold:0},{charge:5},{speed:0},{baseline:0},null,[]]){
  assert.throws(()=>validateConfig(invalid));
 }
 assert.deepEqual(validateConfig(),DEFAULT_CONFIG);
 assert.equal(seededRandom(11)(),seededRandom(11)());
});
test("real temporal median filter suppresses one-bin glitch and preserves a sustained transition",()=>{
 assert.deepEqual(medianThree([0,0,1,0,0]),[0,0,0,0,0]);
 assert.deepEqual(medianThree([0,1,1,1,0]),[0,1,1,1,0]);
 assert.deepEqual(medianThree([0,1]),[0,1]);
 assert.deepEqual(medianThree([]),[]);
 assert.throws(()=>medianThree([0,5,1]));
});
test("balanced accuracy, specificity and error count are actually computed",()=>{
 const observed=confusion([1,1,0,0,1,0],[1,1,0,1,0,0]);
 assert.deepEqual({tp:observed.tp,tn:observed.tn,fp:observed.fp,fn:observed.fn},{tp:2,tn:2,fp:1,fn:1});
 assert.ok(Math.abs(observed.balancedAccuracy-2/3)<1e-12);
 assert.equal(observed.errorRate,2/6);
 assert.equal(confusion([1,1],[1,1]).balancedAccuracy,null);
 assert.throws(()=>confusion([0],[0,1]));
 assert.throws(()=>confusion([],[]));
 assert.deepEqual(decodeRaw([0,1,2.7],2,1.27),[0,0,1]);
 assert.throws(()=>decodeRaw([NaN],5));
 assert.throws(()=>decodeRaw(new Array(300).fill(1),5));
});
test("synthetic RSI metrics are consistent with raw and filtered decisions",()=>{
 const e=evaluate();
 assert.equal(e.schema,SCHEMA);
 assert.equal(e.kind,"SYNTHETIC_SOFTWARE_SIMULATION");
 assert.deepEqual(e.raw,decodeRaw(e.series.rates,DEFAULT_CONFIG.baseline));
 assert.deepEqual(e.filtered,medianThree(e.raw));
 assert.deepEqual(e.baseline,confusion(e.raw,e.series.truth));
 assert.deepEqual(e.candidate,confusion(e.filtered,e.series.truth));
 assert.ok(Math.abs(e.gain-(e.candidate.balancedAccuracy-e.baseline.balancedAccuracy))<1e-12);
 assert.equal(e.candidate.tp+e.candidate.tn+e.candidate.fp+e.candidate.fn,SAMPLE_COUNT);
});
test("noise chart is a calculated multi-scenario sweep, never a decorative line",()=>{
 const sweep=noiseSweep();
 assert.equal(sweep.length,6);
 assert.ok(sweep.every(x=>x.source==="SYNTHETIC"&&x.scenarios===6&&x.baseline>=0&&x.baseline<=1&&x.candidate>=0&&x.candidate<=1));
 assert.notEqual(sweep[0].candidate,sweep[5].candidate);
 assert.deepEqual(noiseSweep(),sweep);
 assert.throws(()=>noiseSweep(DEFAULT_CONFIG,[99]));
});
test("an evidence export separates generated simulation from real GitHub status",()=>{
 const s=snapshot(evaluate(),noiseSweep(),{state:"UNAVAILABLE"});
 assert.equal(s.schema,SCHEMA);
 assert.equal(s.noBiologicalMeasurements,true);
 assert.equal(s.physicalHardwareConnected,false);
 assert.equal(s.liveGithubStatus.state,"UNAVAILABLE");
 assert.equal(s.signalPreview.rates.length,32);
 assert.ok(/Simulated/.test(s.caveat));
});
test("ontology nodes and links have explicit, connected provenance semantics",()=>{
 assert.equal(ONTOLOGY.length,7);
 const ids=new Set(ONTOLOGY.map(n=>n.id));
 for(const [a,b] of ONTOLOGY_EDGES){assert.ok(ids.has(a)&&ids.has(b));}
 assert.ok(ids.has("rsi")&&ids.has("ci")&&ids.has("neural"));
 assert.ok(ONTOLOGY.find(n=>n.id==="neural").detail.includes("No real biological"));
});
test("historical evidence has official GitHub sources, correct labels, and no false hardware connection",()=>{
 const e=validateEvidence(JSON.parse(readFileSync(new URL("ci-evidence.json",root),"utf8")));
 assert.equal(e.kind,"HISTORICAL_PUBLIC_CI_NOT_LIVE_NEURAL_TELEMETRY");
 assert.equal(e.connectedPhysicalCl1,false);
 assert.equal(e.measurements[0].quality,0.808512);
 assert.equal(e.measurements[1].quality,0.877051);
 assert.throws(()=>validateEvidence({...e,measurements:[{...e.measurements[0],run:"https://example.com/fake"} ,e.measurements[1]]}));
});
test("static app contains all genuinely interactive panels and limits outbound sources",()=>{
 const html=readFileSync(new URL("index.html",root),"utf8"),js=readFileSync(new URL("studio.mjs",root),"utf8");
 for(const id of ["neural-canvas","signal-canvas","noise-canvas","ontology-graph","seed","noise","threshold","baseline","charge","speed","rerun","pause","step","refresh-ci","ci-status","export","save"]){
  assert.ok(html.includes('id="'+id+'"'),"missing "+id);
 }
 assert.ok(html.includes("Content-Security-Policy"));
 assert.ok(html.includes("api.github.com"));
 assert.ok(html.includes("NOT CONNECTED"));
 for(const banned of ["localStorage","WebSocket(","eval(","innerHTML","navigator.bluetooth","navigator.usb","getUserMedia("]){
  assert.ok(!js.includes(banned),"unsafe UI: "+banned);
 }
});
