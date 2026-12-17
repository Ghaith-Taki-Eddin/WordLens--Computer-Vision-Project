const sharp=require('sharp'),path=require('path'),assert=require('node:assert/strict');
const A=path.join(__dirname,'../app/src/main/assets');
const L=require(A+'/vision.js');
async function load(file,rotation=0){
 let {data,info}=await sharp(file).rotate(rotation).greyscale().raw().toBuffer({resolveWithObject:true});
 return {p:new Uint8Array(data),w:info.width,h:info.height};
}
async function run(){
 for(let lang of ['en','ar'])L.install(lang,await load(A+'/'+lang+'.png'));
 let tests=require('./cases.json');
 for(let def of tests){
  for(let angle of [0,90,180,270]){
   let im=await load(A+'/'+def.id+'.webp',angle);
   let res=L.solve(im,def);
   assert(res,def.id+' was not detected');
   const pred=res.cells.map(v=>v.ch).join(''),truth=def.truth.join('');
   assert.equal(pred,truth,def.id+' rotation '+angle);
   let found=res.results.filter(r=>r.paths.length);
   assert.equal(found.length,def.id==='classic'||def.id==='desk'?8:10);
   if(def.free)assert.equal(found.reduce((n,r)=>n+r.paths.length,0),19);
   for(let r of found)for(let p of r.paths){
    assert.equal(p.map(i=>pred[i]).join(''),r.word);
    assert.equal(p.length,new Set(p).size);
   }
   if(def.words===undefined)throw Error('Missing words');
   console.log(def.id,angle+'°',pred.length,'letters,',found.length,'exact words');
  }
 }
 assert(!L.detect({p:new Uint8Array(640*480).fill(200),w:640,h:480}));
 const cells=[...'ABXC'].map(ch=>({ch}));
 assert.deepEqual(L.freePaths(cells,2,2,['ABC','ACB','ABCA']).map(h=>h.paths.length),[1,1,0]);
 const tentative=[...'EDQE'].map(ch=>({ch,score:.78,top:[{ch,score:.78},{ch:'G',score:.75}]}));
 assert(L.straight(tentative,1,4,['EDGE'])[0].uncertain);
 assert(!L.straight(tentative,1,4,['EDGE'],false)[0].paths.length);
 const binary=Uint8Array.from([0,0,0,0,1,0,0,0,0]);
 assert(L.morph(binary,3,true).every(v=>v===1));
 assert.equal(L.components(binary,3).length,1);
 let a=Array.from({length:40},(_,i)=>[i%8,i/8|0]);
 const truth=[2,.1,12,-.2,3,7,.01,.04,1];
 let b=a.map((p,i)=>i%5===0?[1000-i,500+i]:L.project(truth,...p));
 let model=L.ransac(a,b,.01,100);
 assert.equal(model.good.length,32);assert(model.error<1e-5);
 console.log('Blank rejection, turns, no reuse, tentative readings, morphology, components and RANSAC passed.');
}
run().catch(e=>{console.error(e);process.exitCode=1});
