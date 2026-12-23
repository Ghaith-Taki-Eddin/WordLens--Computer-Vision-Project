/* Sparse pyramidal Lucas-Kanade, robust pose estimation and occlusion masking. */
(function(root){
'use strict';
const L=root.Lens;
const now=()=>typeof performance!=='undefined'?performance.now():Date.now();
function pyramid(a){
 const levels=[a];
 for(let i=1;i<=2;i++){
  const w=a.w>>1,h=a.h>>1,p=new Uint8Array(w*h);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
   const j=2*(y*a.w+x);p[y*w+x]=(a.p[j]+a.p[j+1]+a.p[j+a.w]+a.p[j+a.w+1])>>2;
  }
  a={w,h,p};levels.push(a);
 }
 return levels;
}
function flow(prev,next,point){
 let dx=0,dy=0,error=0;
 for(let l=2;l>=0;l--){
  dx*=2;dy*=2;
  const a=prev[l],b=next[l],x=point[0]/(1<<l),y=point[1]/(1<<l);
  if(x<6||y<6||x>=a.w-6||y>=a.h-6)return null;
  const buf=flow.buffer||(flow.buffer=new Float32Array(81*3));
  let xx=0,yy=0,xy=0,j=0;
  for(let v=-4;v<=4;v++)for(let u=-4;u<=4;u++){
   const i=(Math.round(y)+v)*a.w+Math.round(x)+u;
   const gx=(a.p[i+1]-a.p[i-1])*.5,gy=(a.p[i+a.w]-a.p[i-a.w])*.5;
   xx+=gx*gx;yy+=gy*gy;xy+=gx*gy;buf[j++]=gx;buf[j++]=gy;buf[j++]=a.p[i];
  }
  const det=xx*yy-xy*xy;
  if(det<1e6){if(l===0)return null;continue}
  for(let n=0;n<9;n++){
   let bx=0,by=0;error=0;j=0;
   for(let v=-4;v<=4;v++)for(let u=-4;u<=4;u++){
    const gx=buf[j++],gy=buf[j++],diff=buf[j++]-L.sample(b,Math.round(x)+u+dx,Math.round(y)+v+dy);
    bx+=gx*diff;by+=gy*diff;error+=Math.abs(diff);
   }
   const ex=(yy*bx-xy*by)/det,ey=(xx*by-xy*bx)/det;
   dx+=ex;dy+=ey;
   if(ex*ex+ey*ey<.002)break;
  }
 }
 return error/81<30&&dx*dx+dy*dy<5000?[point[0]+dx,point[1]+dy]:null;
}
function features(im,grid){
 const pts=[],{w,h,p}=im;
 for(let r=0;r<8;r++)for(let c=0;c<8;c++){
  const [x,y]=L.project(grid.H,(c+.5)/8,(r+.5)/8);
  let best=850,pt=null;
  for(let j=Math.round(y)-15;j<=y+15;j+=2)for(let i=Math.round(x)-15;i<=x+15;i+=2){
   if(i<10||j<10||i>w-10||j>h-10)continue;
   let xx=0,xy=0,yy=0;
   for(let v=-1;v<=1;v++)for(let u=-1;u<=1;u++){
    let k=(j+v)*w+i+u,gx=p[k+1]-p[k-1],gy=p[k+w]-p[k-w];
    xx+=gx*gx;xy+=gx*gy;yy+=gy*gy;
   }
   const det=(xx*yy-xy*xy)/(xx+yy+1);
   if(det>best){best=det;pt=[i,j]}
  }
  if(pt)pts.push(pt);
 }
 return pts;
}
function follow(prev,next,points,grid){
 const a=[],b=[];
 for(let p of points){let q=flow(prev,next,p);if(q){a.push(p);b.push(q)}}
 if(a.length<10)return null;
 const pose=L.ransac(a,b,2.4,28);
 if(!pose||pose.good.length<10||pose.good.length<.48*a.length||pose.error>2.1)return null;
 const q=grid.q.map(p=>L.project(pose.H,...p));
 let move=Math.max(...q.map((p,i)=>L.dist(p,grid.q[i])));
 if(!Number.isFinite(move)||move>100)return null;
 for(let i=0;i<4;i++){
  let ratio=L.dist(q[i],q[(i+1)%4])/L.dist(grid.q[i],grid.q[(i+1)%4]);
  if(ratio<.75||ratio>1.3)return null;
 }
 const H=L.fit(L.unit,q);
 if(!H)return null;
 return {grid:{...grid,q,H},motion:move,error:pose.error,points:pose.good.map(i=>b[i])};
}
function sharp(im,grid){
 const a=L.warp(im,grid.H,grid.cols*18,grid.rows*18),w=a.w;
 let dx=0,dy=0,lap=0;
 for(let i=w;i<a.p.length-w;i+=2){
  let x=a.p[i+1]+a.p[i-1]-2*a.p[i],y=a.p[i+w]+a.p[i-w]-2*a.p[i];
  lap+=(x+y)**2;dx+=x*x;dy+=y*y;
 }
 return lap/a.p.length>420&&Math.min(dx,dy)>.13*Math.max(dx,dy);
}
function visibility(reference,patch,grid){
 const covered=new Set();let mismatch=0;
 const {cols,rows}=grid;
 for(let n=0;n<rows*cols;n++){
  let old=0,current=0,diff=0,oldInk=0,newInk=0;
  const idx=12*(n%cols)+12*(n/cols|0)*patch.w;
  for(let j=1;j<11;j++)for(let i=1;i<11;i++){
   let k=idx+j*patch.w+i;old=Math.max(old,reference.p[k]);current=Math.max(current,patch.p[k]);
  }
  for(let j=1;j<11;j++)for(let i=1;i<11;i++){
   let k=idx+j*patch.w+i,x=reference.p[k]<old*.65,y=patch.p[k]<current*.65;
   diff+=x!==y?1:0;oldInk+=x;newInk+=y;
  }
  if(current<old*.72||diff>19||newInk<.3*oldInk||newInk>oldInk+12)covered.add(n);
  if(diff>10)mismatch++;
 }
 return {covered,changed:mismatch>rows*cols*.54||covered.size>rows*cols*.54};
}
class Tracker{
 constructor(){this.reset()}
 reset(){
  this.state='SEARCH';this.grid=this.result=this.prev=this.reference=null;
  this.votes=[];this.steady=this.count=this.changes=this.error=0;this.covered=new Set();this.points=[];
 }
 process(im,config){
  const started=now(),next=pyramid(im);this.count++;
  this.detectionMs=this.recognitionMs=this.trackingMs=0;
  if(this.state==='LOST')this.reset();
  if(!this.grid){
   const detectStart=now();
   const g=L.detect(im);
   this.detectionMs=now()-detectStart;
   if(g){this.grid=g;this.points=features(im,g);this.state='LOCK'}
  }else{
   const trackStart=now();
   const pose=follow(this.prev,next,this.points,this.grid);
   if(!pose){this.trackingMs=now()-trackStart;this.lastProcessMs=now()-started;this.reset();this.state='LOST';return null}
   this.error=pose.error;this.points=pose.points;this.grid=pose.grid;
   this.trackingMs=now()-trackStart;
   this.steady=pose.motion<Math.max(3,im.w*.008)?this.steady+1:0;
   if(!this.result){
    if(this.steady>=2&&sharp(im,this.grid)){
     this.state='READ';
     const readStart=now();
     const result=L.solve(im,config,this.grid,this.votes);
     this.recognitionMs=now()-readStart;
     if(this.votes.length===3){
      this.result=result;this.grid={q:result.q,H:result.H,rows:result.rows,cols:result.cols};
      this.grid.method=result.method||'framed';
      this.reference=L.warp(im,result.H,result.cols*12,result.rows*12);
      this.key=L.warp(im,result.H,320);this.keyPyr=pyramid(this.key);
      this.keyPts=features(this.key,{H:[319,0,0,0,319,0,0,0,1]});
      this.state='TRACK';this.votes=[];
     }
    }else{this.votes=[];this.state='LOCK'}
   }else{
    // Match to the first readable rectification to limit accumulated flow drift.
    let g=this.grid;
    if(this.count%6===0){
     let patch=L.warp(im,g.H,320);
     const ref={q:[[0,0],[319,0],[319,319],[0,319]]};
     let fix=follow(this.keyPyr,pyramid(patch),this.keyPts,ref);
     if(fix&&fix.motion<8){
      g.q=fix.grid.q.map(p=>L.project(g.H,p[0]/319,p[1]/319));g.H=L.fit(L.unit,g.q);
     }
    }
    const mask=visibility(this.reference,L.warp(im,g.H,g.cols*12,g.rows*12),g);
    this.covered=mask.covered;this.changes=mask.changed?this.changes+1:0;
    if(this.changes>=2){this.reset();this.state='LOST';return null}
    const alpha=pose.motion<2?.45:.92;
    this.result.q=g.q.map((p,i)=>p.map((a,j)=>alpha*a+(1-alpha)*this.result.q[i][j]));
    this.result.H=L.fit(L.unit,this.result.q);
   }
   if(this.points.length<32||this.count%12===0)this.points=features(im,this.grid);
  }
  this.prev=next;this.lastProcessMs=now()-started;return this.changes?null:this.result;
 }
}
Object.assign(L,{Tracker,flow,pyramid,features,visibility,sharp});
})(globalThis);
