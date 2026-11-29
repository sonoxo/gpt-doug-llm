/* GPT-DOUG-LLM / CL1 RSI. Pure, deterministic synthetic rate-bin model.
 * No CL1 device, physical neural telemetry, remote inference or live organism.
 */
export const SCHEMA="gpt-doug/cl1-rsi-cockpit/v1";
export const SAMPLE_COUNT=256;
export const DEFAULT_CONFIG=Object.freeze({seed:113,noise:0.38,baseline:10,threshold:1.27,charge:0.72,speed:1});
export const ONTOLOGY=Object.freeze([
 {id:"source",name:"SYNTHETIC INPUT",kind:"generated",detail:"256 bounded rate bins; planted two-state synthetic ground truth; deterministic seed."},
 {id:"neural",name:"CL1 VISUAL TWIN",kind:"illustrative",detail:"Projected simulated neural mesh, animated using decoded synthetic activity. No real biological network."},
 {id:"decoder",name:"BASELINE DECODER",kind:"model",detail:"Published baseline: individual bins classified by a threshold multiple of the supplied session baseline."},
 {id:"denoiser",name:"THREE-BIN FILTER",kind:"model",detail:"Temporal majority/median filter repairs isolated one-bin transitions without rewriting the input."},
 {id:"metrics",name:"BALANCED ACCURACY",kind:"evaluation",detail:"Accuracy = average of sensitivity and specificity; false positives and false negatives retained."},
 {id:"rsi",name:"RSI GATE",kind:"review",detail:"Independent held-out benchmark, regression/safety gate, and explicit human review before promotion."},
 {id:"ci",name:"GITHUB ACTIONS",kind:"public",detail:"Actual CI execution status fetched only from public GitHub REST API; distinct from synthetic signals."}
]);
export const ONTOLOGY_EDGES=Object.freeze([["source","neural"],["source","decoder"],["decoder","denoiser"],["decoder","metrics"],["denoiser","metrics"],["metrics","rsi"],["ci","rsi"]]);

const clamp=(x,min,max)=>Math.max(min,Math.min(max,x));
export function validateConfig(input={}){
 if(input===null||typeof input!=="object"||Array.isArray(input))throw new TypeError("config must be an object");
 const c={...DEFAULT_CONFIG,...input};
 for(const name of ["seed","noise","baseline","threshold","charge","speed"]){
  if(typeof c[name]!=="number"||!Number.isFinite(c[name]))throw new RangeError(name+" must be a finite number");
 }
 if(!Number.isInteger(c.seed)||c.seed<1||c.seed>9999999)throw new RangeError("seed outside 1..9999999");
 if(c.noise<0||c.noise>1.4)throw new RangeError("noise outside 0..1.4");
 if(c.baseline<2||c.baseline>30)throw new RangeError("baseline outside 2..30");
 if(c.threshold<0.5||c.threshold>2.3)throw new RangeError("threshold outside 0.5..2.3");
 if(c.charge<0||c.charge>1)throw new RangeError("charge outside 0..1");
 if(c.speed<0.25||c.speed>4)throw new RangeError("speed outside 0.25..4");
 return c;
}
export function seededRandom(seed){
 if(!Number.isInteger(seed))throw new RangeError("integer seed required");
 let state=seed>>>0;
 return ()=>{
  state=(state+0x6D2B79F5)>>>0;
  let z=Math.imul(state^(state>>>15),1|state);
  z^=z+Math.imul(z^(z>>>7),61|z);
  return ((z^(z>>>14))>>>0)/4294967296;
 };
}
function gaussian(rng){
 const a=Math.max(1e-10,rng()),b=rng();
 return Math.sqrt(-2*Math.log(a))*Math.cos(2*Math.PI*b);
}
export function trace(config=DEFAULT_CONFIG){
 const c=validateConfig(config),rng=seededRandom(c.seed);
 let state=rng()<.5?0:1,remaining=0;
 const rates=[],truth=[];
 for(let i=0;i<SAMPLE_COUNT;i++){
  if(remaining===0){state=1-state;remaining=8+Math.floor(rng()*18);}
  remaining--;
  const value=(state?1.54:.87)*c.baseline+gaussian(rng)*c.noise*c.baseline;
  rates.push(+Math.max(0,value).toFixed(6));
  truth.push(state);
 }
 return {rates,truth,baseline:c.baseline,seed:c.seed,noise:c.noise,synthetic:true};
}
export function decodeRaw(rates,baseline,threshold=1.27){
 if(!Array.isArray(rates)||rates.length>SAMPLE_COUNT)throw new RangeError("bounded rate list required");
 if(!Number.isFinite(baseline)||baseline<=0||!Number.isFinite(threshold)||threshold<=0)throw new RangeError("invalid decoder constants");
 if(rates.some(x=>typeof x!=="number"||!Number.isFinite(x)||x<0))throw new RangeError("invalid rate");
 return rates.map(v=>v>=threshold*baseline?1:0);
}
export function medianThree(bits){
 if(!Array.isArray(bits)||bits.some(v=>v!==0&&v!==1))throw new TypeError("expected binary vector");
 if(bits.length<3)return bits.slice();
 const result=bits.slice();
 for(let i=1;i<bits.length-1;i++)if(bits[i-1]===bits[i+1])result[i]=bits[i-1];
 return result;
}
export function confusion(pred,truth){
 if(!Array.isArray(pred)||!Array.isArray(truth)||pred.length!==truth.length||pred.length===0)throw new RangeError("nonempty equal vectors required");
 let tp=0,tn=0,fp=0,fn=0;
 for(let i=0;i<pred.length;i++){
  if((pred[i]!==0&&pred[i]!==1)||(truth[i]!==0&&truth[i]!==1))throw new TypeError("binary classes required");
  if(pred[i]===1&&truth[i]===1)tp++;
  else if(pred[i]===0&&truth[i]===0)tn++;
  else if(pred[i]===1)fp++;
  else fn++;
 }
 const sensitivity=tp+fn?tp/(tp+fn):null,specificity=tn+fp?tn/(tn+fp):null;
 return {tp,tn,fp,fn,sensitivity,specificity,balancedAccuracy:sensitivity===null||specificity===null?null:(sensitivity+specificity)/2,
  errorRate:(fp+fn)/pred.length};
}
export function evaluate(config=DEFAULT_CONFIG){
 const c=validateConfig(config),series=trace(c),raw=decodeRaw(series.rates,c.baseline,c.threshold),filtered=medianThree(raw);
 const baseline=confusion(raw,series.truth),candidate=confusion(filtered,series.truth);
 return {schema:SCHEMA,kind:"SYNTHETIC_SOFTWARE_SIMULATION",config:c,series,raw,filtered,baseline,candidate,
 gain:baseline.balancedAccuracy===null||candidate.balancedAccuracy===null?null:candidate.balancedAccuracy-baseline.balancedAccuracy};
}
export function noiseSweep(config=DEFAULT_CONFIG,levels=[.12,.24,.38,.54,.70,.9]){
 const c=validateConfig(config);
 if(!Array.isArray(levels)||levels.length>16||levels.some(x=>typeof x!=="number"||!Number.isFinite(x)||x<0||x>1.4))throw new RangeError("invalid noise levels");
 return levels.map(noise=>{
  const readings=Array.from({length:6},(_,i)=>evaluate({...c,seed:c.seed+i*17,noise}));
  const mean=k=>readings.reduce((sum,v)=>sum+v[k].balancedAccuracy,0)/readings.length;
  const a=mean("baseline"),b=mean("candidate");
  return {noise,baseline:a,candidate:b,gain:b-a,scenarios:readings.length,source:"SYNTHETIC"};
 });
}
export function validateEvidence(data){
 if(!data||data.schema!=="gpt-doug-cl1-rsi-ci-evidence/v1"||!Array.isArray(data.measurements))throw new TypeError("invalid CI evidence");
 if(data.measurements.length!==2)throw new RangeError("expected two verified public CI measurements");
 for(const row of data.measurements){
  if(!["baseline","candidate"].includes(row.id)||!Number.isFinite(row.quality)||row.quality<0||row.quality>1||row.regressions!==0||row.security_ok!==true)throw new TypeError("invalid CI record");
  const u=new URL(row.run);
  if(u.hostname!=="github.com"||u.protocol!=="https:"||!/^\/sonoxo\/gpt-doug-llm\/actions\/runs\/\d+$/.test(u.pathname))throw new TypeError("CI provenance not on official workflow");
 }
 return data;
}
export function snapshot(evaluation,sweep,ci){
 return {schema:SCHEMA,exportedAt:new Date().toISOString(),provenance:"LOCAL SYNTHETIC SIMULATION; SOURCE-ATTRIBUTED HISTORICAL CI EVIDENCE",
  noBiologicalMeasurements:true,physicalHardwareConnected:false,liveGithubStatus:ci||{state:"UNAVAILABLE"},
  scenario:evaluation.config,measurements:{baseline:evaluation.baseline,candidate:evaluation.candidate,gain:evaluation.gain},
  noiseSweep:sweep,signalPreview:{rates:evaluation.series.rates.slice(0,32),truth:evaluation.series.truth.slice(0,32)},
  caveat:"Simulated, seeded signals. Neither animation nor synthetic accuracy is evidence of physical CL1 organoid learning."};
}
