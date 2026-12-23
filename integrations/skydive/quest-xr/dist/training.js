(function(root){
'use strict';
const tasks=[
 {title:"TOPOLOGY // identify evidence",detail:"A new link appears. Which object should be verified first?",focus:2,choices:["Node identity + provenance","Assume an intrusion","Disable the network"],correct:0,why:"Validate object identity and source before attributing a change."},
 {title:"FLOW // verify anomaly",detail:"A sampled flow counter rises. Which explanation is justified?",focus:4,choices:["Proven hostile activity","Compare bounded samples","Delete the flow"],correct:1,why:"A counter is evidence, not attribution. Compare like-for-like samples."},
 {title:"RSI // govern change",detail:"The model suggests an unknown schema feature. What next?",focus:7,choices:["Auto-enable privileges","Publish all metadata","Sandbox and review"],correct:2,why:"Unknown capabilities require bounded tests and operator review."},
 {title:"CL1 // recover",detail:"One node disappears from a limited topology query. What next?",focus:5,choices:["Check sample limits + source","Declare outage","Restart the host"],correct:0,why:"A missing entity in a partial response does not prove an outage."}
];
function initial(){return {round:1,step:0,answered:0,correct:0,history:[],feedback:"Select an answer on the training console.",pending:false};}
function task(s){return tasks[(s.step+(s.round-1))%tasks.length];}
function answer(s,index){if(s.pending||!Number.isInteger(index)||index<0||index>2)return s;let t=task(s),ok=index===t.correct;return {...s,answered:s.answered+1,correct:s.correct+Number(ok),pending:true,feedback:(ok?"PASS: ":"REVIEW: ")+t.why,history:[...s.history,{round:s.round,step:s.step,ok,topic:t.title}].slice(-40)};}
function next(s){if(!s.pending)return s;return {...s,step:(s.step+1)%tasks.length,round:s.round+Number(s.step===tasks.length-1),pending:false,feedback:"Select an answer on the training console."};}
function valid(s){return s&&Number.isInteger(s.round)&&s.round>=1&&Number.isInteger(s.step)&&s.step>=0&&s.step<tasks.length&&Number.isInteger(s.answered)&&s.answered>=0&&Number.isInteger(s.correct)&&s.correct>=0&&s.correct<=s.answered&&Array.isArray(s.history)&&typeof s.pending==="boolean"&&typeof s.feedback==="string";}
const api={tasks,initial,task,answer,next,valid}; if(typeof module!=="undefined")module.exports=api;else root.Training=api;
})(globalThis);
