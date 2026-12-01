import {test,expect} from "@playwright/test";

test("13 research records, 19-node evidence graph, source inspection and typed filters",async({page})=>{
 await page.setViewportSize({width:1450,height:950});
 await page.goto("/rsi-evidence/");
 await expect(page.locator("#fetch-status")).toHaveText("CATALOG VALIDATED");
 await expect(page.locator("#total-count")).toHaveText("13");
 await expect(page.locator("#node-count")).toHaveText("19");
 await expect(page.locator("#edge-count")).toHaveText("19");
 await expect(page.locator("#source-list .source-card")).toHaveCount(13);
 await expect(page.locator("#inspect-title")).toContainText("AI singularity has ARRIVED");
 await expect(page.locator("#inspect-kind")).toContainText("CLAIM UNDER REVIEW");
 await expect(page.locator("#inspect-limit")).toContainText("not a reproducible demonstration");
 const nodes=page.locator("#evidence-graph .graph-node");
 await expect(nodes).toHaveCount(19);
 const edge=page.locator("#evidence-graph .edge");
 await expect(edge).toHaveCount(19);
 await page.locator("#kind-filter").selectOption("independent_evaluation");
 await expect(page.locator("#source-list .source-card")).toHaveCount(3);
 await page.locator("#source-search").fill("fixed research");
 await expect(page.locator("#source-list .source-card")).toHaveCount(1);
 await page.locator("#source-list .source-card button").click();
 await expect(page.locator("#inspect-title")).toContainText("fixed research task");
 await expect(page.locator("#inspect-source")).toHaveAttribute("href",/^https:\/\/metr\.org\//);
 await page.locator("#kind-filter").selectOption("all");
 await page.locator("#source-search").fill("");
 await expect(page.locator("#source-list .source-card")).toHaveCount(13);
 await page.locator("#evidence-graph .graph-node.target").first().click();
 await expect(page.locator("#inspect-status")).toContainText("NO EXECUTION AUTHORIZED");
});
test("source feed outage fails closed rather than fabricating singularity evidence",async({page})=>{
 await page.route("**/rsi-evidence/catalog.json",route=>route.abort("failed"));
 await page.goto("/rsi-evidence/");
 await expect(page.locator("#fetch-status")).toHaveText("UNAVAILABLE");
 await expect(page.locator("#source-list")).toContainText("No records are presented as verified");
 await expect(page.locator("#inspect-kind")).toHaveText("SOURCE VERIFICATION FAILED");
});
test("mobile and reduced-motion remain usable with factual labelling",async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await page.emulateMedia({reducedMotion:"reduce"});
 await page.goto("/rsi-evidence/");
 await expect(page.locator("#fetch-status")).toHaveText("CATALOG VALIDATED");
 await expect(page.locator(".source-card")).toHaveCount(13);
 await expect(page.locator("body")).toContainText("not a crawl of the entire internet");
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+6)).toBe(true);
});
