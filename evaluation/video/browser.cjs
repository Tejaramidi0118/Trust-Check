const {chromium}=require('playwright-core'),http=require('http'),fs=require('fs'),path=require('path');
const dist=path.dirname(require.resolve('onnxruntime-web'));
const provider=process.argv[2]||'webgpu';
const files={'/model':'cache/frames.onnx','/local-ai':'../../../2.Video Testing/fakeasteriod.mp4','/local-real':'../../../2.Video Testing/realvideo.mp4','/real':'cache/real10.mp4','/mixed':'cache/fake10.mp4','/sora':'cache/Sora0.mp4','/veo':'cache/VEO30.mp4'};
const server=http.createServer((req,res)=>{
 res.setHeader('Cross-Origin-Opener-Policy','same-origin');res.setHeader('Cross-Origin-Embedder-Policy','require-corp');
 if(req.url==='/'){res.setHeader('Content-Type','text/html');return res.end('<html><script src="/ort.'+(provider==='webgpu'?'webgpu.':'')+'min.js"></script></html>')}
 const f=files[req.url]||(/^\/ort[\w.-]+\.(mjs|js|wasm)$/.test(req.url)?path.join(dist,req.url):null);
 if(!f||!fs.existsSync(f)){res.writeHead(404);return res.end()}
 res.setHeader('Content-Type',f.endsWith('.wasm')?'application/wasm':f.endsWith('js')?'text/javascript':f.endsWith('mp4')?'video/mp4':'application/octet-stream');
 res.setHeader('Content-Length',fs.statSync(f).size);fs.createReadStream(f).pipe(res)
});
server.listen(0,'127.0.0.1',async()=>{
 let browser;
 try{
 browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu']});
 const page=await browser.newPage();
 page.on('console',m=>console.log(m.text().slice(0,210)));
 await page.goto('http://127.0.0.1:'+server.address().port);
 await page.evaluate(async provider=>{
 const adapter=await navigator.gpu?.requestAdapter();
 console.log('adapter',adapter?.info.vendor,adapter?.info.architecture,adapter?.info.isFallbackAdapter,'ort',ort.env.versions.web);
 if(provider==='webgpu'&&(!adapter||adapter.info.isFallbackAdapter))throw Error('Hardware WebGPU unavailable');
 ort.env.wasm.numThreads=3;
 const start=performance.now();
 const model=await ort.InferenceSession.create('/model',{executionProviders:[provider]});
 console.log('loaded seconds',(performance.now()-start)/1000);
 async function score(a){
 const input=new ort.Tensor('float32',a,[1,3,448,448]);
 const {logit}=await model.run({pixel_values:input});
 const s=logit.data[0];input.dispose();logit.dispose();if(!Number.isFinite(s))throw Error('invalid score');return s;
 }
 const x=new Float32Array(3*448**2);for(let i=0;i<x.length;i++)x[i]=(i%251)/125-1;
 const probe=await score(x);console.log('probe',probe);if(Math.abs(probe+3.55314374)>.01)throw Error('Probe failed');
 const canvas=document.createElement('canvas');canvas.width=canvas.height=448;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 for(const id of provider==='wasm'?['local-real','local-ai']:['local-real','local-ai','real','mixed','sora','veo']){
 const v=document.createElement('video');v.muted=true;v.preload='auto';
 const src=URL.createObjectURL(await (await fetch('/'+id)).blob());
 const loaded=new Promise((resolve,reject)=>{v.onloadeddata=resolve;v.onerror=()=>reject(Error('decode failed '+id))});v.src=src;await loaded;
 const t=performance.now(),scores=[],w=v.videoWidth,h=v.videoHeight,d=Math.min(w,h);
 for(let j=0;j<16;j++){
 const seek=new Promise((resolve,reject)=>{v.onseeked=resolve;v.onerror=reject});v.currentTime=(v.duration-.04)*j/15;await seek;
 ctx.drawImage(v,(w-d)/2,(h-d)/2,d,d,0,0,448,448);
 const data=ctx.getImageData(0,0,448,448).data;
 for(let i=0;i<448**2;i++)for(let k=0;k<3;k++)x[k*448**2+i]=data[4*i+k]/127.5-1;
 scores.push(await score(x))
 }
 const medians=[0,4,8,12].map(i=>{const a=scores.slice(i,i+4).sort((a,b)=>a-b);return (a[1]+a[2])/2});
 console.log(JSON.stringify({id,seconds:(performance.now()-t)/1000,medians,flag:Math.max(...medians)>2.0797}));
 URL.revokeObjectURL(src);
 }
 await model.release();
 },provider)
 }catch(e){console.error(e.message.slice(0,700));process.exitCode=1}finally{await browser?.close();server.close()}
})
