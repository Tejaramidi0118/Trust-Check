const {chromium}=require('playwright-core'),http=require('http'),fs=require('fs'),path=require('path');
const dist=path.dirname(require.resolve('onnxruntime-web'));
const [name,provider]=process.argv.slice(2);
const video=name.startsWith('video');
const files={'/model':name==='video-original'?'../video/cache/frames.onnx':'cache/'+name+'.onnx','/real':'../../../2.Video Testing/realvideo.mp4','/ai':'../../../2.Video Testing/fakeasteriod.mp4'};
const images=[];
for (const group of ['folder','forenroute','ai2k']){
 const ref=require('../reliability/frontier3/'+group+'-scores.json').results;
 const cases=group==='folder'?ref:[...ref.filter(r=>!r.fake).slice(0,8),...ref.filter(r=>r.fake).slice(0,8)];
 for(const r of cases){
  const id='/i'+images.length;
  files[id]=group==='folder'?'../../../1.Image Testing/'+r.key:'../readiness/data/'+group+'/'+r.sha256;
  images.push({id,group,fake:r.fake,ref:r.labels[0]});
 }
}
const server=http.createServer((req,res)=>{
 res.setHeader('Cross-Origin-Opener-Policy','same-origin');res.setHeader('Cross-Origin-Embedder-Policy','require-corp');
 if(req.url==='/'){res.setHeader('Content-Type','text/html');return res.end('<link rel="icon" href="data:,"><script src="/ort.'+(provider==='webgpu'?'webgpu.':'')+'min.js"></script>')}
 const f=files[req.url]||(/^\/ort[\w.-]+\.(mjs|js|wasm)$/.test(req.url)?path.join(dist,req.url):null);
 if(!f||!fs.existsSync(f)){res.writeHead(404);return res.end()}
 res.setHeader('Content-Type',f.endsWith('.wasm')?'application/wasm':f.endsWith('js')?'text/javascript':f.endsWith('mp4')?'video/mp4':'application/octet-stream');
 if(process.env.REPEAT && (req.url==='/model'||req.url.startsWith('/ort')))res.setHeader('Cache-Control','private, max-age=3600');
 res.setHeader('Content-Length',fs.statSync(f).size);fs.createReadStream(f).pipe(res)
});
server.listen(0,'127.0.0.1',async()=>{
 let browser;
 try{
 browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-gpu']});
 const page=await browser.newPage();
 if(process.env.MBPS){
 const net=await page.context().newCDPSession(page);
 await net.send('Network.enable');
 await net.send('Network.emulateNetworkConditions',{offline:false,latency:40,downloadThroughput:Number(process.env.MBPS)*125000,uploadThroughput:1250000});
 }
 const timer=setTimeout(()=>browser.close(),video?155000:160000);
 page.on('console',m=>{if(m.text().startsWith('{'))console.log(m.text());else if(m.type()==='error')console.error(m.text().slice(0,150))});
 for(let run=0;run<(process.env.REPEAT?2:1);run++){
 await page.goto('http://127.0.0.1:'+server.address().port);
 await page.evaluate(async({images,video,provider})=>{
 const log=d=>console.log(JSON.stringify(d));
 const adapter=await navigator.gpu?.requestAdapter();
 if(provider==='webgpu'&&(!adapter||adapter.info.isFallbackAdapter))throw Error('No hardware adapter');
 ort.env.wasm.numThreads=1;
 const now=()=>performance.now();
 const start=now();
 const model=await ort.InferenceSession.create('/model',{executionProviders:[provider]});
 log({provider,load:now()-start,version:ort.env.versions.web});
 const n=video?448:384;
 const canvas=document.createElement('canvas');canvas.width=canvas.height=n;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 const x=new Float32Array(3*n*n);
 async function infer(){
 const input=new ort.Tensor('float32',x,[1,3,n,n]);
 const output=(await model.run({[model.inputNames[0]]:input}))[model.outputNames[0]];
 const s=output.data[0];input.dispose();output.dispose();if(!Number.isFinite(s))throw Error('invalid score');return s;
 }
 async function score(obj,w,h){
 const d=Math.min(w,h)*(video?1:384/440);
 ctx.imageSmoothingQuality='high';
 ctx.drawImage(obj,(w-d)/2,(h-d)/2,d,d,0,0,n,n);
 const a=ctx.getImageData(0,0,n,n).data;
 const means=[.485,.456,.406],std=[.229,.224,.225];
 for(let i=0;i<n*n;i++)for(let k=0;k<3;k++)x[k*n*n+i]=video?a[4*i+k]/127.5-1:(a[4*i+k]/255-means[k])/std[k];
 return infer()
 }
 if(!video){
 for(const r of images){
 const blob=await (await fetch(r.id)).blob(),t=now();
 const im=await createImageBitmap(blob);
 const s=await score(im,im.width,im.height);im.close();
 log({...r,score:s,ms:now()-t,label:s>3.3892130851745605?'Likely AI':s< -2.7269649505615234?'Likely real':'Inconclusive'})
 }
 }else{
 for(let i=0;i<x.length;i++)x[i]=(i%251)/125-1;
 log({probe:await infer()});
 for(const id of ['/real','/ai']){
 const v=document.createElement('video');v.muted=true;v.preload='auto';
 const src=URL.createObjectURL(await (await fetch(id)).blob());
 const loaded=new Promise((resolve,reject)=>{v.onloadeddata=resolve;v.onerror=reject});v.src=src;await loaded;
 const t=now(),scores=[];
 for(let j=0;j<16;j++){
 const seek=new Promise((resolve,reject)=>{v.onseeked=resolve;v.onerror=reject});v.currentTime=(v.duration-.04)*j/15;await seek;
 scores.push(await score(v,v.videoWidth,v.videoHeight));
 if(!j)log({first:now()-t})
 }
 log({id,ms:now()-t,scores});URL.revokeObjectURL(src)
 }
 }
 await model.release()
 },{images:process.env.MBPS?images.slice(0,1):images,video,provider});}
 clearTimeout(timer)
 }catch(e){console.error(e.message.slice(0,500));process.exitCode=1}finally{await browser?.close();server.close();process.exit(process.exitCode||0)}
})
