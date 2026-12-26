const assert=require('node:assert/strict'),E=require('./dist/environment.js');
assert.equal(E.zones.length,4);assert.equal(E.stations.length,4);
for(let i=0;i<4;i++){
 const a=E.geom(i),b=E.geom(i);assert(a.length>10000&&a.length%27===0);assert.deepEqual(a,b);assert(a.every(Number.isFinite));assert(E.geom(i,0).length<a.length);if(i)assert.notDeepEqual(a,E.geom(i-1));
}
const s=E.state();assert(!E.inspect(s));E.position(s,999,999);assert(Math.hypot(s.x,s.z)<=48.000001);for(const [x,z] of E.stations){s.x=x;s.z=z;assert(E.inspect(s));assert(!E.inspect(s));}assert.equal(s.done.size,4);console.log('PASS: four deterministic 3D environments; finite geometry, detail bounds, movement radius, four station interactions and duplicate rejection.');
