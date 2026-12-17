/* Classical image processing in the WebView, independent of platform and storage. */
(function(root){
'use strict';
const EN='ABCDEFGHIJKLMNOPQRSTUVWXYZ', AR='ابتثجحخدذرزسشصضطظعغفقكلمنهوي';
const dots={'ب':-1,'ت':2,'ث':3,'ج':-1,'خ':1,'ذ':1,'ز':1,'ش':3,'ض':1,'ظ':1,'غ':1,'ف':1,'ق':2,'ن':1,'ي':-2};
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
function period(profile){
 let best={score:-1};
 for(let i=8;i<=16;i++){
  let s=0,sum=0;
  for(let j=0;j<profile.length;j++){
   sum+=profile[j];s-=profile[j]*Math.cos(2*Math.PI*(j+.5)*i/profile.length)
  }
  s/=sum||1;
  if(s>best.score)best={score:s,n:i};
 }
 return best;
}
function inspect(im,q){
 const H=fit(unit,q);if(!H)return null;
 const N=288,patch=warp(im,H,N),bin=threshold(patch,10,14),xs=new Int32Array(N),ys=new Int32Array(N);
 for(let i=0;i<bin.length;i++){
  const x=i%N,y=i/N|0;
  if(x>6&&y>6&&x<N-7&&y<N-7&&bin[i]){xs[x]++;ys[y]++}
 }
 for(const v of [xs,ys])for(let i=0;i<N;i++)if(v[i]>.7*N)v[i]=0;
 const X=period(xs),Y=period(ys);
 if(Math.min(X.score,Y.score)<.13)return null;
 const counts=new Uint16Array(X.n*Y.n);
 for(let i=0;i<bin.length;i++){
  const x=i%N,y=i/N|0;
  if(xs[x]&&ys[y]&&bin[i])counts[(y*Y.n/N|0)*X.n+(x*X.n/N|0)]++;
 }
 let ratio=counts.filter(a=>a*counts.length/N/N>.018&&a*counts.length/N/N<.55).length/counts.length;
 if(ratio<.75)return null;
 return {q,H,cols:X.n,rows:Y.n,score:X.score+Y.score+ratio};
}
function resize(im,w,h){
 let p=new Uint8Array(w*h);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++)p[y*w+x]=sample(im,(x+.5)*im.w/w-.5,(y+.5)*im.h/h-.5);
 return {w,h,p};
}
function detect(im){
 let scale=Math.min(1,660/Math.max(im.w,im.h));
 const small=scale<1?resize(im,Math.round(im.w*scale),Math.round(im.h*scale)):im;
 let {w,h}=small,mask=threshold(small,15,14),best=null;
 for(let foreground of [0,1]){
  const list=components(mask,w,foreground,Math.max(240,w*h*.001),true);
  for(let region of list.slice(0,12)){
   let q=quad(region.edge);if(!q)continue;
   q=q.map(([x,y])=>[(x+.5)*im.w/w-.5,(y+.5)*im.h/h-.5]);
   let lengths=q.map((p,i)=>dist(p,q[(i+1)%4]));
   if(Math.min(...lengths)<90||Math.max(...lengths)>3.2*Math.min(...lengths))continue;
   let grid=inspect(im,q);
   if(grid&&(!best||grid.score>best.score))best=grid;
  }
 }
 return best;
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
  if(!best||score>best.score)best={rows:data.rows,cols:data.cols,H:data.H,q:data.q,cells,results,score,rotation:k};
 }
 history.push(reads);
 return best;
}
const api={otsu,unit,turn,EN,AR,project,fit,dist,ransac,sample,warp,resize,threshold,morph,components,detect,inspect,install,describe,match,solve,straight,freePaths,rank,crop,dot,normalized};
root.Lens=api;if(typeof module!=='undefined')module.exports=api;
})(globalThis);
