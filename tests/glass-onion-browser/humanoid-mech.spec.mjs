import {test,expect} from "@playwright/test";
import {readFile} from "node:fs/promises";

const API="https://api.github.com/repos/sonoxo/gpt-doug-llm/actions/workflows/cl1-rsi.yml/runs?per_page=1";
async function github(page){
 await page.route(API,route=>route.fulfill({status:200,contentType:"application/json",headers:{"access-control-allow-origin":"*"},body:JSON.stringify({workflow_runs:[{
   id:46091824090,status:"completed",conclusion:"success",
   updated_at:"2026-11-28T01:12:00Z",html_url:"https://github.com/sonoxo/gpt-doug-llm/actions/runs/46091824090"
 }]})}));
}
test("full-source articulated human+mech 3D display actually renders, maps and exports",async({page})=>{
 await page.setViewportSize({width:1500,height:1000});
 await github(page);await page.goto("/humanoid-mech/");
 await expect(page.locator("h1")).toContainText("HUMAN");
 await expect(page.locator("#simulation-mode")).toContainText("SYNTHETIC");
 await expect(page.locator("#segment option")).toHaveCount(19);
 await expect(page.locator("#plane-controls button")).toHaveCount(8);
 await expect(page.locator("#mapping button")).toHaveCount(19);
 await expect(page.locator("#map-title")).toHaveText("19 MECH LINKS → 18 CL1 SYSTEMS");
 await expect(page.locator("#ci-status")).toHaveText("SUCCESS");
 const pixels=await page.locator("#body-canvas").evaluate(el=>{
  const ctx=el.getContext("2d"),p=ctx.getImageData(Math.floor(el.width/2),Math.floor(el.height/2),1,1).data;
  return {alpha:p[3],sum:p[0]+p[1]+p[2]};
 });
 expect(pixels.alpha).toBe(255);expect(pixels.sum).toBeGreaterThan(8);
 await expect(page.locator("#signal-chart")).toBeVisible();
 await expect(page.locator("#motion-chart")).toBeVisible();
 await page.locator("#plane-controls button").filter({hasText:"GLASS ONION SPATIAL"}).click();
 await expect(page.locator("#inspect-id")).toHaveText("CERVICAL SPINE");
 await expect(page.locator("#plane-name")).toContainText("GLASS ONION");
 await expect(page.locator("#inspect-dof")).toHaveText("3");
 await expect(page.locator("#inspect-length")).not.toHaveText("—");
 await expect(page.locator("#system-source")).toHaveAttribute("href",/^https:\/\/github\.com\/sonoxo\/gpt-doug-llm\/blob\/main\//);
 await page.locator("#segment").selectOption("left_forearm");
 await expect(page.locator("#inspect-id")).toHaveText("LEFT FOREARM");
 await expect(page.locator("#inspect-joint")).toHaveText("HINGE");
 await expect(page.locator("#inspect-axes")).toContainText("140°");
 await page.locator("#pose").selectOption("walk");
 await expect(page.locator("#pose-readout")).toHaveText("WALK");
 await page.locator("#viewmode").selectOption("mechanical");
 await expect(page.locator("#body-state")).toHaveText("MECHANICAL");
 await page.locator("#energy").evaluate(el=>{el.value="25";el.dispatchEvent(new Event("input",{bubbles:true}));});
 await expect(page.locator("#energy-out")).toHaveText("25%");
 await page.locator("#explode").evaluate(el=>{el.value="66";el.dispatchEvent(new Event("input",{bubbles:true}));});
 await expect(page.locator("#explode-out")).toHaveText("66%");
 await page.locator("#pause").click();
 await expect(page.locator("#simulation-mode")).toContainText("PAUSED");
 const previous=await page.locator("#frame-number").textContent();
 await page.locator("#step").click();
 await expect(page.locator("#frame-number")).not.toHaveText(previous);
 await page.locator("#front").click();
 await expect(page.locator("#camera-state")).toHaveText("MANUAL");
 const download=page.waitForEvent("download");
 await page.locator("#download-json").click();
 const artifact=await download;
 const data=JSON.parse(await readFile(await artifact.path(),"utf8"));
 expect(data.schema).toBe("gpt-doug-llm/humanoid-mech/v1");
 expect(data.simulation_only).toBe(true);
 expect(data.physical_hardware_connected).toBe(false);
 expect(data.pose).toBe("walk");
 expect(data.selected_segment.id).toBe("left_forearm");
 expect(data.embodied_ecosystem_planes).toHaveLength(8);
 expect(data.public_github_workflow.status).toBe("success");
});
test("mobile and reduced-motion display remains usable when GitHub status fails",async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await page.emulateMedia({reducedMotion:"reduce"});
 await page.route(API,route=>route.abort("failed"));
 await page.goto("/humanoid-mech/");
 await expect(page.locator("#simulation-mode")).toHaveText("PAUSED / SYNTHETIC");
 await expect(page.locator("#ci-status")).toHaveText("UNAVAILABLE / NOT VERIFIED");
 await expect(page.locator("#mapping button")).toHaveCount(19);
 await expect(page.locator("#body-canvas")).toBeVisible();
 await page.locator("#orbit").click();
 await expect(page.locator("#orbit")).toHaveAttribute("aria-pressed","false");
 await page.locator("#step").click();
 await expect(page.locator("#frame-number")).toHaveText(/FRAME 0{0,3}1/);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+6)).toBe(true);
});
test("missing mechanical source fails closed instead of inventing a running body",async({page})=>{
 await page.route("**/humanoid-mech/body-ontology.json",route=>route.abort("failed"));
 await github(page);await page.goto("/humanoid-mech/");
 await expect(page.locator("#simulation-mode")).toHaveText("SOURCE ERROR / NOT STARTED");
 await expect(page.locator("#body-state")).toHaveText("UNAVAILABLE");
 await expect(page.locator("#pause")).toBeDisabled();
 await expect(page.locator("#system-description")).toContainText("source ontology unavailable");
});
