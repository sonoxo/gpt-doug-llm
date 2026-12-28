/* WebGL stereo digital twin. No real device actuation or telemetry collection. */
import {poseAt} from "../humanoid-mech/mechanics.mjs";
const V={
 add:(a,b)=>a.map((v,i)=>v+b[i]), sub:(a,b)=>a.map((v,i)=>v-b[i]), scale:(a,s)=>a.map(v=>v*s),
 dot:(a,b)=>a.reduce((n,v,i)=>n+v*b[i],0), cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],
 unit:a=>{const n=Math.hypot(...a);return n?a.map(v=>v/n):[0,1,0]}
};
const mat=(x,y,z,p)=>new Float32Array([...x,0,...y,0,...z,0,...p,1]);
const mul=(a,b)=>{let c=new Float32Array(16);for(let j=0;j<4;j++)for(let i=0;i<4;i++)for(let k=0;k<4;k++)c[j*4+i]+=a[k*4+i]*b[j*4+k];return c};
export function perspective(fov,aspect,near=.05,far=40){const f=1/Math.tan(fov/2),d=near-far;return new Float32Array([f/aspect,0,0,0,0,f,0,0,0,0,(far+near)/d,-1,0,0,2*far*near/d,0]);}
export function lookAt(eye,target){const z=V.unit(V.sub(eye,target)),x=V.unit(V.cross([0,1,0],z)),y=V.cross(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-V.dot(x,eye),-V.dot(y,eye),-V.dot(z,eye),1]);}
export function hitTest(origin,direction,points,radius=.12){
 let best=null,min=Infinity;
 for(const [id,p] of Object.entries(points)){
  const q=V.sub(p,origin),t=V.dot(q,direction);
  if(t<=0)continue;
  const distance=Math.hypot(...V.sub(q,V.scale(direction,t)));
  if(distance<=radius&&t<min){min=t;best=id;}
 }return best;
}
const colors={metal:[.20,.28,.35],silver:[.48,.60,.64],dark:[.045,.075,.10],circuit:[.14,.94,.73],accent:[.91,.68,.26],white:[.85,.95,.94]};
function shader(gl,type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(s));return s;}
function program(gl,vs,fs){let p=gl.createProgram();gl.attachShader(p,shader(gl,gl.VERTEX_SHADER,vs));gl.attachShader(p,shader(gl,gl.FRAGMENT_SHADER,fs));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));return p;}
function sphere(){let a=[];function p(t,q){return [Math.sin(t)*Math.cos(q),Math.cos(t),Math.sin(t)*Math.sin(q)]}function push(p){a.push(...p,...p)}
 for(let i=0;i<14;i++)for(let j=0;j<20;j++){let x=p(i*Math.PI/14,j*Math.PI/10),y=p((i+1)*Math.PI/14,j*Math.PI/10),z=p((i+1)*Math.PI/14,(j+1)*Math.PI/10),w=p(i*Math.PI/14,(j+1)*Math.PI/10);[x,y,z,x,z,w].forEach(push)}return a;
}
function cylinder(){let a=[];for(let i=0;i<18;i++){let q=i*Math.PI/9,r=(i+1)*Math.PI/9;let P=t=>[Math.cos(t),0,Math.sin(t)];let x=P(q),y=P(r);let pt=(n,h)=>[n[0],h,n[2],...n];a.push(...pt(x,-.5),...pt(y,-.5),...pt(y,.5),...pt(x,-.5),...pt(y,.5),...pt(x,.5));}return a;}
function buffer(gl,data){const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);return {b,count:data.length/6};}
const box=(p,scale)=>mat([scale[0],0,0],[0,scale[1],0],[0,0,scale[2]],p);
function link(a,b,r){const delta=V.sub(b,a),n=Math.hypot(...delta),y=V.unit(delta),x=V.unit(V.cross(Math.abs(y[1])>.9?[1,0,0]:[0,1,0],y)),z=V.cross(x,y);return mat(V.scale(x,r),V.scale(y,n),V.scale(z,r),V.scale(V.add(a,b),.5));}
export class MechXR {
 constructor(canvas,body,callbacks={}){
  this.canvas=canvas;this.body=body;this.callbacks=callbacks;this.pose="idle";this.selected="cranium";this.angle=0;this.distance=3.1;this.session=null;this.startingXR=false;this.status="RSI ready";this.running=true;
  const gl=canvas.getContext("webgl",{alpha:false,antialias:true,xrCompatible:true});if(!gl)throw new Error("WebGL unavailable");this.gl=gl;
  this.solid=program(gl,`attribute vec3 p;attribute vec3 n;uniform mat4 vp,m;varying vec3 norm;varying vec3 world;void main(){world=(m*vec4(p,1.)).xyz;norm=normalize(mat3(m)*n);gl_Position=vp*vec4(world,1.);}`,
   `precision mediump float;uniform vec3 color;uniform float glow;varying vec3 norm,world;void main(){vec3 N=normalize(norm);float lit=.24+.76*max(0.,dot(N,normalize(vec3(-.3,.8,.5))));float rim=pow(1.-abs(N.z),2.);vec3 c=color*(lit+.28*rim)+color*glow*.85;gl_FragColor=vec4(c,1.);}`);
  this.sphere=buffer(gl,sphere());this.cylinder=buffer(gl,cylinder());
  this.panelProgram=program(gl,`attribute vec2 p;uniform mat4 vp;uniform vec3 center;varying vec2 uv;void main(){uv=vec2(p.x+.5,.5-p.y);gl_Position=vp*vec4(center+vec3(p.x*1.04,p.y*.81,0.),1.);}`,
   `precision mediump float;uniform sampler2D tex;varying vec2 uv;void main(){gl_FragColor=texture2D(tex,uv);}`);
  this.panelBuffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.panelBuffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-.5,-.5,.5,-.5,.5,.5,-.5,-.5,.5,.5,-.5,.5]),gl.STATIC_DRAW);
  this.panelCanvas=document.createElement("canvas");this.panelCanvas.width=768;this.panelCanvas.height=600;this.panelTexture=gl.createTexture();this.panelDirty=true;
  gl.enable(gl.DEPTH_TEST);
  this.tick=this.tick.bind(this);this.xrTick=this.xrTick.bind(this);this.desktopFrame=requestAnimationFrame(this.tick);
  let drag=null;
  canvas.addEventListener("pointerdown",e=>{drag={x:e.clientX,a:this.angle};canvas.setPointerCapture(e.pointerId)});
  canvas.addEventListener("pointermove",e=>{if(drag&&!this.session)this.angle=drag.a+(e.clientX-drag.x)*.008});
  canvas.addEventListener("pointerup",()=>drag=null);canvas.addEventListener("pointercancel",()=>drag=null);
  canvas.addEventListener("wheel",e=>{if(!this.session)this.distance=Math.max(2,Math.min(5,this.distance+e.deltaY*.002))},{passive:true});
 }
 setStatus(s){this.status=String(s);this.panelDirty=true;}
 setSelected(id){this.selected=id;this.panelDirty=true;}
 setPose(pose){this.pose=pose;this.panelDirty=true;}
 scene(time,xr=false){
  const frame=poseAt(this.body,this.running?time:0,this.pose,.65);
  const y=this.session&&this.floorMode===false?-.42:1.20,z=xr?-2.3:0;
  const points=Object.fromEntries(Object.entries(frame.points).map(([id,p])=>[id,[p[0]*.34,p[1]*.34+y,p[2]*.34+z]]));
  this.points=points;this.panelCenter=[1.08,y+.25,z+.10];return {points,center:[0,y,z]};
 }
 drawMesh(mesh,model,color,glow=0){
  const g=this.gl,p=this.solid;
  g.bindBuffer(g.ARRAY_BUFFER,mesh.b);const pos=g.getAttribLocation(p,"p"),normal=g.getAttribLocation(p,"n");
  g.enableVertexAttribArray(pos);g.enableVertexAttribArray(normal);g.vertexAttribPointer(pos,3,g.FLOAT,false,24,0);g.vertexAttribPointer(normal,3,g.FLOAT,false,24,12);
  g.uniformMatrix4fv(g.getUniformLocation(p,"m"),false,model);g.uniform3fv(g.getUniformLocation(p,"color"),color);g.uniform1f(g.getUniformLocation(p,"glow"),glow);g.drawArrays(g.TRIANGLES,0,mesh.count);
 }
 ball(p,s,col,glow=0){this.drawMesh(this.sphere,box(p,s),col,glow)}
 rod(a,b,r,col,glow=0){if(Math.hypot(...V.sub(b,a))>.0001)this.drawMesh(this.cylinder,link(a,b,r),col,glow)}
 panel(){
  const gl=this.gl;if(this.panelDirty){
   const c=this.panelCanvas.getContext("2d");c.fillStyle="#101d24";c.fillRect(0,0,768,600);c.strokeStyle="#47f1bc";c.lineWidth=4;c.strokeRect(5,5,758,590);
   c.fillStyle="#51eebe";c.font="700 28px system-ui";c.fillText("XUNIA / MECH RSI",32,48);
   c.fillStyle="#eafafa";c.font="700 44px system-ui";c.fillText("CL1 DIGITAL TWIN",32,110);
   c.fillStyle="#8ba9b0";c.font="26px system-ui";c.fillText("SYNTHETIC / NO HARDWARE",32,153);
   c.fillStyle="#ffffff";c.font="bold 30px system-ui";c.fillText(this.selected.replaceAll("_"," ").toUpperCase(),32,218);
   const node=this.body.components.find(x=>x.id===this.selected);
   c.font="24px system-ui";c.fillStyle="#9de8dc";c.fillText("Ontology: "+(node?.ontology_id||"—")+"   •   DOF: "+(node?.degrees_of_freedom??0),32,259);
   c.fillStyle="#e5edee";c.font="24px system-ui";c.fillText(this.status.slice(0,58),32,315);
   c.fillStyle="#d4b363";c.font="23px system-ui";c.fillText("Pose: "+this.pose+"   •   Trigger: inspect joint",32,370);
   c.fillStyle="#164c43";c.fillRect(30,415,708,115);c.fillStyle="#effff8";c.font="bold 39px system-ui";c.fillText("RUN RSI EXPERIMENT",58,481);
   c.font="18px system-ui";c.fillStyle="#9eb1b6";c.fillText("Aim controller at button and pull trigger. Review outside VR.",32,565);
   gl.bindTexture(gl.TEXTURE_2D,this.panelTexture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,this.panelCanvas);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);this.panelDirty=false;
  }
 }
 draw(vp,scene,rays=[]){
  const g=this.gl,p=scene.points,center=scene.center;g.clearColor(.015,.028,.041,1);g.useProgram(this.solid);g.uniformMatrix4fv(g.getUniformLocation(this.solid,"vp"),false,vp);
  // floor grid and structural links; no camera movement imposed during immersive VR.
  const floor=this.session&&this.floorMode===false?-1.6:.05;
  for(let k=-5;k<=5;k++) {this.rod([k*.25,floor,center[2]-1.5],[k*.25,floor,center[2]+1.5],.003,colors.dark);this.rod([-1.25,floor,center[2]+k*.25],[1.25,floor,center[2]+k*.25],.003,colors.dark);}
  for(const e of this.body.relations){
   const a=p[e.from],b=p[e.to],d=V.sub(b,a),arm=/humerus|forearm|hand/.test(e.to),leg=/femur|lower_leg|foot/.test(e.to),r=leg?.066:arm?.046:.055;
   this.rod(a,b,r,colors.metal);this.rod(V.add(a,[0,0,.045]),V.add(b,[0,0,.045]),.009,colors.circuit,.6);
   if(arm||leg){const q=V.add(a,V.scale(d,.5));this.ball(q,[r*1.4,Math.hypot(...d)*.26,r*1.25],colors.silver);}
  }
  for(const [id,q] of Object.entries(p)){
   const selected=id===this.selected;
   this.ball(q,[.043,.043,.043],selected?colors.accent:colors.silver,selected?.9:0);
   this.ball(V.add(q,[0,0,.04]),[.023,.023,.023],selected?colors.accent:colors.circuit,.7);
  }
  // torso plates, open rib cage and identifiable head; still illustrative proxies.
  const chest=p.thoracic_cage,skull=p.cranium,hips=p.pelvis;
  this.ball(chest,[.18,.23,.105],colors.dark);
  for(const sign of [-1,1])for(let i=0;i<4;i++){
   const a=V.add(chest,[0,.13-i*.055,.10]),b=V.add(chest,[sign*(.18-i*.012),.10-i*.052,.055]);this.rod(a,b,.018,colors.silver);
  }
  this.ball(V.add(chest,[0,.025,.118]),[.055,.055,.018],colors.circuit,1);
  this.ball(hips,[.145,.075,.09],colors.metal);
  this.ball(skull,[.105,.125,.105],colors.silver);
  this.ball(V.add(skull,[0,-.075,.02]),[.074,.05,.08],colors.metal);
  for(const sign of [-1,1])this.ball(V.add(skull,[sign*.044,.015,.085]),[.031,.023,.022],colors.circuit,1);
  for(const side of ["left","right"])this.ball(V.add(p[side+"_foot"],[0,-.02,.05]),[.055,.039,.105],colors.metal);
  for(const ray of rays)this.rod(ray.origin,V.add(ray.origin,V.scale(ray.dir,3)),.003,colors.accent,1);
  if(this.session){
   this.panel();const pr=this.panelProgram;g.useProgram(pr);g.bindBuffer(g.ARRAY_BUFFER,this.panelBuffer);const at=g.getAttribLocation(pr,"p");g.enableVertexAttribArray(at);g.vertexAttribPointer(at,2,g.FLOAT,false,0,0);
   g.uniformMatrix4fv(g.getUniformLocation(pr,"vp"),false,vp);g.uniform3fv(g.getUniformLocation(pr,"center"),this.panelCenter);g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,this.panelTexture);g.uniform1i(g.getUniformLocation(pr,"tex"),0);g.drawArrays(g.TRIANGLES,0,6);
  }
 }
 tick(t){
  if(this.session)return;const g=this.gl,c=this.canvas,dpr=Math.min(devicePixelRatio||1,2),w=Math.max(1,Math.floor(c.clientWidth*dpr)),h=Math.max(1,Math.floor(c.clientHeight*dpr));
  if(c.width!==w||c.height!==h){c.width=w;c.height=h}
  g.bindFramebuffer(g.FRAMEBUFFER,null);g.viewport(0,0,w,h);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
  const scene=this.scene(t),view=lookAt([Math.sin(this.angle)*this.distance,1.48,Math.cos(this.angle)*this.distance],[0,1.18,0]);this.draw(mul(perspective(.65,w/h),view),scene);this.desktopFrame=requestAnimationFrame(this.tick);
 }
 ray(frame,source){const p=frame.getPose(source.targetRaySpace,this.space);if(!p)return null;const m=p.transform.matrix;return {origin:[m[12],m[13],m[14]],dir:V.unit([-m[8],-m[9],-m[10]])};}
 async enter(){
  if(this.session||this.startingXR)return;this.startingXR=true;let s;
  try {
  if(!navigator.xr||!globalThis.isSecureContext)throw new Error("Immersive VR requires WebXR on an HTTPS page.");
  // Request directly in the user's button activation handler.
  s=await navigator.xr.requestSession("immersive-vr",{optionalFeatures:["local-floor"]});
  await this.gl.makeXRCompatible();s.updateRenderState({baseLayer:new XRWebGLLayer(s,this.gl)});
  try{this.space=await s.requestReferenceSpace("local-floor");this.floorMode=true;}catch{this.space=await s.requestReferenceSpace("local");this.floorMode=false;}
  this.session=s;cancelAnimationFrame(this.desktopFrame);
  s.addEventListener("end",()=>{this.session=null;this.callbacks.onExit?.();this.desktopFrame=requestAnimationFrame(this.tick);},{once:true});
  s.addEventListener("select",e=>{
   const r=this.ray(e.frame,e.inputSource);if(!r||!this.points)return;
   const c=this.panelCenter,t=(c[2]-r.origin[2])/r.dir[2];
   if(t>0){const p=V.add(r.origin,V.scale(r.dir,t));const x=(p[0]-c[0])/1.04+.5,y=.5-(p[1]-c[1])/.81;
    if(x>.039&&x<.961&&y>415/600&&y<530/600){this.callbacks.onRun?.();return;}}
   const id=hitTest(r.origin,r.dir,this.points);if(id)this.callbacks.onSelect?.(id);
  });
  this.callbacks.onEnter?.();s.requestAnimationFrame(this.xrTick);
  } catch(e){if(s)try{await s.end()}catch{}throw e;}finally{this.startingXR=false;}
 }
 xrTick(time,frame){
  const s=frame.session;if(s!==this.session)return;s.requestAnimationFrame(this.xrTick);
  const pose=frame.getViewerPose(this.space);if(!pose)return;const g=this.gl,layer=s.renderState.baseLayer;
  g.bindFramebuffer(g.FRAMEBUFFER,layer.framebuffer);g.disable(g.SCISSOR_TEST);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
  const scene=this.scene(time,true),rays=Array.from(s.inputSources).map(source=>this.ray(frame,source)).filter(Boolean);
  for(const view of pose.views){const v=layer.getViewport(view);g.viewport(v.x,v.y,v.width,v.height);this.draw(mul(view.projectionMatrix,view.transform.inverse.matrix),scene,rays);}
 }
}
