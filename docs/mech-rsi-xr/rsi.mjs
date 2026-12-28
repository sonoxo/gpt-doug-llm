/* Bounded, deterministic local parameter improvement; no code generation or I/O. */
import { trace, decodeRaw, medianThree, confusion, DEFAULT_CONFIG } from "../cl1-rsi-lab/model-core.mjs";
export const BASELINE = Object.freeze({threshold: DEFAULT_CONFIG.threshold, window: 1, median: true});
export const NOISE = Object.freeze([.24,.38,.54,.70,.90]);
const SEEDS = Object.freeze({
 train: [113, 237, 351, 499, 607, 791],
 validation: [1013, 1229, 1427, 1621, 1823, 2039],
 holdout: [3011, 3221, 3433, 3659, 3853, 4057]
});
export const PARTITIONS = Object.freeze(Object.fromEntries(
 Object.entries(SEEDS).map(([k,v])=>[k,Object.freeze(v.slice())])));
const WINDOWS=[1,3,5,7,9], THRESHOLDS=[1.05,1.15,1.20,1.25,1.27,1.30,1.35,1.45];
const key=p=>p.threshold+":"+p.window+":"+p.median;
export function parameters(p) {
 if(!p || !THRESHOLDS.includes(p.threshold) || !WINDOWS.includes(p.window) || typeof p.median!=="boolean")
  throw new RangeError("Unsupported candidate");
 return {...p};
}
export function predict(series,p) {
 p=parameters(p);
 const h=(p.window-1)/2, rates=series.rates.map((_,i)=>{
  const a=Math.max(0,i-h), b=Math.min(series.rates.length-1,i+h);
  let sum=0; for(let j=a;j<=b;j++)sum+=series.rates[j]; return sum/(b-a+1);
 });
 const raw=decodeRaw(rates,series.baseline,p.threshold);
 return p.median?medianThree(raw):raw;
}
function corpus(split) {
 if(!Object.hasOwn(SEEDS,split))throw new RangeError("Unknown partition");
 return NOISE.flatMap(noise=>SEEDS[split].map(seed=>trace({seed,noise})));
}
function scoreSet(p, rows) {
 const values=rows.map(s=>confusion(predict(s,p),s.truth));
 if(values.some(v=>v.balancedAccuracy===null))throw new Error("Invalid evaluation");
 const mean=rows=>rows.reduce((n,r)=>n+r.balancedAccuracy,0)/rows.length;
 return {balancedAccuracy:mean(values), scenarios:rows.length,
  bands:NOISE.map((noise,i)=>({noise,balancedAccuracy:mean(values.slice(i*6,i*6+6))})),
  confusion:values.reduce((a,r)=>({tp:a.tp+r.tp,tn:a.tn+r.tn,fp:a.fp+r.fp,fn:a.fn+r.fn}),{tp:0,tn:0,fp:0,fn:0})};
}
export function score(p,split){return scoreSet(p,corpus(split));}
export function evaluateGate(baseline,candidate) {
 const checks={finite:Number.isFinite(candidate.balancedAccuracy)&&Number.isFinite(baseline.balancedAccuracy),
  improvement:candidate.balancedAccuracy-baseline.balancedAccuracy>=.005,
  noiseRegression:candidate.bands.length===baseline.bands.length&&candidate.bands.every((b,i)=>b.noise===baseline.bands[i].noise&&b.balancedAccuracy>=baseline.bands[i].balancedAccuracy-.02)};
 return {checks,pass:Object.values(checks).every(Boolean),gain:candidate.balancedAccuracy-baseline.balancedAccuracy};
}
export function runRSI(incumbent=BASELINE) {
 incumbent=parameters(incumbent);
 const train=corpus("train"), validation=corpus("validation");
 // Hill-climbing on training only. Validation evaluates the final winner,
 // then holdout is evaluated exactly once (never used to pick candidates).
 let p=incumbent, best=scoreSet(p,train), history=[], visited=new Set([key(p)]);
 for(let round=1;round<=5;round++){
  const ti=THRESHOLDS.indexOf(p.threshold),wi=WINDOWS.indexOf(p.window);
  const next=[{...p,threshold:THRESHOLDS[ti-1]},{...p,threshold:THRESHOLDS[ti+1]},
   {...p,window:WINDOWS[wi-1]},{...p,window:WINDOWS[wi+1]},{...p,median:!p.median}]
   .filter(x=>THRESHOLDS.includes(x.threshold)&&WINDOWS.includes(x.window)&&!visited.has(key(x)));
  const ranked=next.map(candidate=>{visited.add(key(candidate));return {candidate,training:scoreSet(candidate,train)};})
   .sort((a,b)=>b.training.balancedAccuracy-a.training.balancedAccuracy||key(a.candidate).localeCompare(key(b.candidate)));
  const winner=ranked[0], accepted=!!winner&&winner.training.balancedAccuracy>best.balancedAccuracy+1e-12;
  if(accepted){p=winner.candidate;best=winner.training;}
  history.push({round,accepted,parameters:{...p},training:best.balancedAccuracy,evaluated:ranked.length});
  if(!accepted)break;
 }
 const baseValidation=scoreSet(incumbent,validation),candidateValidation=scoreSet(p,validation);
 const validationGate=evaluateGate(baseValidation,candidateValidation);
 const holdout=corpus("holdout"),baseHoldout=scoreSet(incumbent,holdout),candidateHoldout=scoreSet(p,holdout);
 const holdoutGate=evaluateGate(baseHoldout,candidateHoldout);
 const changed=key(incumbent)!==key(p);
 return {schema:"gpt-doug/mech-rsi-experiment/v1",mode:"SYNTHETIC_PARAMETER_OPTIMIZATION",
  baseline:incumbent,candidate:p,history,training:best,validation:{baseline:baseValidation,candidate:candidateValidation,gate:validationGate},
  holdout:{baseline:baseHoldout,candidate:candidateHoldout,gate:holdoutGate},
  gate:changed&&validationGate.pass&&holdoutGate.pass?"AWAITING_HUMAN_REVIEW":"REJECTED",
  approval_required:true,source_code_modified:false,physical_hardware_connected:false,external_side_effects:false,
  caveat:"Fixed synthetic corpus, not an independent real-world dataset or model-weight improvement."};
}
// No automatic promotion. The holdout is fixed and is not a fresh test per click.
// Promotion is local session preview only; reset returns to the original baseline.
export function approveLocal(report,confirmed) {
 if(confirmed!==true||report?.gate!=="AWAITING_HUMAN_REVIEW")throw new Error("Explicit approval and passing gate required");
 // Recompute from the canonical starting point to reject edited/fabricated evidence.
 const expected=runRSI(BASELINE);
 if(JSON.stringify(report)!==JSON.stringify(expected))throw new Error("Evidence does not match reproducible baseline experiment");
 return parameters(expected.candidate);
}
