/* Classical image processing in the WebView, independent of platform and storage. */
(function(root){
'use strict';
const EN='ABCDEFGHIJKLMNOPQRSTUVWXYZ', AR='ابتثجحخدذرزسشصضطظعغفقكلمنهوي';
const dots={'ب':-1,'ت':2,'ث':3,'ج':-1,'خ':1,'ذ':1,'ز':1,'ش':3,'ض':1,'ظ':1,'غ':1,'ف':1,'ق':2,'ن':1,'ي':-2};
const MIN_GRID=5,MAX_GRID=20,PATCH=384,MIN_RESPONSE=.10,MIN_LEAD=.05;
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
const unit=[[0,0],[1,0],[1,1],[0,1]];
const turn=(q,k)=>q.slice(k).concat(q.slice(0,k));
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const project=(H,x,y)=>{const z=H[6]*x+H[7]*y+H[8];return [(H[0]*x+H[1]*y+H[2])/z,(H[3]*x+H[4]*y+H[5])/z]};
function mul(A,B){
 const M=[];
 for(let i=0;i<9;i++) {let j=i%3,k=i-j;M.push(A[k]*B[j]+A[k+1]*B[j+3]+A[k+2]*B[j+6])}
 return M;
}
function norm(points){
 let x=0,y=0,d=0; for(let p of points){x+=p[0];y+=p[1]}
 x/=points.length;y/=points.length;
 for(let p of points)d+=dist(p,[x,y]);
 let s=Math.SQRT2*points.length/(d||1);
 return [[s,0,-s*x,0,s,-s*y,0,0,1],[1/s,0,x,0,1/s,y,0,0,1]];
}
// Normalized DLT. Select the least eigenvector of A^T A by Jacobi rotations.
function fit(a,b){
 if(a.length<4||a.length!==b.length)return null;
 const [T]=norm(a),[S,inv]=norm(b),A=new Float64Array(81),V=new Float64Array(81);
 for(let i=0;i<9;i++)V[i*10]=1;
 for(let k=0;k<a.length;k++){
  const [x,y]=project(T,...a[k]),[u,v]=project(S,...b[k]);
  for(const row of [[x,y,1,0,0,0,-u*x,-u*y,-u],[0,0,0,x,y,1,-v*x,-v*y,-v]])
   for(let i=0;i<9;i++) for(let j=0;j<9;j++)A[i*9+j]+=row[i]*row[j];
 }
 for(let pass=0;pass<25;pass++){
  let large=0;
  for(let i=0;i<8;i++)for(let j=i+1;j<9;j++){
   let f=A[9*i+j]; if(Math.abs(f)<1e-11)continue;large++;
   const theta=.5*Math.atan2(2*f,A[j*10]-A[i*10]),c=Math.cos(theta),s=Math.sin(theta);
   for(let k=0;k<9;k++){
    let p=k*9+i,q=k*9+j,l=A[p],r=A[q];A[p]=c*l-s*r;A[q]=s*l+c*r;
    l=V[p];r=V[q];V[p]=c*l-s*r;V[q]=s*l+c*r;
   }
   for(let k=0;k<9;k++){
    const p=i*9+k,q=j*9+k,l=A[p],r=A[q];A[p]=c*l-s*r;A[q]=s*l+c*r;
   }
  }
  if(!large)break;
 }
 let ids=Array.from({length:9},(_,i)=>i).sort((i,j)=>A[i*10]-A[j*10]);
 if(A[10*ids[1]]<1e-10)return null;
 let H=mul(inv,mul(ids.map((_,i)=>V[9*i+ids[0]]),T));
 return Math.abs(H[8])<1e-12?null:H.map(v=>v/H[8]);
}
function ransac(src,dst,tol=2,reps=42){
 if(src.length<4)return null;
 let seed=413,best=[],loss=Infinity;
 for(let k=0;k<reps;k++){
  const idx=new Set();
  while(idx.size<4){seed=(1664525*seed+1013904223)>>>0;idx.add(Math.floor(seed/4294967296*src.length))}
  let H=fit([...idx].map(i=>src[i]),[...idx].map(i=>dst[i])); if(!H)continue;
  const good=[];let err=0;
  for(let i=0;i<src.length;i++){
   let d=dist(project(H,...src[i]),dst[i]);
   if(d<tol){good.push(i);err+=d}
  }
  if(good.length>best.length||good.length===best.length&&err<loss){best=good;loss=err}
  if(k>=4 && best.length>.94*src.length)break;
 }
 let H=fit(best.map(i=>src[i]),best.map(i=>dst[i]));
 return H?{H,good:best,error:best.reduce((s,i)=>s+dist(project(H,...src[i]),dst[i]),0)/best.length}:null;
}
function sample(im,x,y){
 const {w,h,p}=im;
 if(x<0||y<0||x>w-1||y>h-1)return 255;
 const i=x|0,j=y|0,a=x-i,b=y-j,k=j*w+i,r=i+1<w?1:0,s=j+1<h?w:0;
 return (1-b)*((1-a)*p[k]+a*p[k+r])+b*((1-a)*p[k+s]+a*p[k+s+r]);
}
function warp(im,H,w,h=w){
 let p=new Uint8Array(w*h);
 for(let y=0;y<h;y++){
  let v=(y+.5)/h,c=H[1]*v+H[2],f=H[4]*v+H[5],g=H[7]*v+H[8];
  for(let x=0;x<w;x++){
   let u=(x+.5)/w,z=H[6]*u+g;
   p[y*w+x]=Math.round(sample(im,(H[0]*u+c)/z,(H[3]*u+f)/z));
  }
 }
 return {p,w,h};
}
function threshold(im,r=14,bias=12){
 const {w,h,p}=im,W=w+1,t=new Int32Array(W*(h+1)),bin=new Uint8Array(w*h);
 for(let y=0;y<h;y++){
  let sum=0;
  for(let x=0;x<w;x++){sum+=p[y*w+x];t[(y+1)*W+x+1]=t[y*W+x+1]+sum}
 }
 for(let y=0;y<h;y++){
  const top=Math.max(0,y-r),bottom=Math.min(y+r+1,h);
  for(let x=0;x<w;x++){
   let l=Math.max(0,x-r),a=Math.min(w,x+r+1);
   let avg=(t[bottom*W+a]-t[bottom*W+l]-t[top*W+a]+t[top*W+l])/((a-l)*(bottom-top));
   bin[y*w+x]=p[y*w+x]<avg-bias?1:0;
  }
 }
 return bin;
}
function morph(bin,w,dilate){
 const out=new Uint8Array(bin.length),h=bin.length/w;
 for(let i=0;i<bin.length;i++){
  const x=i%w,y=i/w|0;
  let v=dilate?0:1;
  for(let j=Math.max(y-1,0);j<=Math.min(y+1,h-1);j++)
   for(let k=Math.max(x-1,0);k<=Math.min(x+1,w-1);k++)v=dilate?v|bin[j*w+k]:v&bin[j*w+k];
  out[i]=v;
 }
 return out;
}
// Flood-fill foreground. Large regions only retain their boundary coordinates.
function components(bin,w,target=1,min=1,large=false){
 const h=bin.length/w,seen=new Uint8Array(bin.length),stack=new Int32Array(bin.length),results=[];
 for(let start=0;start<bin.length;start++){
  if(seen[start]||bin[start]!==target)continue;
  let a=w,b=h,c=0,d=0,n=1,m=0,sy=0;
  seen[start]=1;stack[0]=start;
  while(m<n){
   let k=stack[m++],x=k%w,y=k/w|0;
   a=Math.min(a,x);b=Math.min(b,y);c=Math.max(c,x);d=Math.max(d,y);sy+=y;
   for(let j=Math.max(0,y-1);j<=Math.min(h-1,y+1);j++)
    for(let i=Math.max(0,x-1);i<=Math.min(w-1,x+1);i++){
     let u=j*w+i;
     if(!seen[u]&&bin[u]===target){seen[u]=1;stack[n++]=u}
    }
  }
  if(n<min)continue;
  let obj={a,b,c,d,w:c-a+1,h:d-b+1,cy:sy/n,n};
  if(large){
   if(a<1||b<1||c>=w-2||d>=h-2||obj.w<w*.15||obj.h<h*.12)continue;
   let edge=[];
   for(let i=0;i<n;i++){
    let k=stack[i];
    if(bin[k-1]!==target||bin[k+1]!==target||bin[k-w]!==target||bin[k+w]!==target)edge.push([k%w,k/w|0]);
   }
   obj.edge=edge;
  }else obj.pixels=stack.slice(0,n);
  results.push(obj);
 }
 return results.sort((a,b)=>b.n-a.n);
}
function quad(edge){
 function far(point){
  let high=0,pt;
  for(let p of edge){
   let d=(p[0]-point[0])**2+(p[1]-point[1])**2;
   if(d>high){high=d;pt=p}
  }
  return pt;
 }
 let a=far(edge[0]),b=far(a),left,right,lo=0,hi=0;
 for(let p of edge){
  const v=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);
  if(v<lo){lo=v;left=p}
  if(v>hi){hi=v;right=p}
 }
 if(!left||!right||Math.min(-lo,hi)<.11*(hi-lo))return null;
 let q=[a,left,b,right],index=0;
 for(let i=1;i<4;i++)if(q[i][0]+q[i][1]<q[index][0]+q[index][1])index=i;
 return turn(q,index);
}
function periodic(profile){
 let ink=0;
 for(let v of profile)ink+=v;
 const scores=[],phases=[];
 for(let n=MIN_GRID;n<=MAX_GRID;n++){
  let re=0,im=0;
  for(let j=0;j<profile.length;j++){
   const angle=2*Math.PI*(j+.5)*n/profile.length;
   re+=profile[j]*Math.cos(angle);im-=profile[j]*Math.sin(angle);
  }
  re/=Math.max(1,ink);im/=Math.max(1,ink);
  scores.push(-re);phases.push(Math.atan2(-im,-re)/(2*Math.PI));
 }
 let best=0,runner=-Infinity;
 for(let i=0;i<scores.length;i++)if(scores[i]>scores[best])best=i;
 for(let i=0;i<scores.length;i++)if(i!==best)runner=Math.max(runner,scores[i]);
 return {n:MIN_GRID+best,score:scores[best],lead:scores[best]-runner,phase:phases[best],
  reliable:scores[best]>=MIN_RESPONSE&&scores[best]-runner>=MIN_LEAD};
}
function lineRuns(bin,w,h,length,horizontal){
 const out=new Uint8Array(bin.length),outer=horizontal?h:w,inner=horizontal?w:h;
 for(let a=0;a<outer;a++){
  let start=-1;
  for(let b=0;b<=inner;b++){
   const on=b<inner&&bin[horizontal?a*w+b:b*w+a];
   if(on&&start<0)start=b;
   if(!on&&start>=0){
    if(b-start>=length)for(let k=start;k<b;k++)out[horizontal?a*w+k:k*w+a]=1;
    start=-1;
   }
  }
 }
 return out;
}
function cleanGridInk(bin,w,h){
 const horizontal=lineRuns(bin,w,h,Math.max(8,w>>2),true);
 const vertical=lineRuns(bin,w,h,Math.max(8,h>>2),false);
 const rules=new Uint8Array(bin.length),out=new Uint8Array(bin.length);
 for(let i=0;i<bin.length;i++)rules[i]=horizontal[i]|vertical[i];
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let rule=0;
  for(let j=Math.max(0,y-1);j<=Math.min(h-1,y+1)&&!rule;j++)
   for(let k=Math.max(0,x-1);k<=Math.min(w-1,x+1);k++)rule|=rules[j*w+k];
  if(x>=11&&y>=11&&x<w-11&&y<h-11&&!rule)out[y*w+x]=bin[y*w+x];
 }
 return out;
}
function frameSupport(patch){
 const {w,h,p}=patch,edges=[];
 for(let side=0;side<4;side++){
  let supported=0;
  for(let sample=0;sample<32;sample++){
   const along=Math.round((sample+.5)*(side%2?h:w)/32),values=[];
   for(let d=-18;d<=18;d++){
    let x,y;
    if(side===0){x=along;y=d}
    else if(side===1){x=w-1-d;y=along}
    else if(side===2){x=along;y=h-1-d}
    else{x=d;y=along}
    values.push(x<0||y<0||x>=w||y>=h?255:p[y*w+x]);
   }
   const flanks=Math.min(Math.max(...values.slice(0,5)),Math.max(...values.slice(-5)));
   const trough=Math.min(...values.slice(5,32));
   if(flanks-trough>=10)supported++;
  }
  edges.push(supported/32);
 }
 return edges;
}
function inspect(im,q,framed=true){
 const H=fit(unit,q);if(!H)return null;
 const patch=warp(im,H,PATCH),binary=threshold(patch,15,9),cleaned=cleanGridInk(binary,PATCH,PATCH);
 const xs=new Float64Array(PATCH),ys=new Float64Array(PATCH);
 for(let i=0;i<cleaned.length;i++)if(cleaned[i]){xs[i%PATCH]++;ys[i/PATCH|0]++}
 const X=periodic(xs),Y=periodic(ys);
 if(!X.reliable||!Y.reliable)return null;
 const ratio=Math.sqrt(X.n/Y.n);
 if(Math.abs(X.phase)>Math.max(1,ratio)/16||Math.abs(Y.phase)>Math.max(1,1/ratio)/16)return null;
 const counts=new Uint32Array(X.n*Y.n);
 for(let y=0;y<PATCH;y++)for(let x=0;x<PATCH;x++)if(cleaned[y*PATCH+x]){
  counts[(y*Y.n/PATCH|0)*X.n+(x*X.n/PATCH|0)]++;
 }
 let populated=0;
 for(let count of counts){
  const fill=count*counts.length/(PATCH*PATCH);
  if(fill>.024&&fill<.51)populated++;
 }
 const occupancy=populated/counts.length;
 if(occupancy<.78)return null;
 const support=framed?frameSupport(patch):[];
 if(framed&&Math.min(...support)<.25)return null;
 const score=X.score+Y.score+occupancy+(framed?1.5*Math.min(...support):0);
 return {q,H,cols:X.n,rows:Y.n,score,method:framed?'framed':'borderless',
  occupancy,support};
}
function legacyPeriod(profile){
 let best={score:-1};
 for(let n=8;n<=16;n++){
  let score=0,ink=0;
  for(let i=0;i<profile.length;i++){
   ink+=profile[i];score-=profile[i]*Math.cos(2*Math.PI*(i+.5)*n/profile.length);
  }
  score/=ink||1;
  if(score>best.score)best={score,n};
 }
 return best;
}
function legacyInspect(im,q){
 const H=fit(unit,q);if(!H)return null;
 const N=288,patch=warp(im,H,N),bin=threshold(patch,10,14),xs=new Int32Array(N),ys=new Int32Array(N);
 for(let i=0;i<bin.length;i++){
  const x=i%N,y=i/N|0;
  if(x>6&&y>6&&x<N-7&&y<N-7&&bin[i]){xs[x]++;ys[y]++}
 }
 for(const profile of [xs,ys])for(let i=0;i<N;i++)if(profile[i]>.7*N)profile[i]=0;
 const X=legacyPeriod(xs),Y=legacyPeriod(ys);
 if(Math.min(X.score,Y.score)<.13)return null;
 const counts=new Uint16Array(X.n*Y.n);
 for(let i=0;i<bin.length;i++){
  const x=i%N,y=i/N|0;
  if(xs[x]&&ys[y]&&bin[i])counts[(y*Y.n/N|0)*X.n+(x*X.n/N|0)]++;
 }
 const fill=counts.filter(a=>a*counts.length/N/N>.018&&a*counts.length/N/N<.55).length/counts.length;
 if(fill<.75)return null;
 return {q,H,cols:X.n,rows:Y.n,score:X.score+Y.score+fill,method:'framed',occupancy:fill};
}
function detectLegacy(im){
 const scale=Math.min(1,660/Math.max(im.w,im.h));
 const small=scale<1?resize(im,Math.round(im.w*scale),Math.round(im.h*scale)):im;
 const {w,h}=small,mask=threshold(small,15,14);
 let best=null;
 for(let foreground of [0,1]){
  const list=components(mask,w,foreground,Math.max(240,w*h*.001),true);
  for(const region of list.slice(0,12)){
   let q=quad(region.edge);if(!q)continue;
   q=q.map(([x,y])=>[(x+.5)*im.w/w-.5,(y+.5)*im.h/h-.5]);
   const lengths=q.map((p,i)=>dist(p,q[(i+1)%4]));
   if(Math.min(...lengths)<90||Math.max(...lengths)>3.2*Math.min(...lengths))continue;
   const grid=legacyInspect(im,q);
   if(grid&&(!best||grid.score>best.score))best=grid;
  }
 }
 return best;
}
function resize(im,w,h){
 let p=new Uint8Array(w*h);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++)p[y*w+x]=sample(im,(x+.5)*im.w/w-.5,(y+.5)*im.h/h-.5);
 return {w,h,p};
}
function detectModern(im){
 let scale=Math.min(1,800/Math.max(im.w,im.h));
 const small=scale<1?resize(im,Math.round(im.w*scale),Math.round(im.h*scale)):im;
 let {w,h}=small,adaptive=threshold(small,15,9),otsuMask=new Uint8Array(w*h),split=otsu(small.p);
 for(let i=0;i<otsuMask.length;i++)otsuMask[i]=small.p[i]<=split?1:0;
 let bestFrame=null;
 for(const mask of [adaptive,otsuMask]){
  const quads=[];
  for(let foreground of [0,1]){
   const list=components(mask,w,foreground,Math.max(100,w*h*.0005),true);
   for(let region of list.slice(0,12)){
    let q=quad(region.edge);if(!q)continue;
    q=q.map(([x,y])=>[(x+.5)*im.w/w-.5,(y+.5)*im.h/h-.5]);
    let lengths=q.map((p,i)=>dist(p,q[(i+1)%4]));
    if(Math.min(...lengths)<70||Math.max(...lengths)>5.2*Math.min(...lengths))continue;
    if(quads.some(old=>Math.max(...q.map((p,i)=>dist(p,old[i])))<2))continue;
    quads.push(q);
   }
  }
  quads.sort((a,b)=>{
   const area=q=>Math.abs(q.reduce((s,p,i)=>s+p[0]*q[(i+1)%4][1]-p[1]*q[(i+1)%4][0],0))/2;
   return area(b)-area(a);
  });
  let minArea=0,best=null;
  for(let q of quads){
   const area=Math.abs(q.reduce((s,p,i)=>s+p[0]*q[(i+1)%4][1]-p[1]*q[(i+1)%4][0],0))/2;
   if(area<minArea)continue;
   const grid=inspect(im,q,true);
   if(grid&&(!best||grid.score>best.score)){
    if(!best)minArea=area*.5;
    best=grid;
   }
  }
  if(best&&(!bestFrame||best.score>bestFrame.score))bestFrame=best;
 }
 if(bestFrame)return bestFrame;
 const fits=[adaptive,otsuMask].map(mask=>fitBorderless(mask,w,h,MIN_GRID,MAX_GRID)).filter(Boolean);
 const fitGrid=fits.sort((a,b)=>b.rows*b.cols*b.score-a.rows*a.cols*a.score)[0];
 if(!fitGrid)return null;
 fitGrid.q=fitGrid.q.map(([x,y])=>[(x+.5)*im.w/w-.5,(y+.5)*im.h/h-.5]);
 fitGrid.H=fit(unit,fitGrid.q);
 return fitGrid;
}
function detect(im){
 const grid=detectModern(im);
 if(grid&&grid.rows>=8&&grid.rows<=16&&grid.cols>=8&&grid.cols<=16){
  const legacy=detectLegacy(im);
  if(legacy&&legacy.rows===grid.rows&&legacy.cols===grid.cols)return legacy;
 }
 return grid;
}
function median(values){
 if(!values.length)return 0;
 const sorted=values.slice().sort((a,b)=>a-b),mid=sorted.length>>1;
 return sorted.length%2?sorted[mid]:(sorted[mid-1]+sorted[mid])/2;
}
function componentStats(bin,w){
 const h=bin.length/w,seen=new Uint8Array(bin.length),stack=new Int32Array(bin.length),out=[];
 for(let start=0;start<bin.length;start++){
  if(seen[start]||!bin[start])continue;
  let top=h,bottom=0,left=w,right=0,sx=0,sy=0,head=0,tail=1,count=0;
  seen[start]=1;stack[0]=start;
  while(head<tail){
   const k=stack[head++],x=k%w,y=k/w|0;
   left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);
   sx+=x;sy+=y;count++;
   for(let yy=Math.max(0,y-1);yy<=Math.min(h-1,y+1);yy++)for(let xx=Math.max(0,x-1);xx<=Math.min(w-1,x+1);xx++){
    const n=yy*w+xx;
    if(!seen[n]&&bin[n]){seen[n]=1;stack[tail++]=n}
   }
  }
  if(count>=4)out.push({a:left,b:top,c:right,d:bottom,w:right-left+1,h:bottom-top+1,
   area:count,cx:sx/count,cy:sy/count});
 }
 return out;
}
function plainNeighbors(points,scale){
 const n=points.length,near=Array.from({length:n},()=>[]);
 for(let i=0;i<n;i++)for(let j=0;j<n;j++)if(i!==j){
  const d=dist(points[i],points[j]);
  if(d>scale*1.12&&d<scale*4.5){
   const list=near[i];let at=list.findIndex(v=>d<v.d);
   if(at<0)at=list.length;
   list.splice(at,0,{j,d,a:Math.atan2(points[j][1]-points[i][1],points[j][0]-points[i][0])});
   if(list.length>9)list.pop();
  }
 }
 const hist=new Float64Array(90);
 for(const list of near)for(const v of list){
  const degrees=(v.a*180/Math.PI%90+90)%90;
  hist[Math.floor(degrees)]+=Math.pow(scale/v.d,3);
 }
 let peak=0;
 for(let i=0;i<90;i++){
  let score=0;for(let j=-9;j<=9;j++)score+=hist[(i+j+90)%90];
  if(score>(peak===0?-Infinity:peak.score))peak={i,score};
 }
 let theta=((peak.i+45)%90-45)*Math.PI/180,cos=0,sin=0,count=0;
 for(const list of near)for(const v of list){
  const delta=v.a-theta,wrapped=delta-Math.round(delta/(Math.PI/2))*Math.PI/2;
  if(Math.abs(wrapped)<.30){cos+=Math.cos(4*delta)/(v.d*v.d);sin+=Math.sin(4*delta)/(v.d*v.d);count++}
 }
 if(count<32)return null;
 theta+=Math.atan2(sin,cos)/4;theta=(theta+Math.PI/4)%(Math.PI/2)-Math.PI/4;
 const adj=Array.from({length:4},()=>new Int32Array(n).fill(-1));
 const lengths=Array.from({length:4},()=>new Float64Array(n).fill(Infinity));
 for(let i=0;i<n;i++)for(const v of near[i]){
  let axis=Math.round((v.a-theta)/(Math.PI/2));axis=(axis%4+4)%4;
  if(Math.abs(v.a-theta-Math.round((v.a-theta)/(Math.PI/2))*Math.PI/2)<.39&&v.d<lengths[axis][i]){
   adj[axis][i]=v.j;lengths[axis][i]=v.d;
  }
 }
 const pitches=[];
 for(let axis=0;axis<2;axis++){
  const values=[];
  for(let d of [axis,axis+2])for(let x of lengths[d])if(Number.isFinite(x))values.push(x);
  if(values.length<16)return null;
  pitches[axis]=median(values);
  for(let d of [axis,axis+2])for(let i=0;i<n;i++)
   if(lengths[d][i]<.60*pitches[axis]||lengths[d][i]>1.45*pitches[axis])adj[d][i]=-1;
 }
 const original=adj.map(a=>a.slice());
 for(let d=0;d<4;d++)for(let i=0;i<n;i++){
  const j=original[d][i];
  if(j>=0&&original[(d+2)%4][j]!==i)adj[d][i]=-1;
 }
 return {adj,pitches,theta};
}
function plainClusters(adj){
 const n=adj[0].length,seen=new Uint8Array(n),directions=[[1,0],[0,1],[-1,0],[0,-1]],groups=[];
 for(let root=0;root<n;root++){
  if(seen[root])continue;
  const queue=[[root,0,0]],cells=[];seen[root]=1;
  for(let head=0;head<queue.length;head++){
   const [i,x,y]=queue[head];cells.push({i,x,y});
   for(let d=0;d<4;d++){
    const j=adj[d][i];
    if(j>=0&&!seen[j]){seen[j]=1;queue.push([j,x+directions[d][0],y+directions[d][1]])}
   }
  }
  if(cells.length>=20)groups.push(cells);
 }
 return groups.sort((a,b)=>b.length-a.length).slice(0,5);
}
function convex(points){
 let sign=0;
 for(let i=0;i<points.length;i++){
  const a=points[i],b=points[(i+1)%points.length],c=points[(i+2)%points.length];
  const cross=(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]);
  if(Math.abs(cross)<1e-6)return false;
  if(sign&&Math.sign(cross)!==sign)return false;
  sign=Math.sign(cross);
 }
 return true;
}
function plainRuled(mask,w,q,rows,cols){
 const H=fit(unit,q);if(!H)return false;
 const step=12,patch=warp({p:mask,w,h:mask.length/w},H,cols*step,rows*step);
 for(const [length,bands,horizontal] of [[patch.w,cols,false],[patch.h,rows,true]]){
  const profiles=new Float64Array(length),span=horizontal?patch.w:patch.h;
  for(let y=0;y<patch.h;y++)for(let x=0;x<patch.w;x++)profiles[horizontal?y:x]+=patch.p[y*patch.w+x]/span;
  let lines=0;
  for(let band=1;band<bands;band++){
   let strong=0;
   for(let k=-1;k<=1;k++){
    const at=band*step+k;
    if(at>=0&&at<length&&profiles[at]>.55)strong++;
   }
   if(strong>=2)lines++;
  }
  if(lines>bands*.5)return true;
 }
 return false;
}
function plainCandidate(points,boxes,group,mask,w,min,max){
 const indices=group.map(v=>v.i),src=indices.map(i=>points[i]),dst=group.map(v=>[v.x,v.y]);
 const model=ransac(src,dst,.22,200);
 if(!model||model.good.length<20)return null;
 const uv=points.map(p=>project(model.H,...p));
 if(uv.some(p=>!p.every(Number.isFinite)))return null;
 const integer=uv.map(p=>p.map(Math.round)),residual=uv.map((p,i)=>dist(p,integer[i]));
 const consensus=model.good.map(local=>indices[local]).filter(i=>residual[i]<.22);
 if(consensus.length<20)return null;
 const low=[0,1].map(axis=>Math.min(...consensus.map(i=>integer[i][axis]))-2);
 const high=[0,1].map(axis=>Math.max(...consensus.map(i=>integer[i][axis]))+2);
 const minimumArea=.40*median(consensus.map(i=>boxes[i].area)),anchorSet=new Set();
 for(let i=0;i<points.length;i++){
  if(residual[i]<.22&&boxes[i].area>=minimumArea&&integer[i].every((v,a)=>v>=low[a]&&v<=high[a]))
   anchorSet.add(integer[i].join(','));
 }
 const anchors=[...anchorSet].map(value=>({p:value.split(',').map(Number)}));
 if(anchors.length<16)return null;
 const anchorBounds=[0,1].map(axis=>{
  const counts=new Map();
  for(const a of anchors)counts.set(a.p[axis],(counts.get(a.p[axis])||0)+1);
  const strongest=Math.max(...counts.values());
  return [...counts].filter(([,n])=>n>=Math.max(3,.55*strongest)).map(([v])=>v);
 });
 if(anchorBounds.some(v=>!v.length))return null;
 const [xs,ys]=anchorBounds,left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
 const rows=bottom-top+1,cols=right-left+1;
 if(rows<min||rows>max||cols<min||cols>max)return null;
 const supported=new Set(anchors.map(a=>a.p.join(',')));
 if(supported.size<16)return null;
 const inside=integer.map(p=>p[0]>=left&&p[0]<=right&&p[1]>=top&&p[1]<=bottom);
 const bodyInliers=[];
 for(let i=0;i<points.length;i++)if(inside[i]&&residual[i]<.24)bodyInliers.push(i);
 bodyInliers.sort((a,b)=>boxes[b].area-boxes[a].area);
 const unique=new Map();
 for(const i of bodyInliers){
  const key=(integer[i][1]-top)*cols+integer[i][0]-left;
  if(!unique.has(key))unique.set(key,i);
 }
 const inliers=[...unique.values()];
 if(inliers.length<4)return null;
 const fill=inliers.length/(rows*cols),error=median(inliers.map(i=>residual[i]));
 const area=median(model.good.map(local=>boxes[indices[local]].area));
 const substantial=points.reduce((n,_,i)=>n+(inside[i]&&boxes[i].area>.4*area?1:0),0);
 const signatures=new Set(inliers.map(i=>`${boxes[i].w},${boxes[i].h},${boxes[i].area}`)).size;
 if(fill<.84||error>.135||substantial>rows*cols*1.18||signatures<Math.min(12,inliers.length/8))return null;
 const inverse=fit(inliers.map(i=>integer[i]),inliers.map(i=>points[i]));
 if(!inverse)return null;
 const corners=[[left-.5,top-.5],[right+.5,top-.5],[right+.5,bottom+.5],[left-.5,bottom+.5]]
  .map(p=>project(inverse,...p));
 if(!corners.flat().every(Number.isFinite)||!convex(corners)||plainRuled(mask,w,corners,rows,cols))return null;
 return {q:corners,rows,cols,score:fill*(1-error),method:'borderless',occupancy:fill};
}
function fitBorderless(mask,w,h,min=MIN_GRID,max=MAX_GRID){
 const parts=componentStats(mask,w),short=Math.min(w,h);
 const plausible=parts.map((p,i)=>({p,i,size:Math.max(p.w,p.h)}))
  .filter(v=>v.p.area>=4&&v.size<short*.28&&v.size<=10*Math.min(v.p.w,v.p.h));
 if(plausible.length<20)return null;
 const ranked=plausible.slice().sort((a,b)=>b.p.area-a.p.area);
 const scale=median(ranked.slice(0,Math.max(20,Math.floor(plausible.length/3))).map(v=>v.size));
 const bodies=plausible.filter(v=>v.size>=.40*scale&&v.size<1.85*scale&&v.p.area>=.045*scale*scale);
 if(bodies.length<20||bodies.length>1000)return null;
 const grouped=bodies.map(v=>({a:v.p.a,b:v.p.b,c:v.p.c,d:v.p.d,
  w:v.p.w,h:v.p.h,area:v.p.area,cx:(v.p.a+v.p.c)/2,cy:(v.p.b+v.p.d)/2}));
 const marks=plausible.filter(v=>v.size<.4*scale&&v.p.area>=.002*scale*scale);
 if(marks.length&&marks.length<=3*bodies.length)for(const mark of marks){
  let best=-1,distance=Infinity;
  for(let i=0;i<grouped.length;i++){
   const d=dist([mark.p.cx,mark.p.cy],[grouped[i].cx,grouped[i].cy]);
   if(d<distance){distance=d;best=i}
  }
  if(best>=0&&distance<.74*scale){
   const box=grouped[best],p=mark.p;
   box.a=Math.min(box.a,p.a);box.b=Math.min(box.b,p.b);box.c=Math.max(box.c,p.c);box.d=Math.max(box.d,p.d);
   box.w=box.c-box.a+1;box.h=box.d-box.b+1;box.cx=(box.a+box.c)/2;box.cy=(box.b+box.d)/2;
  }
 }
 const points=grouped.map(p=>[p.cx,p.cy]),neighbors=plainNeighbors(points,scale);
 if(!neighbors)return null;
 const fits=[];
 for(const group of plainClusters(neighbors.adj)){
  const result=plainCandidate(points,grouped,group,mask,w,MIN_GRID,MAX_GRID);
  if(result)fits.push(result);
 }
 return fits.sort((a,b)=>b.rows*b.cols*b.score-a.rows*a.cols*a.score)[0]||null;
}
function crop(im,x,y,w,h=w){
 let p=new Uint8Array(w*h);
 for(let i=0;i<h;i++)p.set(im.p.subarray((i+y)*im.w+x,(i+y)*im.w+x+w),i*w);
 return {p,w,h};
}
function otsu(p){
 let hist=new Uint32Array(256),total=0;
 for(let v of p){hist[v]++;total+=v}
 let high=-1,split=0,s=0,n=0;
 for(let i=0;i<255;i++){
  n+=hist[i];s+=i*hist[i]; if(!n||n===p.length)continue;
  const v=(s*p.length-n*total)**2/(n*(p.length-n));
  if(v>high){high=v;split=i}
 }
 return split;
}
function normalized(body,w){
 const f=new Float32Array(16*16);
 if(!body)return f;
 const ratio=body.w/body.h,dx=14*Math.min(1,(ratio/.82)**.72),dy=14*Math.min(1,(1.18/ratio)**.72);
 for(let k of body.pixels){
  const x=7.5+((k%w-body.a+.5)/body.w-.5)*dx,y=7.5+(((k/w|0)-body.b+.5)/body.h-.5)*dy;
  const i=x|0,j=y|0,a=x-i,b=y-j,z=j*16+i;
  f[z]+=(1-a)*(1-b);f[z+1]+=a*(1-b);f[z+16]+=(1-a)*b;f[z+17]+=a*b;
 }
 let g=new Float32Array(256),s=0,n=0;
 for(let i=0;i<256;i++){
  let a=(f[i]*4+2*((f[i-1]||0)+(f[i+1]||0)+(f[i-16]||0)+(f[i+16]||0))+
   (f[i-17]||0)+(f[i+17]||0)+(f[i+15]||0)+(f[i-15]||0));
  g[i]=a;s+=a;n+=a*a;
 }
 const scale=1/Math.sqrt(Math.max(1e-8,n-s*s/256));
 for(let i=0;i<256;i++)g[i]=(g[i]-s/256)*scale;
 return g;
}
function describe(cell,ar){
 const {w,p}=cell,t=otsu(p),bin=p.map(x=>x<=t?1:0);
 let parts=components(bin,w),body=parts[0],count=0,above=0,below=0;
 if(!body||body.n<5)return {f:new Float32Array(256),ratio:1,count:0,holes:0,blank:true};
 if(ar){
  let x=w,y=w,r=0,b=0;
  for(let m of parts.slice(1)){
   if(m.n<Math.max(2,body.n*.011)||m.n>.62*body.n||m.w>1.3*body.w)continue;
   x=Math.min(x,m.a);r=Math.max(r,m.c);y=Math.min(y,m.b);b=Math.max(b,m.d);
   const v=m.w>m.h*1.6?2:1;
   if(m.cy<body.cy)above+=v;else below+=v;
  }
  count=above>=below?Math.min(3,above):-Math.min(3,below);
  let dw=r-x+1,dh=b-y+1;
  if(count>0&&body.w>1.5*body.h&&dh>=.135*w&&dw>=.15*w&&dh>.62*dw)count=3;
  else if(dw>1.65*dh&&dw>.15*w&&count)count=Math.sign(count)*2;
 }
 const holes=ar?0:components(bin,w,0,Math.max(4,body.w*body.h*.012)).filter(h=>h.a&&h.b&&h.c<w-1&&h.d<w-1).length;
 return {f:normalized(body,w),ratio:body.w/body.h,count,holes};
}
const banks={};
function install(lang,im){
 const letters=lang==='ar'?AR:EN,bank=[];
 for(let y=0;y<im.h;y+=48)for(let i=0;i<letters.length;i++){
  const chip=crop(im,i*48,y,48);
  const t=describe(chip,lang==='ar');t.i=i;bank.push(t);
  // Thin openings can close when a distant letter is sampled.
  if(lang==='en' && 'CGOQ'.includes(letters[i])){
   for(const size of [15,19,23]){
    const low=resize(resize(chip,size,size),48,48);
    const v=describe(low,false);v.i=i;bank.push(v);
   }
  }
 }
 banks[lang]=bank;
}
function dot(f,g){
 let s=0;
 for(let i=0;i<256;i+=4)s+=f[i]*g[i]+f[i+1]*g[i+1]+f[i+2]*g[i+2]+f[i+3]*g[i+3];
 return s;
}
function match(cell,lang){
 const ar=lang==='ar',abc=ar?AR:EN,v=describe(cell,ar),s=new Float32Array(abc.length).fill(-1);
 if(!v.blank)for(let ref of banks[lang]){
  const n=dot(v.f,ref.f)-.085*Math.min(1.5,Math.abs(Math.log(v.ratio/ref.ratio)))-(v.holes===ref.holes?0:.035);
  if(n>s[ref.i])s[ref.i]=n;
 }
 if(ar){
  const kaf=AR.indexOf('ك');if(s[kaf]>.78&&s[kaf]===Math.max(...s))v.count=0;
  for(const family of ['بتثني','جحخ','دذ','رز','سش','صض','طظ','عغ','فق']){
   let top=-1;for(let ch of family)top=Math.max(top,s[AR.indexOf(ch)]);
   for(let ch of family){const j=AR.indexOf(ch);s[j]=.72*s[j]+.28*top}
  }
  for(let j=0;j<28;j++){
   const expect=dots[abc[j]]||0;
   if(expect!==v.count)s[j]-=expect*v.count>0?.11:.32;
  }
 }
 return {s,count:v.count};
}
function rank(v,lang){
 let abc=lang==='ar'?AR:EN;
 const top=Array.from(v.s,(score,i)=>({ch:abc[i],score})).sort((a,b)=>b.score-a.score).slice(0,3);
 return {ch:top[0].score>.34?top[0].ch:'?',score:top[0].score,top,dots:v.count};
}
function read(im,g,lang,k){
 let q=turn(g.q,k),H=fit(unit,q),rows=k%2?g.cols:g.rows,cols=k%2?g.rows:g.cols;
 const step=44,m=lang==='ar'?3:4,patch=warp(im,H,cols*step,rows*step);
 let votes=[];
 for(let r=0;r<rows;r++)for(let c=0;c<cols;c++)
  votes.push(match(crop(patch,c*step+m,r*step+m,step-2*m),lang));
 return {q,rows,cols,H,votes};
}
function straight(cells,rows,cols,words,tolerant=true){
 const out=[];
 for(const word of words){
  const paths=[],maybe=[],seen=new Set();
  for(let r=0;r<rows;r++)for(let c=0;c<cols;c++)
   for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++){
    if(!i&&!j)continue;
    let x=c+(word.length-1)*j,y=r+(word.length-1)*i;
    if(x<0||y<0||x>=cols||y>=rows)continue;
    const path=[];let errors=0,cost=0;
    for(let k=0;k<word.length;k++){
     const n=(r+k*i)*cols+c+k*j,v=cells[n];
     if(word[k]!==v.ch){
      if(!tolerant||errors>=Math.min(2,Math.floor(word.length/4))||v.score<.49||v.score>.93)break;
      const alt=v.top.find(a=>a.ch===word[k]);
      if(!alt||alt.score<.49||v.score-alt.score>.085)break;
      cost+=v.score-alt.score;errors++;
     }
     path.push(n);
    }
    if(path.length!==word.length||cost>.105)continue;
    const key=[Math.min(path[0],path[path.length-1]),Math.max(path[0],path[path.length-1])].join('/');
    if(seen.has(key))continue;seen.add(key);
    if(!errors)paths.push(path);else maybe.push({path,cost});
   }
  maybe.sort((a,b)=>a.cost-b.cost);
  const unsure=!paths.length&&maybe.length&&(maybe.length===1||maybe[1].cost-maybe[0].cost>.025);
  if(unsure)paths.push(maybe[0].path);
  out.push({word,paths,uncertain:!!unsure});
 }
 return out;
}
function freePaths(cells,rows,cols,words){
 const root=Object.create(null),out=words.map(word=>({word,paths:[],uncertain:false}));
 for(let item of out){let node=root;for(let ch of item.word)node=node[ch]||(node[ch]=Object.create(null));node.result=item}
 const used=new Uint8Array(cells.length),path=[];
 let visits=0;
 function step(n,tree){
  const node=tree[cells[n].ch];if(!node||used[n])return;
  if(++visits>450000)throw Error('Too many paths. Shorten the word list or use Straight mode.');
  used[n]=1;path.push(n);
  if(node.result)node.result.paths.push(path.slice());
  let x=n%cols,y=n/cols|0;
  for(let r=Math.max(0,y-1);r<=Math.min(rows-1,y+1);r++)
   for(let c=Math.max(0,x-1);c<=Math.min(cols-1,x+1);c++)step(r*cols+c,node);
  path.pop();used[n]=0;
 }
 for(let i=0;i<cells.length;i++)step(i,root);
 return out;
}
function solve(im,config,grid=detect(im),history=[]){
 if(!grid)return null;
 let reads=[],best=null;
 for(let k=0;k<4;k++){
  const data=read(im,grid,config.lang,k);reads.push(data.votes);
  const cells=data.votes.map((v,i)=>{
   let s=v.s.slice();
   for(let prev of history)for(let j=0;j<s.length;j++)s[j]+=prev[k][i].s[j];
   for(let j=0;j<s.length;j++)s[j]/=history.length+1;
   return rank({s,count:v.count},config.lang);
  });
  const results=config.free?freePaths(cells,data.rows,data.cols,config.words):straight(cells,data.rows,data.cols,config.words,config.tolerant);
  let score=cells.reduce((a,v)=>a+v.score,0)/cells.length;
  for(let hit of results)if(hit.paths.length)score+=hit.uncertain?1:20;
  if(!best||score>best.score)best={rows:data.rows,cols:data.cols,H:data.H,q:data.q,cells,results,
   score,rotation:k,method:grid.method||'framed',detectionScore:grid.score};
 }
 history.push(reads);
 return best;
}
const api={otsu,unit,turn,EN,AR,project,fit,dist,ransac,sample,warp,resize,threshold,morph,components,detect,inspect,install,describe,match,solve,straight,freePaths,rank,crop,dot,normalized};
root.Lens=api;if(typeof module!=='undefined')module.exports=api;
})(globalThis);
