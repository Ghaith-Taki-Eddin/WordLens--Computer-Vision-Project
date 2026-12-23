/* Standalone application smoke test, using a small in-memory DOM and media doubles.
 * No browser, camera hardware or physical device is required by this test. */
const fs=require('node:fs'),vm=require('node:vm'),sharp=require('sharp'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/../build/assets/WordLens.html','utf8');
const els={},raf=new Map();let ticket=0;
class Element{
 constructor(){this.children=[];this.style={setProperty(){}};this.classList={toggle(){},contains(){return false},remove(){}};this.dataset={};this.hidden=false;this.width=0;this.height=0;this.innerHTML=''}
 append(...a){this.children.push(...a)}
 replaceChildren(){this.children=[]}
 addEventListener(){}
 querySelector(){return null}
 getContext(){return this.ctx||=new Context()}
 async play(){}
 pause(){}
}
class Context{
 drawImage(im){this.data=im.pixels}
 getImageData(){return {data:this.data}}
 createImageData(w,h){return {data:new Uint8ClampedArray(4*w*h)}}
 putImageData(){} beginPath(){} moveTo(){} lineTo(){} setLineDash(){} stroke(){} save(){} restore(){} fillRect(){} fillText(){} closePath(){} clip(){} rect(){}
}
class Asset extends Element{
 set src(url){assert(url.startsWith('data:image/'));sharp(Buffer.from(url.split(',')[1],'base64')).ensureAlpha().raw().toBuffer({resolveWithObject:true}).then(({data,info})=>{this.pixels=data;this.width=info.width;this.height=info.height;this.onload()})}
}
for(const m of html.matchAll(/\bid="([^"]+)"/g))els[m[1]]=new Element();
const doc={body:new Element(),documentElement:{},getElementById:id=>els[id],createElement:()=>new Element(),
 querySelectorAll:()=>[],querySelector:()=>new Element(),createTextNode:t=>t,addEventListener(){}};
const track={stop(){},getCapabilities:()=>({})},stream={getTracks:()=>[track],getVideoTracks:()=>[track]};
const context={console,document:doc,navigator:{mediaDevices:{getUserMedia:async opts=>{assert.equal(opts.audio,false);return stream}}},
 Image:Asset,performance,requestAnimationFrame:f=>{raf.set(++ticket,f);return ticket},cancelAnimationFrame:id=>raf.delete(id),setTimeout,clearTimeout,scrollTo(){},localStorage:{getItem(){},setItem(){}}};
context.window=context;vm.createContext(context);
const call=code=>vm.runInContext(code,context);
for(const script of html.matchAll(/<script>([\s\S]*?)<\/script>/g))call(script[1]);
(async()=>{
 for(let i=0;i<60&&!call('res');i++)await new Promise(r=>setTimeout(r,60));
 assert.equal(els.count.textContent,'8 / 9');
 assert.equal(els.gallery.children.length,4);
 els.locale.onclick();assert.equal(doc.documentElement.dir,'rtl');
 await call('useSample(2)');assert.equal(els.count.textContent,'10 / 10');
 await call('useSample(3)');assert.equal(els.count.textContent,'10 / 10');
 els.cycle.onclick();assert.equal(call('alt'),1);
 call("navigate('lab')");
 for(const btn of els.labFilters.children)btn.onclick();
 assert.equal(els.labFilters.children.length,13);
 els.inspect.onclick();assert.equal(els.sheetBody.children.length,257);
 call('closeSheet()');await call('useSample(1)');
 Object.assign(els.video,{videoWidth:call('im.w'),videoHeight:call('im.h'),pixels:call('baseImage.pixels'),readyState:4});
 await call('start()');
 for(let i=0;i<6;i++)for(let [n,f] of [...raf]){raf.delete(n);f()}
 assert.equal(call('tracker.state'),'TRACK');assert.equal(els.count.textContent,'8 / 9');
 els.debug.onclick();
 assert.equal(els.debugInfo.hidden,false);
 assert.match(els.debugInfo.textContent,/WordLens 1\.1\.0 · TRACK/);
 assert.match(els.debugInfo.textContent,/Grid 10 × 10 · framed/);
 assert.equal(call('diagnostics()').dimensions.rows,10);
 els.debug.onclick();assert.equal(els.debugInfo.hidden,true);
 await els.camera.onclick();assert(call('paused'));els.stop.onclick();assert.equal(call('stream'),null);
 console.log('Offline payload passed startup, RTL, switching puzzles, path cycling, 13 lab modes, letter inspector, simulated media, pause and close.');
})().catch(err=>{console.error(err);process.exitCode=1});
