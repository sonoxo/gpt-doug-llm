import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const files=new URL("../docs/rsi-evidence/",import.meta.url);
const read=name=>readFileSync(new URL(name,files),"utf8");
const catalog=JSON.parse(read("catalog.json")),graph=JSON.parse(read("graph.json"));

test("research atlas is a source-backed mirror of the canonical registered catalog",()=>{
 const root=new URL("../",import.meta.url);
 const original=JSON.parse(readFileSync(new URL("intel/sources/rsi-singularity-2026-12-01.json",root),"utf8"));
 const originalGraph=JSON.parse(readFileSync(new URL("ontology/rsi-external-evidence-2026-12.json",root),"utf8"));
 assert.deepEqual(catalog,original);
 assert.deepEqual(graph,originalGraph);
 assert.equal(catalog.source_records.length,13);
 assert.equal(graph.nodes.length,19);
 assert.equal(graph.edges.length,19);
});
test("source records are not running code or singularity assertions",()=>{
 assert.equal(catalog.active_learning,false);
 assert.equal(catalog.auto_run,false);
 assert.equal(catalog.auto_install,false);
 assert.equal(catalog.auto_merge,false);
 assert.equal(catalog.classification_rule,"MEDIA_CLAIM_DOES_NOT_ESTABLISH_AGI_OR_UNBOUNDED_RSI");
 assert.ok(catalog.source_records.every(x=>x.governance_status==="REFERENCE_ONLY"&&x.local_verification==="UNPERFORMED"));
 const lipson=catalog.source_records.find(x=>x.id==="fox-lipson-20261130");
 assert.equal(lipson.kind,"media_commentary");
 assert.equal(lipson.evidence_grade,"claim_under_review");
});
test("typed external edges cannot authorize executing downstream systems",()=>{
 assert.ok(graph.edges.every(e=>e.execution_authority===false));
 assert.equal(graph.invariants.claim_singularity_proven,false);
 assert.equal(graph.invariants.requires_human_review,true);
 assert.equal(graph.invariants.benchmark_isolation,true);
 assert.equal(graph.invariants.physical_cl1_connected,false);
 assert.ok(graph.edges.some(e=>e.relationship==="REQUIRES_HUMAN_REVIEW"));
});
test("frontend is accessible, interactive, read-only and loads published local JSON",()=>{
 const html=read("index.html"),js=read("app.mjs"),css=read("style.css");
 for(const id of ["evidence-graph","source-list","source-search","kind-filter","inspect-title","inspect-source","fetch-status","total-count","edge-count"]){
  assert.ok(html.includes('id="'+id+'"'),"missing interactive component "+id);
 }
 assert.ok(html.includes("Content-Security-Policy"));
 assert.ok(html.includes("not a crawl of the entire internet"));
 assert.ok(js.includes('const CATALOG="./catalog.json"'));
 assert.ok(js.includes('const GRAPH="./graph.json"'));
 assert.ok(css.includes("prefers-reduced-motion"));
 for(const banned of ["innerHTML","eval(","new Function(","localStorage","navigator.usb","navigator.bluetooth","getUserMedia(","WebSocket("]){
  assert.equal(js.includes(banned),false,"untrusted action: "+banned);
 }
});
