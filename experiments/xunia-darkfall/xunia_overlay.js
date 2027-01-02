(() => {
  const s = document.createElement("style");
  s.textContent = `#xhud{position:fixed;top:14px;right:14px;z-index:9999;font:12px monospace;color:#0ff;background:rgba(4,8,16,.78);border:1px solid #0ff4;padding:8px 12px;border-radius:4px;backdrop-filter:blur(6px)}
  #xhud button{background:#0ff2;color:#0ff;border:1px solid #0ff6;padding:3px 7px;margin-left:6px;cursor:pointer;font:11px monospace}
  #xterm{position:fixed;bottom:14px;left:50%;transform:translateX(-50%);width:min(720px,92vw);z-index:9999;display:none;background:rgba(6,8,14,.92);border:1px solid #f0f6;border-radius:6px;font:12px monospace;color:#e6f7ff}
  #xlog{height:150px;overflow:auto;padding:8px 10px;white-space:pre-wrap}#xin{width:100%;box-sizing:border-box;background:#0008;border:0;border-top:1px solid #0ff4;color:#0ff;padding:8px 10px;font:12px monospace;outline:none}
  #xcan{position:fixed;inset:0;pointer-events:none;z-index:9990}`;
  document.head.appendChild(s);

  const c = Object.assign(document.createElement("canvas"), {id:"xcan"});
  document.body.appendChild(c);
  const ctx = c.getContext("2d"); let swarmOn = true;
  const resize = () => { c.width = innerWidth; c.height = innerHeight; }; resize(); addEventListener("resize", resize);
  const drones = Array.from({length:28}, () => ({x:Math.random()*innerWidth,y:Math.random()*innerHeight*0.5,vx:(Math.random()-.5)*2.5,vy:(Math.random()-.5)*1.2}));
  (function loop(){
    ctx.clearRect(0,0,c.width,c.height);
    if(swarmOn){
      drones.forEach(d=>{ d.x=(d.x+d.vx+c.width)%c.width; d.y=(d.y+d.vy+c.height*.55)%(c.height*.55);
        ctx.fillStyle="#00ffcc"; ctx.fillRect(d.x,d.y,3,3);
        ctx.strokeStyle="rgba(255,0,170,0.18)"; ctx.beginPath(); ctx.moveTo(d.x,d.y); ctx.lineTo(d.x-d.vx*10,d.y-d.vy*10); ctx.stroke();
      });
    }
    requestAnimationFrame(loop);
  })();

  document.body.insertAdjacentHTML("beforeend", `<div id="xhud">XUNIA // CL1 + ZYRA <button id="xsw">SWARM:ON</button><button id="xbtn">TERMINAL [~]</button></div>
  <div id="xterm"><div id="xlog">GPT-DOUG // DARK FALL ONLINE — type: hive cosmos | zyra | swarm</div><input id="xin" placeholder="xunia > "/></div>`);
  const term = document.getElementById("xterm"), log = document.getElementById("xlog"), inp = document.getElementById("xin");
  const toggle = () => { term.style.display = term.style.display==="block"?"none":"block"; if(term.style.display==="block") inp.focus(); };
  document.getElementById("xbtn").onclick = toggle;
  document.getElementById("xsw").onclick = e => { swarmOn=!swarmOn; e.target.textContent="SWARM:"+(swarmOn?"ON":"OFF"); };
  addEventListener("keydown", e => { if(e.key==="`"){ e.preventDefault(); toggle(); }});
  inp.addEventListener("keydown", async e => {
    if(e.key!=="Enter") return; e.stopPropagation();
    const cmd = inp.value.trim(); inp.value = ""; if(!cmd) return;
    log.textContent += "\n> " + cmd;
    if(cmd==="swarm"){ swarmOn=!swarmOn; log.textContent += "\nSwarm: "+swarmOn; return; }
    let r; try { const res = await fetch("/api/xunia",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({cmd})}); if(!res.ok) throw 0; r = await res.json(); } catch { r = {out: "XUNIA CLOUD // " + cmd + " -> ZyraGate: PASS (3/3)"}; }
    log.textContent += "\n" + r.out; log.scrollTop = log.scrollHeight;
  });
})();

;(() => {
  const T = 'XUNIA', S = 'DARK FALL // 二〇二七';
  document.title = T + " // " + S;
  const swap = (root) => {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      let v = n.nodeValue;
      if (!v) continue;
      const nv = v.replace(/NEON\s*DRIFT/gi, T).replace(/NEON/g, T).replace(/DRIFT/g, "PRIME").replace(/新湾岸\s*二〇五五/g, S);
      if (nv !== v) n.nodeValue = nv;
    }
  };
  swap(document.body);
  new MutationObserver(() => swap(document.body)).observe(document.body, { childList: true, subtree: true, characterData: true });
})();
