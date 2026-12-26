"use strict";
// Optional browser suite: use preinstalled Playwright/Chromium; no runtime dependency.
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const S=require("./dist/studio.js");
(async()=>{
 const browser=await chromium.launch({...(process.env.CHROMIUM_BIN?{executablePath:process.env.CHROMIUM_BIN}:{}),headless:true,args:["--no-sandbox"]});
 try{
  const page=await browser.newPage();
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  const requests=[];page.on("request",r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
  for(const template of Object.keys(S.TEMPLATES)){
   const r=S.defaults(template);
   for(const p of S.PROFILES){
    await page.setViewportSize({width:p.width,height:p.height});
    await page.setContent(S.generate(r));
    const measured=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth,cols:getComputedStyle(document.querySelector(".grid")).gridTemplateColumns.split(" ").length,targets:[...document.querySelectorAll("button,input,select")].every(x=>x.getBoundingClientRect().height>=43.9)}));
    assert.ok(measured.scroll<=measured.viewport+1,JSON.stringify({template,p,measured}));
    assert.equal(measured.cols,p.target,JSON.stringify({template,p,measured}));
    assert.ok(measured.targets);
    await page.getByRole("searchbox").fill("nonexistent search");
    assert.equal(await page.locator(".entry:visible").count(),0);
    await page.getByRole("searchbox").fill("");
    const category=r.items[0][1];
    await page.locator("#category").selectOption(category);
    assert.equal(await page.locator(".entry:visible").count(),r.items.filter(x=>x[1]===category).length);
    await page.locator("#category").selectOption("");
    await page.locator(".save").first().click();
    await page.locator("#saved").click();
    assert.equal(await page.locator(".entry:visible").count(),1);
   }
  }
  const studio=pathToFileURL(path.join(__dirname,"dist/studio.html")).href;
  for(const width of [320,390,768,1440]){
   await page.setViewportSize({width,height:900});await page.goto(studio);
   await page.frameLocator("#preview").locator("h1").waitFor();
   const layout=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll("body *")].filter(el=>{const b=el.getBoundingClientRect();return b.right>document.documentElement.clientWidth+1&&b.width>0;}).slice(0,15).map(el=>({tag:el.tagName,id:el.id,cls:String(el.className),right:Math.round(el.getBoundingClientRect().right),width:Math.round(el.getBoundingClientRect().width)}))}));
   assert.ok(layout.scroll<=layout.width+1,"editor overflow "+width+" "+JSON.stringify(layout));
   await page.locator("#title").fill("Custom science");
   assert.ok(await page.locator("#download").isDisabled());
   await page.locator("#build").click();
   assert.equal(await page.frameLocator("#preview").locator("h1").textContent(),"Custom science");
   const download=page.waitForEvent("download");
   await page.locator("#download").click();
   assert.equal((await download).suggestedFilename(),"kraken-site.html");
   const recipeDownload=page.waitForEvent("download");
   await page.locator("#recipe").click();
   assert.equal((await recipeDownload).suggestedFilename(),"kraken-recipe.json");
   await page.locator("#profile").selectOption("wide");
   assert.equal(await page.locator("#preview").evaluate(el=>el.style.width),"1920px");
  }
  const imported=S.defaults("dashboard");imported.title="Imported original";
  await page.locator("#import").setInputFiles({name:"recipe.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify({recipe:imported}))});
  await page.waitForFunction(()=>document.getElementById("title").value==="Imported original");
  assert.equal(await page.frameLocator("#preview").locator("h1").textContent(),"Imported original");
  await page.locator("#import").setInputFiles({name:"bad.json",mimeType:"application/json",buffer:Buffer.from('{"version":9}')});
  await page.waitForFunction(()=>document.getElementById("status").textContent.startsWith("Import rejected"));
  assert.equal(await page.locator("#title").inputValue(),"Imported original");
  assert.deepEqual(errors,[]);
  assert.deepEqual(requests,[]);
  console.log("PASS Chromium: 30 generated site layouts, search/save, 4 editor sizes, preview, exports, no remote requests");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
