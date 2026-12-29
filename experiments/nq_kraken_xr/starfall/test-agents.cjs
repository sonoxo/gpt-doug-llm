const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict")
const ids={}, agents=[]
const document={
 getElementById:id=>ids[id]??={insertAdjacentHTML(){agents.push({classList:{toggle(){}}})}},
 querySelectorAll:()=>agents
}
const context={document,performance,matchMedia:()=>({matches:true}),cancelAnimationFrame:()=>{}}
document.getElementById("orb").setAttribute=()=>{}
vm.runInNewContext(fs.readFileSync(__dirname+"/agents.html","utf8").split("<script>")[1].split("</script>")[0],context)
assert.equal(agents.length,4)
ids.right.onclick()
assert.match(ids.status.textContent,/Mismatch/)
for(let i=0;i<4;i++){
 agents[i].onclick()
 assert.ok(ids.detail.textContent)
 for(let j=0;j<3+i;j++) ids[(i+j+Math.floor(j/2))%2?"right":"left"].onclick()
 ids.next.onclick()
}
assert.equal(ids.score.textContent,"4 / 4 ONLINE")
ids.reset.onclick()
assert.equal(ids.score.textContent,"0 / 4 ONLINE")
console.log("PASS fixed agent roles, retry, four stations, reset")
