/* GPT-DOUG-LLM / CL1 HUMANOID MECHA — pure local kinematic simulation.
 * All body segments derive from scripts/cl1_body_terminal.py and CL1 v2
 * ontology. Motion is idealized and not validated human biomechanics.
 */
export const BODY_SCHEMA="gpt-doug-llm/humanoid-mech/v1";
export const POSES=Object.freeze(["idle","walk","power","scan"]);
export const LAYERS=Object.freeze(["skeletal","muscle","mech","circuit","organs"]);
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
export function validateBody(body,cl1){
 if(!body||body.schema!==BODY_SCHEMA||body.version!=="1.0.0"||body.source_repo!=="sonoxo/gpt-doug-llm")throw new TypeError("Invalid GPT-DOUG-LLM mechanical body source");
 if(body.canonical_mechanics_source!=="scripts/cl1_body_terminal.py"||body.canonical_ontology_source!=="docs/cl1-rsi-lab/ontology.json")throw new TypeError("Canonical mechanics or CL1 source mismatch");
 if(body.hardware_connected!==false||body.biological_measurements!==false||body.actuation_enabled!==false||body.autonomous_operation!==false)throw new TypeError("Physical body or robot is not connected");
 if(!cl1||cl1.schema!=="gpt-doug-llm/cl1-rsi-ontology/v2"||!Array.isArray(cl1.nodes)||cl1.device_state?.physical_cl1_connected!==false)throw new TypeError("Missing independent CL1 ontology");
 const systems=new Set(cl1.nodes.map(n=>n.id));
 if(!Array.isArray(body.components)||body.components.length!==19||!Array.isArray(body.relations)||body.relations.length!==18)throw new RangeError("Mechanical ontology requires 19 links / 18 relations");
 if(JSON.stringify(body.visual_layers)!==JSON.stringify(LAYERS))throw new TypeError("Body layer contract changed");
 const byId=new Map(),seen=new Set();
 for(const c of body.components){
  if(!c||typeof c.id!=="string"||seen.has(c.id)||!Array.isArray(c.anchor_xyz)||c.anchor_xyz.length!==3||c.anchor_xyz.some(v=>typeof v!=="number"||!Number.isFinite(v)||Math.abs(v)>5))throw new TypeError("Invalid mechanical segment");
  seen.add(c.id);byId.set(c.id,c);
  if(!systems.has(c.ontology_id)||!["fixed","ball_socket","hinge","universal"].includes(c.joint_type)||c.degrees_of_freedom!==c.axes_limits_deg.length||!Number.isFinite(c.mass_fraction_of_skeleton)||c.mass_fraction_of_skeleton<=0)throw new TypeError("Unlinked or malformed mechanical segment");
  if(!Number.isFinite(c.nominal_length_m)||c.nominal_length_m<=0||!Number.isFinite(c.estimated_bone_proxy_mass_kg)||c.estimated_bone_proxy_mass_kg<=0)throw new TypeError("Missing illustrative mechanics metadata");
  for(const a of c.axes_limits_deg){if(typeof a.axis!=="string"||!Number.isFinite(a.min)||!Number.isFinite(a.max)||a.min>=a.max)throw new TypeError("Malformed modeled joint range");}
 }
 if(Math.abs(body.components.reduce((sum,c)=>sum+c.mass_fraction_of_skeleton,0)-1)>1e-7)throw new TypeError("Mechanical mass fractions changed");
 if(body.canonical_ecosystem_registry!=="ecosystem/registry.v4.json"||!Array.isArray(body.ecosystem_planes)||body.ecosystem_planes.length!==8)throw new TypeError("Canonical eight-division XUNIA ecosystem map missing");
 const expectedPlanes=new Set(["black-house","xunia-hq","xunia-domain-root","zyra","red-house","green-house","orange-house","glass-onion-spatial"]);
 const named=new Set();
 for(const plane of body.ecosystem_planes){
  if(!expectedPlanes.has(plane.id)||named.has(plane.id)||!byId.has(plane.body_segment)||plane.link_state!=="DECLARED_ARCHITECTURAL_EMBODIMENT"||typeof plane.repo!=="string"||!plane.repo.startsWith("sonoxo/"))throw new TypeError("Noncanonical embodied ecosystem plane");
  named.add(plane.id);
 }
 const roots=body.components.filter(c=>c.parent===null);
 if(roots.length!==1||roots[0].id!=="pelvis")throw new TypeError("Mechanical root must be pelvis");
 for(const c of body.components){
  if(c.parent!==null&&!byId.has(c.parent))throw new TypeError("Mechanical parent missing");
  let ancestor=c,depth=0;
  while(ancestor.parent!==null){ancestor=byId.get(ancestor.parent);if(++depth>body.components.length)throw new TypeError("Mechanical graph cycle");}
 }
 const edges=new Set(body.relations.map(r=>r.from+"->"+r.to));
 if(edges.size!==18||body.components.some(c=>c.parent!==null&&!edges.has(c.parent+"->"+c.id)))throw new TypeError("Mechanical hierarchy drift");
 return body;
}
const rad=d=>d*Math.PI/180;
const v=(x,y,z)=>[x,y,z];
const add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
export function poseAt(body,time=0,pose="idle",intensity=.68){
 if(!POSES.includes(pose)||!Number.isFinite(time)||Math.abs(time)>1e10||!Number.isFinite(intensity)||intensity<0||intensity>1)throw new RangeError("Invalid kinematic scenario");
 const pts=Object.fromEntries(body.components.map(c=>[c.id,c.anchor_xyz.slice()]));
 const phase=time*.0022,cycle=Math.sin(phase),stance=pose==="walk"?1:pose==="power"?.64:pose==="scan"?.35:.14;
 const sway=Math.sin(phase*.65)*.034*stance*intensity,bob=Math.cos(phase*2)*.028*stance*intensity;
 const core=v(sway,bob,0);
 for(const key of ["pelvis","lumbar_spine","thoracic_cage","cervical_spine","cranium","left_clavicle","right_clavicle"]){
  pts[key]=add(pts[key],core);
 }
 pts.cranium[0]+=Math.sin(phase*.37)*.025*intensity;
 pts.cranium[2]+=pose==="scan"?Math.sin(phase*.38)*.08:0;
 const angles={};
 for(const side of ["left","right"]){
  const sign=side==="left"?-1:1;
  const upper=pts[side+"_humerus"],armWave=pose==="walk"?Math.sin(phase+(sign<0?0:Math.PI))*.47:
     pose==="power"?-.25+Math.sin(phase*.6)*.13:
     pose==="scan"?(sign<0?-.43:.17):.075*Math.sin(phase);
  const armAngle=armWave*intensity;
  upper[0]+=core[0];upper[1]+=core[1];
  const elbow=add(upper,v(sign*.18+Math.sin(armAngle)*.74,-1.07*Math.cos(armAngle),-.12*Math.sin(armAngle)));
  pts[side+"_forearm"]=elbow;
  const elbowFlex=pose==="scan"?(side==="left"?65:20):pose==="power"?25+18*(.5+.5*cycle):pose==="walk"?17+16*Math.abs(cycle):8+3*(1+cycle);
  const foreAngle=armAngle+sign*rad(elbowFlex)*.44;
  pts[side+"_hand"]=add(elbow,v(sign*.11+Math.sin(foreAngle)*.66,-.80*Math.cos(foreAngle),.12));
  angles[side+"_forearm"]=elbowFlex;
  const hip=pts[side+"_femur"];
  hip[0]+=core[0];hip[1]+=core[1];
  const legSwing=pose==="walk"?Math.sin(phase+(sign<0?Math.PI:0))*.38*intensity:
      pose==="power"?sign*.14*intensity:.02*Math.sin(phase)*intensity;
  const knee=add(hip,v(sign*.06+Math.sin(legSwing)*.65,-1.06*Math.cos(legSwing),.10));
  pts[side+"_lower_leg"]=knee;
  const kneeFlex=pose==="walk"?12+27*Math.max(0,Math.sin(phase+(sign<0?0:Math.PI))):pose==="power"?16:3;
  const ankleAngle=legSwing-sign*rad(kneeFlex)*.5;
  pts[side+"_foot"]=add(knee,v(Math.sin(ankleAngle)*.72,-1.09*Math.cos(ankleAngle),.11));
  angles[side+"_lower_leg"]=kneeFlex;
 }
 return {points:pts,angles,phase,pose,intensity,source:"SYNTHETIC_KINEMATICS",hardware:false};
}
export function linkSegments(body,frame){
 const joints=frame.points;
 return body.relations.map(e=>({from:e.from,to:e.to,pointA:joints[e.from],pointB:joints[e.to]}));
}
export function jointSeries(body,pose="walk",intensity=.7,count=72){
 if(!Number.isInteger(count)||count<2||count>256)throw new RangeError("Invalid bounded chart sample count");
 return Array.from({length:count},(_,i)=>{
  const frame=poseAt(body,i*47,pose,intensity);
  return {frame:i,leftElbow:frame.angles.left_forearm,rightElbow:frame.angles.right_forearm,leftKnee:frame.angles.left_lower_leg,rightKnee:frame.angles.right_lower_leg};
 });
}
export function mechanicalSnapshot(body,frame,selectedId,signalQuality,ci){
 const c=body.components.find(x=>x.id===selectedId);
 return {schema:BODY_SCHEMA,exported_at:new Date().toISOString(),simulation_only:true,origin:"LOCAL_BROWSER_SOURCE_DERIVED_PROCEDURAL_BODY",physical_hardware_connected:false,biological_measurements:false,
  canonical_mechanics_source:body.canonical_mechanics_source,canonical_cl1_ontology:body.canonical_ontology_source,
  pose:frame.pose,intensity:frame.intensity,selected_segment:c?{id:c.id,parent:c.parent,ontology_id:c.ontology_id,axes_limits_deg:c.axes_limits_deg,nominal_length_m:c.nominal_length_m}:null,
  embodied_ecosystem_planes:body.ecosystem_planes.map(p=>({id:p.id,body_segment:p.body_segment,link_state:p.link_state})),
  simulated_angles_deg:frame.angles,synthetic_quality:signalQuality,public_github_workflow:ci||{status:"UNAVAILABLE"},note:"Body movement and neural activity are synthetic. Source segment lengths/masses are illustrative, not certified biomechanics."};
}
