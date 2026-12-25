"use strict";
const assert=require("node:assert/strict");
const S=require("./dist/studio.js");
for(const template of Object.keys(S.TEMPLATES)){
 for(const theme of Object.keys(S.THEMES)){
  const r=S.defaults(template);r.theme=theme;
  const result=S.evaluate(r);
  assert.equal(result.candidates.length,4);
  assert.equal(result.best.loss,0);
  assert.ok(Math.min(result.textContrast,result.mutedContrast,result.buttonContrast)>=4.5);
  const html=S.generate(r);
  assert.equal(html,S.generate(r));
  assert.ok(Buffer.byteLength(html)<25000);
  assert.ok(html.includes("Content-Security-Policy"));
  assert.ok(!/<(?:img|link|iframe)\b|\b(?:src|href)=["']https?:/i.test(html));
 }
}
const malicious=S.defaults();
malicious.title='<script>alert("x")</script>';
malicious.items=[['<img src=x onerror=alert(1)>','" onclick="alert(1)','</script><script>alert(2)</script>']];
const html=S.generate(malicious);
assert.ok(html.includes("&lt;img src=x onerror=alert(1)&gt;"));
assert.ok(!html.includes('<img'));
assert.equal((html.match(/<script>/g)||[]).length,1);
assert.throws(()=>S.validate({...malicious,template:"__proto__"}));
assert.throws(()=>S.validate({...malicious,theme:"unknown"}));
assert.throws(()=>S.validate({...malicious,items:Array(31).fill(["a","b","c"])}));
assert.throws(()=>S.validate({...malicious,items:[["a","b"]]}));
assert.throws(()=>S.validate({...malicious,title:""}));
console.log("PASS 15 design recipes, all 6 geometry profiles, deterministic layout, contrast, size, validation and escaping");
