#!/usr/bin/env node
"use strict";
const fs=require("node:fs");
const S=require("./dist/studio.js");
function main(args){
 if(args.length===1&&args[0]==="list"){console.log(Object.keys(S.TEMPLATES).map(k=>k+" — "+S.TEMPLATES[k].name).join("\n"));return;}
 if(args.length!==3||!["build","recipe"].includes(args[0]))throw Error("Usage: node studio-cli.cjs list | build TEMPLATE OUTPUT.html | recipe INPUT.json OUTPUT.html");
 const [mode,input,out]=args;
 if(!out.toLowerCase().endsWith(".html"))throw Error("Output must be an .html file");
 let recipe;
 if(mode==="build"){recipe=S.defaults(input);}
 else {
  const fd=fs.openSync(input,"r");
  try{const st=fs.fstatSync(fd);if(!st.isFile()||st.size>128*1024)throw Error("Recipe must be a regular file of at most 128 KiB");
   const bytes=Buffer.alloc(128*1024+1),n=fs.readSync(fd,bytes,0,bytes.length,0);
   if(n>128*1024)throw Error("Recipe exceeds 128 KiB");
   const parsed=JSON.parse(bytes.subarray(0,n).toString("utf8"));recipe=S.validate(parsed.recipe||parsed);
  }finally{fs.closeSync(fd);}
 }
 const html=S.generate(recipe);
 fs.writeFileSync(out,html,{flag:"wx"});
 console.log("Built "+out+" · "+Buffer.byteLength(html)+" bytes · offline HTML");
 console.log(JSON.stringify(S.evaluate(recipe).best.profiles,null,2));
}
try{main(process.argv.slice(2));}catch(e){console.error("STOP: "+e.message);process.exitCode=1;}
