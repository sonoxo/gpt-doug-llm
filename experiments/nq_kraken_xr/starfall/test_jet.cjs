const assert=require('node:assert/strict');
const vm=require('node:vm');
const {execFileSync}=require('node:child_process');
const html=execFileSync('python3',['-c','import epoch; print(epoch.build())'],{cwd:__dirname,encoding:'utf8'});
const ids=[...html.split('<script>')[0].matchAll(/ id="([^"]+)"/g)].map(m=>m[1]);
assert.equal(new Set(ids).size,ids.length);
const script=html.split('<script>')[2].split('</script>')[0];
new vm.Script(script);
const J=vm.runInNewContext(script.split('// Offline Starfall')[0]+';Jet');
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-6);
near(Math.abs(J.course([0,179],[0,-179]).at(.5)[1]),180);
for(const pair of [[[0,0],[0,180]],[[90,4],[-90,4]],[[0,0],[0,0]]]){
 const path=J.course(...pair);
 assert.ok(path.at(.5).every(Number.isFinite));
 assert.deepEqual(path.at(1),pair[1])
}
const p=[40.75,-73.98],end=J.position(p,124,-866),[a,b]=J.project(p,end);
near(a,124);near(b,-866);
const grid=J.tiles(p,15);
assert.ok(grid.x<0&&grid.x+grid.size*3>0&&grid.z<0&&grid.z+grid.size*3>0);
const shape=[[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]];
assert.equal(J.roof(shape).length,4);assert.equal(J.roof(shape.slice().reverse()).length,4);
assert.equal(J.inside(1.25,1.25,shape),false);assert.equal(J.inside(.1,.1,shape),true);
const points=[...shape,shape[0]].map(([x,z])=>({lat:p[0]+z*.001,lon:p[1]+x*.001}));
const g=J.geometry(p,[{tags:{building:'yes','building:levels':'10'},geometry:points},{tags:{highway:'residential'},geometry:points.slice(0,2)},{tags:{building:'yes'},geometry:[{lat:NaN,lon:23}]}]);
assert.equal(g.blocks.length,1);near(g.blocks[0][1],33);assert.equal(g.paths.length,1);
const team=J.crew(1);
for(let i=0;i<6600;i++)J.tick(team,.55,i);
assert.equal(team.reduce((s,a)=>s+a.cash,0),256);
assert.ok(team.some(a=>a.trust>0)&&team.every(a=>a.food>=0&&a.cash>=0));
assert.ok(J.velocity(60,1,0,-1,.05)>J.velocity(60,1,0,1,.05));
assert.ok(J.velocity(60,1,1,0,.05)>J.velocity(60,1,0,0,.05));
console.log('Jetstream navigation, geometry, agents, momentum and DOM passed');
// Exercise the actual Terrarium sampler at pixel centres and between pixels.
const sampler=script.slice(script.indexOf(' function ground('),script.indexOf(' function terrain('));
const pixels=new Uint8ClampedArray(768*768*4);
for(const [i,h] of [[0,10],[1,20],[768,30],[769,40]]) pixels.set([128,h,128,255],4*i);
const sample=vm.runInNewContext(sampler+';ground',{dem:{x:0,z:0,scale:1,data:pixels}});
near(sample(.5,.5),10.5);
near(sample(1,1),25.5);
near(sample(-4,0),0);
const richmond=J.tiles([37.54,-77.44],15);
assert.equal(richmond.col+1,9335);
assert.equal(richmond.row+1,12692);
console.log('Richmond grid and terrain interpolation passed');
