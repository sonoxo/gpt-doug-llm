import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {
 SCHEMA,SAMPLE_COUNT,DEFAULT_CONFIG,ONTOLOGY,ONTOLOGY_EDGES,ONTOLOGY_SCHEMA,REQUIRED_ONTOLOGY_OBJECTS,validateOntologyGraph,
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
test("the authoritative CL1 v2 ontology is machine-validated, source-labeled and directed",()=>{
 const original=JSON.parse(readFileSync(new URL("ontology.json",root),"utf8"));
 const graph=validateOntologyGraph(original);
 assert.equal(graph.schema,ONTOLOGY_SCHEMA);
 assert.equal(graph.canonical_root,"sonoxo/gpt-doug-llm");
 assert.equal(graph.nodes.length,18);
 assert.equal(graph.edges.length,27);
 assert.deepEqual(new Set(graph.nodes.map(n=>n.id)),new Set(REQUIRED_ONTOLOGY_OBJECTS));
 assert.equal(graph.device_state.physical_cl1_connected,false);
 assert.equal(graph.governance.approval_required,true);
 assert.equal(graph.connected_external_ontologies[0].telemetry_shared,false);
 assert.ok(graph.nodes.find(n=>n.id==="neural").detail.includes("No actual biological"));
 assert.ok(graph.edges.some(e=>e.from==="metrics"&&e.to==="rsi"));
 assert.ok(graph.edges.some(e=>e.from==="ci"&&e.to==="evidence"));
});
test("the CL1 ontology refuses tampered authority, invented hardware and dangling links",()=>{
 const original=JSON.parse(readFileSync(new URL("ontology.json",root),"utf8"));
 const mutate=fn=>{const next=structuredClone(original);fn(next);assert.throws(()=>validateOntologyGraph(next));};
 mutate(g=>g.device_state.physical_cl1_connected=true);
 mutate(g=>g.device_state.autonomous_improvement=true);
 mutate(g=>g.governance.approval_required=false);
 mutate(g=>g.nodes[0].id="unknown-node");
 mutate(g=>g.nodes[0].source_path="../private/payload");
 mutate(g=>g.nodes[0].truth="VERIFIED_REAL_NEURAL_TELEMETRY");
 mutate(g=>g.nodes[0].xy=[99999,7]);
 mutate(g=>g.edges[0].to="external-ghost-node");
 mutate(g=>g.edges.push({...g.edges[0]}));
 mutate(g=>g.connected_external_ontologies[0].telemetry_shared=true);
 mutate(g=>g.canonical_root="third-party/unknown");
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
