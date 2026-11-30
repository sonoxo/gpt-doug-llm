import {test,expect} from "@playwright/test";
import {readFile} from "node:fs/promises";

const api="https://api.github.com/repos/sonoxo/gpt-doug-llm/actions/workflows/cl1-rsi.yml/runs?per_page=1";
async function mockCi(page){
 await page.route(api,route=>route.fulfill({
  status:200,contentType:"application/json",headers:{"access-control-allow-origin":"*"},
  body:JSON.stringify({workflow_runs:[{
   id:46091824090,status:"completed",conclusion:"success",
   html_url:"https://github.com/sonoxo/gpt-doug-llm/actions/runs/46091824090",
   updated_at:"2026-11-28T01:12:00Z"
  }]})
 }));
}
test("immersive CL1 software renders computed charts and source-provenanced CI",async({page})=>{
 await page.setViewportSize({width:1440,height:1100});
 await mockCi(page);await page.goto("/cl1-rsi-lab/");
 await expect(page.locator("h1")).toContainText("CHARGE");
 await expect(page.locator("#raw-score")).not.toHaveText("—");
 await expect(page.locator("#filtered-score")).not.toHaveText("—");
 await expect(page.locator("#gain-score")).toContainText("pp");
 await expect(page.locator("#scenario-description")).toContainText("Seed 113");
 await expect(page.locator("#ci-status")).toHaveText("SUCCESS");
 await expect(page.locator("#ci-detail")).toContainText("46091824090");
 await expect(page.locator("#evidence-chart .evidence-row")).toHaveCount(2);
 await expect(page.locator("#evidence-chart")).toContainText("80.85%");
 await expect(page.locator("#evidence-chart")).toContainText("87.71%");
 await expect(page.locator("#ontology-buttons button")).toHaveCount(18);
 await expect(page.locator("#ontology-state")).toContainText("18 OBJECTS / 27 DIRECTED LINKS");
 const pixels=await page.locator("#neural-canvas").evaluate(canvas=>{
  const ctx=canvas.getContext("2d"),p=ctx.getImageData(Math.floor(canvas.width/2),Math.floor(canvas.height/2),1,1).data;
  return {rgb:p[0]+p[1]+p[2],alpha:p[3]};
 });
 expect(pixels.alpha).toBe(255);expect(pixels.rgb).toBeGreaterThan(10);
 const chart=await page.locator("#signal-canvas").evaluate(c=>c.getContext("2d").getImageData(Math.floor(c.width/2),Math.floor(c.height/2),1,1).data[3]);
 expect(chart).toBe(255);
 await page.locator("#ontology-buttons button").filter({hasText:"RSI REVIEW GATE"}).click();
 await expect(page.locator("#node-title")).toHaveText("RSI REVIEW GATE");
 await expect(page.locator("#node-source")).toHaveAttribute("href",/rsi_supervisor\.py$/);
 await page.locator("#pause").click();
 await expect(page.locator("#simulation-status")).toHaveText("PAUSED · SYNTHETIC");
 await expect(page.locator("#pause")).toHaveAttribute("aria-pressed","true");
 const original=await page.locator("#frame-value").textContent();
 await page.locator("#step").click();
 await expect(page.locator("#frame-value")).not.toHaveText(original);
 await page.locator("#noise").evaluate(el=>{el.value="90";el.dispatchEvent(new Event("input",{bubbles:true}));});
 await expect(page.locator("#noise-out")).toHaveText("0.90 × baseline");
 await page.locator("#seed").fill("131");
 await page.locator("#seed").press("Tab");
 await expect(page.locator("#scenario-description")).toContainText("Seed 131");
 await page.locator("#charge").evaluate(el=>{el.value="25";el.dispatchEvent(new Event("input",{bubbles:true}));});
 await expect(page.locator("#charge-out")).toHaveText("25%");
 const download=page.waitForEvent("download");
 await page.locator("#export").click();
 const file=await download;
 const json=JSON.parse(await readFile(await file.path(),"utf8"));
 expect(json.noBiologicalMeasurements).toBe(true);
 expect(json.physicalHardwareConnected).toBe(false);
 expect(json.scenario.seed).toBe(131);
 expect(json.liveGithubStatus.status).toBe("completed");
 expect(json.noiseSweep).toHaveLength(6);
});
test("mobile, source outages, reduced motion and camera controls remain truthful",async({page})=>{
 await page.setViewportSize({width:390,height:830});
 await page.emulateMedia({reducedMotion:"reduce"});
 await page.route(api,route=>route.abort("failed"));
 await page.goto("/cl1-rsi-lab/");
 await expect(page.locator("#simulation-status")).toHaveText("PAUSED · SYNTHETIC");
 await expect(page.locator("#ci-status")).toHaveText("UNAVAILABLE / UNVERIFIED");
 await expect(page.locator("#evidence-chart .evidence-row")).toHaveCount(2);
 await page.locator("#orbit").click();
 await expect(page.locator("#orbit")).toHaveAttribute("aria-pressed","true");
 await page.locator("#recenter").click();
 await expect(page.locator("#camera-text")).toContainText(/ORBITAL|MANUAL/);
 await expect(page.locator("#filtered-score")).not.toHaveText("—");
 const fits=await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+6);
 expect(fits).toBe(true);
});

test("unavailable versioned ontology visibly fails closed to the seven-object legacy graph",async({page})=>{
 await mockCi(page);
 await page.route("**/cl1-rsi-lab/ontology.json",route=>route.abort("failed"));
 await page.goto("/cl1-rsi-lab/");
 await expect(page.locator("#ontology-state")).toContainText("FALLBACK");
 await expect(page.locator("#ontology-buttons button")).toHaveCount(7);
 await expect(page.locator("#node-title")).toHaveText("SYNTHETIC INPUT");
 await expect(page.locator("#ci-status")).toHaveText("SUCCESS");
});
