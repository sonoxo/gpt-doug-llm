import {validateBody} from "../humanoid-mech/mechanics.mjs";
import {validateOntologyGraph,trace,confusion} from "../cl1-rsi-lab/model-core.mjs";
import {MechXR} from "./xr.mjs";
import {BASELINE,runRSI,approveLocal,predict} from "./rsi.mjs";
const $=id=>document.getElementById(id);
let body,cl1,renderer,report=null,active=BASELINE;
const pct=v=>(v*100).toFixed(2)+"%";
function text(tag,value){let node=document.createElement(tag);node.textContent=value;return node;}
function select(id){
 const c=body.components.find(x=>x.id===id);if(!c)return;
 $("joint").value=id;renderer.setSelected(id);
 const node=cl1.nodes.find(n=>n.id===c.ontology_id);
 const div=$("component");div.replaceChildren(text("strong",c.label),text("p",c.joint_type.replaceAll("_"," ")+" · "+c.degrees_of_freedom+" DOF"),text("p","Nominal proxy length: "+c.nominal_length_m.toFixed(3)+" m"));
 const p=text("p","CL1: "+node.name+" · "+node.truth);p.className="ontology";div.append(p,text("p",node.detail));
 for(const b of $("planes").children)b.classList.toggle("active",b.dataset.segment===id);
}
function updatePreview(){
 const sample=trace({seed:9871,noise:.54});
 const result=confusion(predict(sample,active),sample.truth);
 $("preview").textContent="Separate synthetic preview accuracy: "+pct(result.balancedAccuracy);
}
function run(){
 if(!renderer)return;
 try{
  report=runRSI(BASELINE);
  const {baseline,candidate,gate}=report.holdout;
  $("baseline").textContent=pct(baseline.balancedAccuracy);
  $("candidate").textContent=pct(candidate.balancedAccuracy);
  $("gain").textContent=(gate.gain>=0?"+":"")+(gate.gain*100).toFixed(2)+" pp";
  $("baseline-bar").value=baseline.balancedAccuracy*100;$("candidate-bar").value=candidate.balancedAccuracy*100;
  $("gate").textContent=report.gate.replaceAll("_"," ");
  $("rounds").replaceChildren(...report.history.map(r=>text("li","Round "+r.round+": "+pct(r.training)+" · "+r.evaluated+" trials · "+(r.accepted?"accepted on training":"stopped"))));
  const checks=[];
  for(const partition of ["validation","holdout"]){
   const v=report[partition].gate;checks.push(text("li",partition.toUpperCase()+" "+(v.pass?"PASS":"FAIL")+" · "+(v.gain*100).toFixed(2)+" pp gain · "+(v.checks.noiseRegression?"noise bands within budget":"noise-band regression")));
  }
  $("checks").replaceChildren(...checks);
  $("approve").disabled=report.gate!=="AWAITING_HUMAN_REVIEW"||active!==BASELINE;
  $("export").disabled=false;
  $("experiment-status").textContent="Candidate: threshold "+report.candidate.threshold+", moving-mean window "+report.candidate.window+", median filter "+(report.candidate.median?"on":"off")+". "+(report.gate==="AWAITING_HUMAN_REVIEW"?"Passed both gates; review before local preview.":"Rejected; original decoder retained.");
  renderer.setStatus("Holdout "+pct(candidate.balancedAccuracy)+" | "+(gate.gain*100).toFixed(2)+" pp gain");
 }catch(e){report=null;$("approve").disabled=true;$("export").disabled=true;$("gate").textContent="EXPERIMENT FAILED";$("experiment-status").textContent=e.message;renderer.setStatus("Experiment failed");}
}
async function start(){
 try{
  const get=async path=>{const response=await fetch(path);if(!response.ok)throw new Error("Missing canonical source: "+path);return response.json()};
  [body,cl1]=await Promise.all([get("../humanoid-mech/body-ontology.json"),get("../cl1-rsi-lab/ontology.json")]);
  validateOntologyGraph(cl1);validateBody(body,cl1);
  renderer=new MechXR($("scene"),body,{onSelect:select,onRun:run,onEnter:()=>{$("xr-status").textContent="Immersive VR session active";},onExit:()=>{$("xr-status").textContent="VR session ended";$("enter").disabled=false;}});
  renderer.running=!matchMedia("(prefers-reduced-motion: reduce)").matches;$("pause").textContent=renderer.running?"Pause motion":"Resume motion";
  $("joint").replaceChildren(...body.components.map(c=>{let o=text("option",c.label);o.value=c.id;return o}));
  $("planes").replaceChildren(...body.ecosystem_planes.map(p=>{const b=text("button",p.label);b.dataset.segment=p.body_segment;b.addEventListener("click",()=>select(p.body_segment));return b}));
  for(const id of ["joint","pose","pause","run"])$(id).disabled=false;
  select("cranium");updatePreview();
  $("joint").addEventListener("change",()=>select($("joint").value));
  $("pose").addEventListener("change",()=>renderer.setPose($("pose").value));
  $("pause").addEventListener("click",()=>{renderer.running=!renderer.running;$("pause").textContent=renderer.running?"Pause motion":"Resume motion";});
  $("run").addEventListener("click",run);
  $("approve").addEventListener("click",()=>{
   try{active=approveLocal(report,true);$("active").textContent="Local candidate preview: "+JSON.stringify(active);$("approve").disabled=true;$("reset").disabled=false;renderer.setStatus("Candidate approved locally");updatePreview();}
   catch(e){$("experiment-status").textContent=e.message}
  });
  $("reset").addEventListener("click",()=>{active=BASELINE;$("active").textContent="Original decoder active";$("reset").disabled=true;$("approve").disabled=!report||report.gate!=="AWAITING_HUMAN_REVIEW";renderer.setStatus("Original decoder restored");updatePreview();});
  $("export").addEventListener("click",()=>{if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify({experiment:report,localPreview:active,selectedComponent:$("joint").value,pose:$("pose").value},null,2)],{type:"application/json"}));let a=document.createElement("a");a.href=url;a.download="gpt-doug-mech-rsi-evidence.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  let supported=false;
  try{supported=!!navigator.xr&&globalThis.isSecureContext&&await navigator.xr.isSessionSupported("immersive-vr");}catch{}
  $("enter").disabled=!supported;$("xr-status").textContent=supported?"WebXR available · open in headset":"Immersive VR unavailable here · desktop view active";
  $("enter").addEventListener("click",async()=>{try{$("enter").disabled=true;await renderer.enter();}catch(e){$("enter").disabled=false;$("xr-status").textContent="Could not enter VR: "+e.message}});
 }catch(e){$("component").textContent="Source validation or graphics initialization failed: "+e.message;$("xr-status").textContent="Unavailable · source validation required";}
}
start();
