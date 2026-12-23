'use strict';
const APP_VERSION='1.1.0';
const $=id=>document.getElementById(id),L=Lens,screenEl=$('screen'),ctx=screenEl.getContext('2d'),
video=$('video'),frame=document.createElement('canvas'),fc=frame.getContext('2d',{willReadFrequently:true});
const icon=id=>'<svg class="ic" aria-hidden="true"><use href="#ic-'+id+'"/></svg>';
document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));
const palette=['#ff706c','#56acff','#43df9e','#ffb751','#bd92ff','#2dd4bf','#ff77b7','#f2d643','#9dafff','#aada62'];
const english='CAMERA PIXEL KERNEL FILTER CORNER VISION MATRIX EDGE ROBOT'.split(' ');
const presets=[
 ['desk','Field notes','على المكتب','12 × 12','en',false,english],
 ['classic','Classic','الكلاسيكية','10 × 10','en',false,english],
 ['arabic','Arabic letters','الحروف العربية','10 × 10','ar',false,'كتاب قلم مدرس شمس ورق علم صوت ضباب بحر جبل'.split(' ')],
 ['bend','Around corners','المسارات المتعرجة','16 × 16','en',true,english.concat('LIGHT')]
];
const names={scan:['Scan','المسح'],samples:['Puzzles','الألغاز'],lab:['Vision lab','مختبر الرؤية'],
puzzles:['Puzzle collection','مجموعة الألغاز'],choose:['Try a board with its own word list and search mode.','اختر شبكة لتجربة كلماتها ونمط البحث المناسب لها.'],
labInfo:['Explore each step on your last recognized puzzle.','استكشف المراحل على آخر شبكة قرأها التطبيق.'],
en:['English','إنجليزي'],ar:['Arabic','عربي'],straight:['Straight','مستقيم'],free:['Free path','متعرج'],
photo:['Photo','صورة'],sample:['Sample','مثال'],start:['Start camera','تشغيل الكاميرا'],resume:['Resume','متابعة'],pause:['Freeze','تجميد'],
words:['Words','الكلمات'],edit:['Edit list','تعديل القائمة'],apply:['Apply & solve','تطبيق وحل'],file:['Import .txt','استيراد ملف نصي'],
list:['Enter one word per line, or separate words with spaces.','اكتب كلمة في كل سطر أو افصل الكلمات بمسافة.'],
noGrid:['Keep the full black border in view','أظهر الإطار الأسود بالكامل'],readError:['No grid found. Try a brighter, sharper photo.','لم أجد شبكة. جرّب صورة أوضح وبإضاءة أفضل.'],
language:['Puzzle language','لغة الحروف'],mode:['Search mode','طريقة البحث'],save:['Save results','حفظ النتائج'],again:['Scan again','إعادة المسح'],
SEARCH:['Searching','بحث'],LOCK:['Hold still','ثبّت الهاتف'],READ:['Reading','قراءة'],TRACK:['Live','مباشر'],LOST:['Reacquiring','إعادة البحث'],
frozen:['Frozen','مجمّد'],help:['How to scan','طريقة المسح'],next:['Next paths','المسارات التالية'],inspect:['Inspect letter candidates','عرض الحروف المرشحة'],
invalid:['Use 1–30 words in the selected alphabet, up to 24 letters each.','استخدم من كلمة إلى 30 كلمة من الأبجدية المحددة، حتى 24 حرفاً للكلمة.'],
error:['Could not open this file.','تعذّر فتح هذا الملف.'],cameraError:['Camera unavailable. Check camera permission, or choose a photo.','الكاميرا غير متاحة. تحقق من الإذن أو اختر صورة.']};
let rtl=false;
try{rtl=localStorage.getItem('rtl')==='yes'}catch(e){}
const tr=key=>names[key][rtl?1:0],bi=(en,ar)=>rtl?ar:en;
let tab='scan',source='sample',sampleId=0,config={lang:'en',free:false,words:english,tolerant:true};
let im=null,res=null,focus=-1,alt=0,stream=null,paused=false,front=false,fps=0,last=0,
 tracker=new L.Tracker(),token=0,timer,frameId,debug=false,mode='warp',baseImage=null,
 grayBuffer=null,lastVideoTime=-1,stillDetectionMs=0,stillRecognitionMs=0;
const saved={en:english,ar:presets[2][6]};
function busy(on){$('busy').hidden=!on}
function toast(s){clearTimeout(timer);$('toast').hidden=false;$('toast').textContent=s;timer=setTimeout(()=>$('toast').hidden=true,3600)}
function image(url){return new Promise((ok,no)=>{const a=new Image();a.onload=()=>ok(a);a.onerror=no;a.src=url})}
function luminance(c,w,h){
 const rgba=c.getImageData(0,0,w,h).data;
 if(!grayBuffer||grayBuffer.length!==w*h)grayBuffer=new Uint8Array(w*h);
 const p=grayBuffer;
 for(let i=0;i<p.length;i++)p[i]=(77*rgba[4*i]+150*rgba[4*i+1]+29*rgba[4*i+2])>>8;
 return {p,w,h};
}
async function loadBank(lang){
 let a=await image(lang+'.png'),c=document.createElement('canvas');c.width=a.width;c.height=a.height;
 const g=c.getContext('2d');g.drawImage(a,0,0);L.install(lang,luminance(g,a.width,a.height));
}
function button(label,fn,cls='option'){
 const b=document.createElement('button');b.className=cls;b.innerHTML=label;b.onclick=fn;return b;
}
function sheet(title){
 $('sheetTitle').textContent=title;$('sheetBody').replaceChildren();$('veil').hidden=false;
 document.body.style.overflow='hidden';$('sheet').scrollTop=0;return $('sheetBody');
}
function closeSheet(){$('veil').hidden=true;document.body.style.overflow=''}
$('dismiss').onclick=closeSheet;
$('veil').onclick=e=>{if(e.target===$('veil'))closeSheet()};
function help(){
 sheet(tr('help')).innerHTML=bi(
 '<strong>1 · Choose the words</strong><p>Set the puzzle language, then tap Edit list. Enter the words you want to find or import a UTF-8 text file.</p><strong>2 · Frame the whole puzzle</strong><p>Point the camera at a 5–20 row and column grid, including rectangular layouts. Printed borders are optional. Use isolated Arabic letters or uppercase English, then hold steady for three reads.</p><strong>3 · Explore the matches</strong><p>Tap a word to isolate its path. A hollow dot means absent. A question mark marks a tentative match. In Free path, use Next paths for alternatives.</p><p>Images stay on your device. Save the overlay or export the full JSON with the download icon. Vision lab freezes the live image.</p>',
 '<strong>١ · اختر الكلمات</strong><p>حدّد لغة الحروف ثم عدّل القائمة أو استورد ملفاً نصياً بترميز UTF-8.</p><strong>٢ · أظهر الشبكة كاملة</strong><p>وجّه الكاميرا نحو شبكة من 5 إلى 20 صفاً وعموداً، مربعة أو مستطيلة. يمكن أن تكون بإطار أو بلا إطار. استخدم حروفاً عربية منفصلة أو إنجليزية كبيرة، وثبّت الهاتف حتى تتم ثلاث قراءات.</p><strong>٣ · استكشف النتائج</strong><p>اضغط على كلمة لإبراز مسارها. الدائرة الفارغة تعني أنها غائبة وعلامة الاستفهام تعني نتيجة محتملة. في النمط المتعرج يمكنك عرض المسارات البديلة.</p><p>تبقى الصور على جهازك. يتيح زر التنزيل حفظ الصورة أو تصدير البيانات، ويجمّد المختبر صورة الكاميرا.</p>');
}
$('help').onclick=help;
function updateLabels(){
 document.documentElement.lang=rtl?'ar':'en';document.documentElement.dir=rtl?'rtl':'ltr';
 $('locale').textContent=rtl?'EN':'عربي';
 document.querySelectorAll('[data-i]').forEach(e=>e.textContent=tr(e.dataset.i));
 document.querySelectorAll('[data-tab]').forEach((el,i)=>{
  el.innerHTML='<span>'+icon(['scan','grid','lab'][i])+'</span>'+tr(el.dataset.tab);
  el.onclick=()=>navigate(el.dataset.tab);
 });
 $('language').innerHTML=icon('globe')+tr(config.lang)+icon('down');
 $('mode').innerHTML=icon(config.free?'bend':'straight')+tr(config.free?'free':'straight')+icon('down');
 $('wordsTitle').textContent=tr('words');
 $('edit').innerHTML=icon('edit')+tr('edit');$('inspect').innerHTML=icon('grid')+tr('inspect');
 $('cycle').innerHTML=tr('next')+icon('next');
 $('gallery').replaceChildren();
 presets.forEach((v,i)=>{
  const card=button('<img alt="" src="'+v[0]+'.webp"><strong>'+v[rtl?2:1]+'</strong><small>'+v[3]+' · '+tr(v[5]?'free':'straight')+'</small>',()=>useSample(i),'card');
  $('gallery').append(card);
 });
 controls();chips();
}
$('locale').onclick=()=>{rtl=!rtl;try{localStorage.setItem('rtl',rtl?'yes':'no')}catch(e){}updateLabels();if(tab==='lab')showLab()};
function controls(){
 let live=!!stream;
 $('stage').classList.toggle('cameraFeed',live);
 $('stage').classList.toggle('vertical',live&&im&&im.h>im.w*1.1);
 $('stage').classList.toggle('plainBoard',!live&&source==='sample'&&sampleId!==0);
 $('camera').innerHTML=icon(!live?'camera':paused?'play':'pause')+tr(!live?'start':paused?'resume':'pause');
 $('stop').hidden=!live;$('photo').hidden=live;document.querySelector('.rail').hidden=!live||paused;
 $('stage').classList.toggle('live',live&&!paused);
 $('stage').classList.toggle('locked',!!res);
 $('source').textContent=tr(live?(paused?'frozen':tracker.state):source);
 $('size').textContent=res?res.rows+' × '+res.cols+(live&&!paused&&fps?' · '+Math.round(fps)+' fps':''):live&&fps?Math.round(fps)+' fps':'';
 $('download').disabled=!res;
 $('hint').hidden=!!res||!im;
 $('hint').textContent=live&&!paused?(tracker.state==='SEARCH'||tracker.state==='LOST'?tr('noGrid'):tr(tracker.state)):tr('readError');
 updateDebug();
}
function diagnostics(){
 const cells=res?.cells||[],scores=cells.map(v=>v.score).filter(Number.isFinite);
 const found=res?.results.filter(v=>v.paths.length).length||0;
 const uncertain=res?.results.filter(v=>v.uncertain).length||0;
 const grid=stream?tracker.grid:res;
 return {
  version:APP_VERSION,state:stream?tracker.state:(res?'TRACK':'SEARCH'),
  dimensions:grid?{rows:grid.rows,cols:grid.cols}:null,
  detectionMethod:grid?.method||null,
  cameraResolution:stream&&video.videoWidth?{width:video.videoWidth,height:video.videoHeight}:null,
  frameResolution:im?{width:im.w,height:im.h}:null,
  processingFps:stream?fps:null,
  detectionMs:stream?tracker.detectionMs:stillDetectionMs,
  recognitionMs:stream?tracker.recognitionMs:stillRecognitionMs,
  trackingMs:stream?tracker.trackingMs:null,
  recognizedCharacters:cells.filter(v=>v.ch&&v.ch!=='?').length,
  foundWords:found,uncertainWords:uncertain,
  similarity:scores.length?{mean:scores.reduce((a,b)=>a+b,0)/scores.length,min:Math.min(...scores),max:Math.max(...scores)}:null
 };
}
function updateDebug(){
 const panel=$('debugInfo');
 if(!panel)return;
 panel.hidden=!debug;
 if(!debug)return;
 const d=diagnostics(),dims=d.dimensions?`${d.dimensions.rows} × ${d.dimensions.cols}`:'—';
 const resolution=d.cameraResolution?`${d.cameraResolution.width} × ${d.cameraResolution.height}`:
  d.frameResolution?`${d.frameResolution.width} × ${d.frameResolution.height}`:'—';
 const similarity=d.similarity?`${d.similarity.mean.toFixed(3)} (min ${d.similarity.min.toFixed(3)}, max ${d.similarity.max.toFixed(3)})`:'—';
 panel.textContent=[
  `WordLens ${d.version} · ${d.state}`,
  `Grid ${dims} · ${d.detectionMethod||'—'}`,
  `Camera ${resolution} · ${d.processingFps?d.processingFps.toFixed(1):'—'} FPS`,
  `Detect ${(d.detectionMs||0).toFixed(1)} ms · Read ${(d.recognitionMs||0).toFixed(1)} ms · Track ${(d.trackingMs||0).toFixed(1)} ms`,
  `Characters ${d.recognizedCharacters} · Words ${d.foundWords} · Uncertain ${d.uncertainWords}`,
  `Similarity ${similarity}`
 ].join('\n');
}
function chips(){
 const found=res?res.results.filter(h=>h.paths.length).length:0;
 $('count').textContent=found+' / '+config.words.length;
 const items=$('chips');items.replaceChildren();
 config.words.forEach((word,i)=>{
  const hit=res?.results[i],present=!!hit?.paths.length;
  const btn=button('',()=>{
   if(!present){toast(res?bi('No match for ','لم أجد ')+word:tr('noGrid'));return}
   focus=focus===i?-1:i;chips();draw();
  },'chip'+(present?'':' missing')+(focus===i?' active':''));
  btn.lang=config.lang;btn.style.setProperty('--c',palette[i%10]);
  btn.append(document.createElement('i'),document.createTextNode(word+(hit?.uncertain?' ?':'')+
    (config.free&&hit?.paths.length>1?' '+(alt%hit.paths.length+1)+'/'+hit.paths.length:'')));
  items.append(btn);
 });
 $('cycle').hidden=!config.free||!res?.results.some(h=>h.paths.length>1);
 const info=$('focusRow');info.hidden=true;
 if(focus>=0&&res?.results[focus]?.paths.length){
  let h=res.results[focus],path=h.paths[alt%h.paths.length];
  const pos=n=>'('+(1+Math.floor(n/res.cols))+', '+(n%res.cols+1)+')';
  info.hidden=false;info.innerHTML='<span dir="ltr">'+pos(path[0])+' → '+pos(path[path.length-1])+'</span>';
  info.append(button(bi('Show all','عرض الكل'),()=>{focus=-1;chips();draw()},'action'));
 }
}
$('cycle').onclick=()=>{alt++;chips();draw()};
function readFrame(element,w,h,maxEdge=1120){
 const s=Math.min(1,maxEdge/Math.max(w,h)),x=Math.round(w*s),y=Math.round(h*s);
 if(frame.width!==x||frame.height!==y){frame.width=screenEl.width=x;frame.height=screenEl.height=y}
 fc.drawImage(element,0,0,x,y);im=luminance(fc,x,y);
}
function draw(){
 if(!im)return;
 ctx.drawImage(frame,0,0);
 if(stream&&debug&&tracker.grid){
  ctx.save();ctx.strokeStyle='#c6ff70';ctx.lineWidth=3;
  const polygon=tracker.grid.q;
  ctx.beginPath();ctx.moveTo(...polygon[0]);for(const pt of polygon.slice(1))ctx.lineTo(...pt);
  ctx.closePath();ctx.stroke();ctx.fillStyle='#ff5a96';
  for(let [x,y] of tracker.points)ctx.fillRect(x-3,y-3,6,6);
  ctx.restore();
 }
 if(!res)return;
 const {H,cols,rows,results,q}=res,pt=n=>L.project(H,(n%cols+.5)/cols,((n/cols|0)+.5)/rows);
 const pitch=(L.dist(q[0],q[1])/cols+L.dist(q[0],q[3])/rows)/2;
 ctx.save();ctx.lineJoin='round';ctx.lineCap='round';
 if(stream&&tracker.covered.size){
  ctx.beginPath();ctx.rect(0,0,im.w,im.h);
  for(let n of tracker.covered){
   let x=n%cols,y=n/cols|0;ctx.moveTo(...L.project(H,x/cols,y/rows));
   for(let [i,j] of [[1,0],[1,1],[0,1]])ctx.lineTo(...L.project(H,(x+i)/cols,(y+j)/rows));
   ctx.closePath();
  }
  ctx.clip('evenodd');
 }
 results.forEach((hit,i)=>{
  if(!hit.paths.length)return;
  const paths=config.free?[hit.paths[alt%hit.paths.length]]:hit.paths;
  ctx.strokeStyle=ctx.fillStyle=palette[i%10];ctx.globalCompositeOperation='multiply';
  for(let path of paths){
   let pts=path.map(pt);ctx.globalAlpha=(focus>=0&&focus!==i)?.085:hit.uncertain?.5:.84;
   ctx.lineWidth=pitch*(config.free?.5:.69);
   ctx.setLineDash(hit.uncertain?[pitch*.4,pitch*.45]:[]);
   ctx.beginPath();ctx.moveTo(...pts[0]);for(let p of pts.slice(1))ctx.lineTo(...p);
   if(pts.length===1)ctx.lineTo(pts[0][0]+.1,pts[0][1]);
   ctx.stroke();ctx.setLineDash([]);
   if(config.free&&pts.length>1){
    const [x,y]=pts[pts.length-1],[u,v]=pts[pts.length-2],ang=Math.atan2(y-v,x-u);
    ctx.lineWidth=pitch*.13;ctx.beginPath();
    for(let d of [-.7,.7]){ctx.moveTo(x,y);ctx.lineTo(x-pitch*.46*Math.cos(ang+d),y-pitch*.46*Math.sin(ang+d))}
    ctx.stroke();
   }
  }
 });
 ctx.restore();
 updateDebug();
}
function processStill(){
 if(!im)return;
 focus=-1;alt=0;res=null;
 try{
  let start=performance.now(),grid=L.detect(im);stillDetectionMs=performance.now()-start;
  start=performance.now();res=grid?L.solve(im,config,grid):null;stillRecognitionMs=performance.now()-start;
 }catch(e){toast(e.message)}
 controls();draw();chips();busy(false);
}
function configure(){
 focus=-1;alt=0;res=null;tracker.reset();updateLabels();
 if(stream&&!paused){draw();return}
 busy(true);requestAnimationFrame(()=>setTimeout(processStill,15));
}
async function useSample(index){
 closeSheet();stop(false);navigate('scan');sampleId=index;busy(true);
 const preset=presets[index],n=++token;
 config={lang:preset[4],free:preset[5],words:preset[6].slice(),tolerant:true};
 saved[config.lang]=config.words;source='sample';updateLabels();
 try{const img=await image(preset[0]+'.webp');if(token!==n)return;
  baseImage=img;readFrame(img,img.width,img.height);processStill();
 }catch(e){busy(false);toast(tr('error'))}
}
function selectSetting(key){
 const box=sheet(tr(key));
 const isLang=key==='language',choices=isLang?['en','ar']:['straight','free'];
 choices.forEach((s,i)=>{
  const active=isLang?config.lang===s:config.free===!!i;
  box.append(button(icon(isLang?'globe':i?'bend':'straight')+tr(s)+(active?icon('check'):''),
   ()=>{if(isLang){config.lang=s;config.words=saved[s]}else config.free=!!i;closeSheet();configure()},
   'option'+(active?' selected':'')));
 });
 if(!isLang){
  const t=button('',()=>{config.tolerant=!config.tolerant;closeSheet();configure()});
  t.innerHTML=icon(config.tolerant?'check':'list')+bi('Close matches in Straight mode','البدائل القريبة في النمط المستقيم')+' · '+(config.tolerant?bi('On','نعم'):bi('Off','لا'));box.append(t);
 }
}
$('language').onclick=()=>selectSetting('language');$('mode').onclick=()=>selectSetting('mode');
function edit(){
 const box=sheet(tr('edit'));
 box.innerHTML='<p>'+tr('list')+'</p><textarea id="input" rows="6" spellcheck="false" maxlength="1600" dir="'+(config.lang==='ar'?'rtl':'ltr')+'"></textarea>';
 const input=$('input');input.value=config.words.join('\n');
 box.append(button(icon('list')+tr('file'),()=>$('wordFile').click(),'secondary'));
 box.append(button(tr('apply'),()=>{
  let words=[...new Set(input.value.trim().toUpperCase().split(/[\s,،;]+/).filter(Boolean))];
  const abc=config.lang==='ar'?L.AR:L.EN;
  if(!words.length||words.length>30||words.some(w=>w.length>24||[...w].some(ch=>!abc.includes(ch)))){toast(tr('invalid'));return}
  saved[config.lang]=config.words=words;closeSheet();configure();
 },'main'));
}
$('edit').onclick=edit;
$('wordFile').onchange=async e=>{
 const f=e.target.files[0];e.target.value='';if(!f)return;
 try{if(f.size>8000)throw Error();$('input').value=await f.text()}catch(err){toast(tr('error'))}
};
$('photo').onclick=()=>$('imageFile').click();
$('imageFile').onchange=async e=>{
 const f=e.target.files[0];e.target.value='';if(!f)return;
 const url=URL.createObjectURL(f);busy(true);
 try{const img=await image(url);stop(false);baseImage=img;source='photo';readFrame(img,img.width,img.height,1500);processStill()}
 catch(e){toast(tr('error'));busy(false)}
 finally{URL.revokeObjectURL(url)}
};
function tick(){
 if(!stream||paused)return;
 if(video.readyState>=2&&video.videoWidth){
  const frameTime=Number(video.currentTime);
  if(!Number.isFinite(frameTime)||frameTime<=0||frameTime!==lastVideoTime){
   if(Number.isFinite(frameTime)&&frameTime>0)lastVideoTime=frameTime;
   const now=performance.now();
   if(last&&now>last)fps=fps?fps*.8+.2*1000/(now-last):1000/(now-last);last=now;
   readFrame(video,video.videoWidth,video.videoHeight,1024);
   const old=res,oldState=tracker.state;
   if(tracker.prev&&(tracker.prev[0].w!==im.w||tracker.prev[0].h!==im.h))tracker.reset();
   try{res=tracker.process(im,config)}catch(e){paused=true;video.pause();toast(e.message);controls();return}
   if(old!==res){focus=-1;alt=0;chips()}
   if(oldState!==tracker.state||old!==res||tracker.count%8===0)controls();
   draw();
  }
 }
 if(stream&&!paused)frameId=requestAnimationFrame(tick);
}
async function start(){
 stop(false);const turn=++token;busy(true);$('camera').disabled=true;
 try{
  if(!navigator.mediaDevices?.getUserMedia)throw Error();
  let s=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:front?'user':'environment'},width:{ideal:1280},height:{ideal:720}},audio:false});
  if(turn!==token||document.hidden){s.getTracks().forEach(t=>t.stop());return}
  stream=s;video.srcObject=s;await video.play();
  if(turn!==token)return;
  const track=stream.getVideoTracks()[0];
  $('torch').hidden=!track.getCapabilities?.().torch;$('torch').classList.remove('on');
  track.onended=()=>{if(stream===s){stop(true);toast(tr('cameraError'))}};
  paused=false;res=null;last=0;lastVideoTime=-1;fps=0;tracker.reset();controls();chips();tick();
 }catch(e){if(turn===token){stop(true);toast(tr('cameraError'))}}
 finally{busy(false);$('camera').disabled=false}
}
function stop(restore=true){
 token++;cancelAnimationFrame(frameId);
 if(stream){for(const t of stream.getTracks())t.stop();stream=null}
 video.srcObject=null;paused=false;tracker.reset();
 if(restore&&baseImage){readFrame(baseImage,baseImage.width,baseImage.height,1500);processStill()}
}
function freeze(){
 if(!stream||paused)return;
 paused=true;cancelAnimationFrame(frameId);video.pause();if(!res)processStill();controls();
}
$('camera').onclick=async()=>{
 if(!stream){await start();return}
 if(!paused){freeze();return}
 try{await video.play();paused=false;last=0;controls();tick()}catch(e){start()}
};
$('stop').onclick=()=>stop(true);
$('debug').onclick=()=>{debug=!debug;$('debug').classList.toggle('on',debug);draw()};
$('reset').onclick=()=>{tracker.reset();res=null;focus=-1;controls();chips();draw()};
$('switch').onclick=()=>{front=!front;start()};
$('torch').onclick=async()=>{
 try{let enabled=!$('torch').classList.contains('on');await stream.getVideoTracks()[0].applyConstraints({advanced:[{torch:enabled}]});$('torch').classList.toggle('on',enabled)}catch(e){toast(bi('Flashlight unavailable','الفلاش غير متاح'))}
};
function expand(){
 const active=document.body.classList.toggle('full');$('expand').innerHTML=icon(active?'min':'max');
}
$('expand').onclick=expand;
function navigate(page){
 if(page!=='scan'&&stream){freeze();if(video.srcObject)video.srcObject.getVideoTracks().forEach(t=>t.enabled=false)}
 if(page==='scan'&&stream)stream.getVideoTracks().forEach(t=>t.enabled=true);
 if(document.body.classList.contains('full'))expand();
 tab=page;for(let key of ['scan','samples','lab'])$(key).hidden=key!==page;
 document.querySelectorAll('[data-tab]').forEach(b=>b.classList.toggle('active',b.dataset.tab===page));
 if(page==='lab')showLab();
 window.scrollTo(0,0);
}
function saveData(filename,dataUrl){
 if(window.WordLensNative)WordLensNative.save(filename,dataUrl.split(',')[1]);
 else{const a=document.createElement('a');a.href=dataUrl;a.download=filename;a.click()}
 closeSheet();
}
$('download').onclick=()=>{
 freeze();const box=sheet(tr('save'));const stamp=Date.now();
 box.append(button(icon('photo')+bi('Highlighted image','صورة الحل'),()=>saveData('WordLens-'+stamp+'.png',screenEl.toDataURL('image/png'))));
 box.append(button(icon('photo')+bi('Unmarked frame','الصورة الأصلية'),()=>saveData('WordLens-'+stamp+'.png',frame.toDataURL('image/png'))));
 box.append(button(icon('list')+bi('Paths and letter scores · JSON','المسارات ودرجات الحروف · JSON'),()=>{
  const cells=res.cells.map((cell,i)=>{
   const r=Math.floor(i/res.cols),c=i%res.cols,neighbors=[];
   for(let y=Math.max(0,r-1);y<=Math.min(res.rows-1,r+1);y++)
    for(let x=Math.max(0,c-1);x<=Math.min(res.cols-1,c+1);x++)
     if(y!==r||x!==c)neighbors.push(y*res.cols+x);
   return {...cell,row:r,col:c,center:L.project(res.H,(c+.5)/res.cols,(r+.5)/res.rows),neighbors,covered:!!stream&&tracker.covered.has(i)};
  });
  const text=JSON.stringify({...config,...res,cells,diagnostics:diagnostics(),flowErrorPx:stream?tracker.error:null,
   coordinates:'row-major, zero based',imageWidth:im.w,imageHeight:im.h},null,2);
  saveData('WordLens-'+stamp+'.json','data:application/json;base64,'+btoa(unescape(encodeURIComponent(text))));
 }));
};
const filters=[
 ['warp','Perspective','المنظور','Normalized DLT maps the four corners to a rectangle. Inverse sampling blends four neighboring pixels.','يصحّح التحويل المنظوري الزوايا، ويجمع الاستيفاء الثنائي قيم أربع نقاط مجاورة.'],
 ['ncc','Letter scores','تطابق الحروف','Shape similarity × 100, adjusted for geometry and dots. Orange marks weaker matches.','درجة التشابه بعد تصحيح الشكل والنقاط مضروبة بمئة. البرتقالي للقراءات الأضعف.'],
 ['threshold','Adaptive','عتبة محلية','Each pixel is compared with its local neighborhood.','نقارن كل بكسل بمتوسط جواره.'],
 ['otsu','Otsu','أوتسو','One threshold separates ink from paper across the whole grid.','عتبة موحدة لفصل الحبر عن الورق.'],
 ['components','Components','المكوّنات','Connected ink regions get distinct colors. Detached dots count separately.','لكل جسم متصل لون خاص. النقاط المنفصلة تُحسب مستقلة.'],
 ['erode','Erode','تآكل','Shrink foreground strokes.','تقليص خطوط الحبر.'],
 ['dilate','Dilate','تمدّد','Expand foreground strokes.','توسيع خطوط الحبر.'],
 ['open','Open','فتح','Erosion then dilation removes small dots.','تآكل ثم تمدّد لإزالة البقع الصغيرة.'],
 ['close','Close','إغلاق','Dilation then erosion closes thin gaps.','تمدّد ثم تآكل لسد الفجوات.'],
 ['gaussian','Gaussian','غاوسي','Spatial smoothing with a 3 × 3 weighted kernel.','متوسط موزون على جوار 3 × 3.'],
 ['median','Median','وسيط','Replace each pixel with the neighborhood median.','استبدال كل بكسل بوسيط الجوار.'],
 ['bilateral','Bilateral','ثنائي الجانب','Smooth similar tones while preserving edges.','تنعيم الدرجات المتقاربة مع الحفاظ على الحواف.'],
 ['blur','Motion blur','تمويه الحركة','Simulate nine pixels of horizontal motion.','محاكاة حركة أفقية بمقدار تسعة بكسلات.']
];
function showLab(){
 for(let id of ['labPreview','labFilters','inspect','metrics'])$(id).hidden=!res;
 if(!res){$('labCaption').textContent=bi('Open a sample or scan a board first.','اختر مثالاً أو امسح شبكة أولاً.');return}
 let controls=$('labFilters');controls.replaceChildren();
 const select=()=>{
  const result=L.lab(im,res,mode,$('labCanvas'));
  $('labCaption').textContent=filters.find(v=>v[0]===mode)[rtl?4:3];
  const values=[[res.rows+'×'+res.cols,bi('Grid','الشبكة')],[result.ms.toFixed(1),bi('Time · ms','الزمن · ملث')],
   result.count!==null?[result.count,bi('Regions','المناطق')]:result.psnr?[result.psnr.toFixed(1),'PSNR · dB']:[res.cells.length,bi('Cells','الخلايا')]];
  $('metrics').innerHTML=values.map(([v,k])=>'<div><b>'+v+'</b><small>'+k+'</small></div>').join('');
  [...controls.children].forEach((b,i)=>b.classList.toggle('active',filters[i][0]===mode));
 };
 for(let f of filters)controls.append(button(f[rtl?2:1],()=>{mode=f[0];select()},''));
 select();
 controls.querySelector('.active')?.scrollIntoView({block:'nearest',inline:'nearest'});
}
$('inspect').onclick=()=>{
 const box=sheet(tr('inspect'));
 const note=document.createElement('p');note.textContent=bi('Lowest matches first. Row, column and three candidates per cell.','القراءات الأضعف أولاً. الصف والعمود وأفضل ثلاثة مرشحين.');box.append(note);
 const list=res.cells.map((v,i)=>({...v,i})).sort((a,b)=>a.score-b.score);
 for(let v of list){
  const el=document.createElement('div');el.dir='ltr';el.style.cssText='display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid #33343f;font-size:13px';
  const position=(Math.floor(v.i/res.cols)+1)+', '+(v.i%res.cols+1)+(config.lang==='ar'?' · '+Math.abs(v.dots)+(v.dots>0?'↑':v.dots<0?'↓':''):'');
  el.innerHTML='<b>'+position+'</b>'+v.top.map(t=>'<span>'+t.ch+' '+t.score.toFixed(2)+'</span>').join('');
  box.append(el);
 }
};
window.backAction=()=>{
 if(!$('veil').hidden)closeSheet();
 else if(document.body.classList.contains('full'))expand();
 else if(tab!=='scan')navigate('scan');
 else if(stream)stop(true);
 else return false;
 return true;
};
document.addEventListener('keydown',e=>{if(e.key==='Escape')backAction();if(e.key.toLowerCase()==='n'&&$('veil').hidden&&!$('cycle').hidden)$('cycle').click()});
window.sleepLens=()=>{if(stream)stop(true);else if($('camera').disabled){token++;busy(false);$('camera').disabled=false}};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&stream)sleepLens()});
async function boot(){
 busy(true);updateLabels();
 try{await Promise.all([loadBank('en'),loadBank('ar')]);await useSample(0)}
 catch(e){busy(false);toast(bi('Could not load the letter templates.','تعذّر تحميل قوالب الحروف.'))}
}
boot();
