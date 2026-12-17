/* The lab runs the actual scanner primitives on the selected frame. */
(function(root){
const L=root.Lens;
function filter(im,type){
 const {w,h,p}=im,q=p.slice(),k=[1,2,1],a=new Array(9);
 for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){
  const i=y*w+x;let total=0,s=0;
  if(type==='blur'){for(let j=-4;j<=4;j++)s+=p[y*w+Math.min(w-1,Math.max(0,x+j))];q[i]=s/9;continue}
  for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
   const val=p[i+w*dy+dx];
   if(type==='median')a[3*dy+dx+4]=val;
   else{
    let weight=k[dx+1]*k[dy+1];
    if(type==='bilateral')weight*=Math.exp(-((val-p[i])**2)/3200);
    s+=weight*val;total+=weight;
   }
  }
  q[i]=type==='median'?a.sort((x,y)=>x-y)[4]:s/total;
 }
 return {p:q,w,h};
}
function lab(source,res,mode,canvas){
 const start=performance.now();
 const im=L.warp(source,res.H,res.cols*28,res.rows*28);
 const {w,h}=im;
 let data=im.p,bin=L.threshold(im,10,12),color=false,count=null,psnr=null;
 if(['gaussian','median','bilateral','blur'].includes(mode)){
  data=filter(im,mode).p;
  let error=0;for(let i=0;i<data.length;i++)error+=(im.p[i]-data[i])**2;
  psnr=10*Math.log10(65025*data.length/Math.max(.01,error));
 }else if(mode!=='warp'&&mode!=='ncc'){
  if(mode==='otsu'){let t=L.otsu(im.p);bin=im.p.map(v=>v<=t?1:0)}
  if(mode==='erode'||mode==='open')bin=L.morph(bin,w,false);
  if(mode==='dilate'||mode==='close')bin=L.morph(bin,w,true);
  if(mode==='open')bin=L.morph(bin,w,true);
  if(mode==='close')bin=L.morph(bin,w,false);
  data=bin.map(v=>v?17:250);
  if(mode==='components'){
   color=true;
   const groups=L.components(bin,w);count=groups.length;data=new Int32Array(w*h);
   groups.forEach((g,i)=>{for(let p of g.pixels)data[p]=i+1});
  }
 }
 canvas.width=w;canvas.height=h;
 const ctx=canvas.getContext('2d'),buf=ctx.createImageData(w,h);
 for(let j=0;j<w*h;j++){
  const v=data[j],i=4*j;
  if(color){
   buf.data[i]=v?60+137*v%195:21;buf.data[i+1]=v?75+49*v%180:22;buf.data[i+2]=v?80+79*v%175:28;
  }else buf.data[i]=buf.data[i+1]=buf.data[i+2]=v;
  buf.data[i+3]=255;
 }
 ctx.putImageData(buf,0,0);
 if(mode==='ncc'){
  ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 11px sans-serif';
  res.cells.forEach((v,i)=>{
   let x=(i%res.cols)*28,y=(i/res.cols|0)*28;
   ctx.fillStyle=v.score>.85?'#95ec6277':'#ff793773';ctx.fillRect(x+1,y+1,26,26);
   ctx.fillStyle='#11151c';ctx.fillRect(x+3,y+8,22,13);
   ctx.fillStyle='white';ctx.fillText(Math.round(100*v.score),x+14,y+15);
  });
 }
 return {ms:performance.now()-start,count,psnr};
}
L.lab=lab;
})(globalThis);
