import test from "node:test";
import assert from "node:assert/strict";
import {initial,advance,action,metrics,scenarios} from "../docs/usa-cmd-mil/core.mjs";
test("scenario repeatability",()=>{for(const s of Object.keys(scenarios))assert.deepEqual(initial(s),initial(s));});
test("budget and immutable state",()=>{const a=initial(),b=action(a,"ALPHA","power");assert.equal(b.budget,11);assert.equal(a.budget,12);assert.ok(b.rows[0].levels[0]>a.rows[0].levels[0]);assert.throws(()=>action(a,"real","power"));});
test("round cap and valid bounds",()=>{let s=initial();for(let i=0;i<30;i++){s=advance(s);s=action(s,"ALPHA","pq");}assert.equal(s.turn,12);assert.ok(s.budget<=12);for(const r of s.rows)for(const v of [...r.levels,r.pq])assert.ok(v>=0&&v<=100);assert.equal(advance(s),s);assert.equal(action(s,"ALPHA","power"),s);});
test("readiness improvements are synthetic",()=>{let s=initial(),before=metrics(s);s=action(s,"ALPHA","pq");assert.ok(metrics(s).pq>before.pq);assert.equal(metrics(s).continuity,before.continuity);});
