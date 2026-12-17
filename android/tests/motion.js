const path=require('path'),sharp=require('sharp');
const A=path.join(__dirname,'../app/src/main/assets');
const L=require(A+'/vision.js');require(A+'/tracking.js');
const assert=require('node:assert/strict');
(async()=>{
 const load=async file=>{let {data,info}=await sharp(A+'/'+file).greyscale().raw().toBuffer({resolveWithObject:true});return {w:info.width,h:info.height,p:new Uint8Array(data)}};
 for(let lang of ['en','ar'])L.install(lang,await load(lang+'.png'));
 for(let def of require('./cases.json')){
  const orig=await load(def.id+'.webp'),t=new L.Tracker();let base=L.detect(orig);
  const corners=base.q.map(([x,y])=>[x/orig.w,y/orig.h]);
  let errors=[],tracked=0,covered=[];
  for(let i=0;i<34;i++){
   let dt=Math.max(0,i-6),a=.009*dt,s=Math.sin(a),c=Math.cos(a),q=[[0,0],[1,0],[1,1],[0,1]].map(([x,y])=>[350+dt+510*((x-.5)*c-(y-.5)*s),370+510*((x-.5)*s+(y-.5)*c)]);
   let src=[[0,0],[orig.w,0],[orig.w,orig.h],[0,orig.h]];
   let H=L.fit(q,src),im=L.warp(orig,[H[0]*700,H[1]*740,H[2],H[3]*700,H[4]*740,H[5],H[6]*700,H[7]*740,H[8]],700,740);
   let truth=L.fit(L.unit,q);
   if(i>=16&&i<=23)for(let j=192;j<376;j++)im.p.fill(130,j*700+350,j*700+540);
   let r=t.process(im,def);
   if(i===5){
    assert.equal(t.state,'TRACK');
    assert.equal(r.cells.map(v=>v.ch).join(''),def.truth.join(''));
    console.log(def.id,t.state,r.results.filter(o=>o.paths.length).length,'matches');
   }
   if(i>=5&&r){
    tracked++;errors.push(corners.reduce((e,p,j)=>e+L.dist(L.project(truth,...p),r.q[j])/4,0));
    if(i>=16&&i<=23)covered.push(t.covered.size);
   }
  }
  assert.equal(tracked,29);
  assert(covered.every(n=>n>0));
  assert(errors.reduce((a,b)=>a+b,0)/errors.length<3);
  assert.equal(t.process({p:new Uint8Array(740*700).fill(220),w:700,h:740},def),null);
  console.log(tracked,'of 29',errors.reduce((a,b)=>a+b,0)/errors.length,'mean error',covered);
 }
})();
