const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const vm=require('node:vm');
const html=execFileSync('python3',['-c','import epoch; print(epoch.build())'],{cwd:__dirname,encoding:'utf8'});
const js=html.split('<script>')[1].split('</script>')[0];
new vm.Script(js);
vm.runInNewContext(js.split('// UI')[0]+`
assert.equal(ports.length,17);
const totals=new Set();
for(let policy=0;policy<4;policy++){
 const states=forecast([origin()],0,policy);
 assert.equal(states.length,6601);
 for(const s of states){
  assert.ok(s.cities.every(c=>Object.values(c).every(v=>typeof v==='boolean'||Number.isFinite(v)&&v>=0)));
  assert.ok(s.flows.every(([a,b,n])=>a!==b&&n>0));
 }
 totals.add(states[6600].pop);
 console.log(policy,Math.round(states[6600].pop),Math.round(states[6600].capital));
 const before=states[3300],after=states[6600];
 forecast(states,3300,(policy+1)%4);
 assert.equal(states[3300],before);
 assert.notEqual(states[6600].pop,after.pop);
 forecast(states,3300,policy);
 assert.equal(states[6600].pop,after.pop);
}
assert.equal(totals.size,4);
`,{assert,console});
