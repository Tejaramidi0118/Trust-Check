const assert=require('node:assert/strict');
const fs=require('fs');
const cases=fs.readFileSync(__dirname+'/live.jsonl','utf8').trim().split('\n').map(JSON.parse);
const sample=cases.find(c=>c.case==='Sora0');
const answer={model:'GPTTrace',label:sample.result,flagged:sample.frames,sampled:16,percentage:100};
module.exports=async function replay(page,hf,img,video){
 let scenario='video', uploads=0, saved='image';
 const mp4=video('Sora0');
 const button=name=>page.getByRole('button',{name,exact:true});
 const pick=page.getByLabel('Choose video',{exact:true});
 const preview=page.getByText('of sampled frames flagged',{exact:false});
 const alert=page.getByRole('alert');
 const expect=async loc=>loc.waitFor({timeout:18000});
 const label=page.getByText('Likely real',{exact:true});
 const check=button('Check video');
 let join=0;
 const meta=new Map();
 await page.route('https://'+hf+'/**',async r=>{
   const req=r.request(),path=new URL(req.url()).pathname;
   assert(!req.headers().authorization);
   if(path==='/config'||path.endsWith('/info')){
     if(!meta.has(path))meta.set(path,await r.fetch());
     return r.fulfill({response:meta.get(path)});
   }
   if(path.endsWith('/upload')){
     uploads++;
     if(scenario==='hold')await new Promise(resolve=>setTimeout(resolve,1500));
     return r.fulfill({json:['/tmp/gradio/mock/sample.'+(scenario==='image'?'jpg':'mp4')]});
   }
   if(path.endsWith('/queue/join')){join++;return r.fulfill({json:{event_id:'fixture'}})}
   if(path.endsWith('/queue/data')){
     const result=scenario==='invalid'?{...answer,flagged:40}:scenario==='image'?{model:'Frontier',label:'Likely real'}:answer;
     const message={msg:'process_completed',event_id:'fixture',success:true,output:{data:[result],is_generating:false}};
     return r.fulfill({contentType:'text/event-stream',body:'data: '+JSON.stringify(message)+'\n\n'});
   }
   return r.fulfill({json:{}});
 });
 await page.route('https://example.org/sample.mp4',r=>r.fulfill({path:mp4,contentType:'video/mp4',headers:{'Access-Control-Allow-Origin':'*'}}));
 await page.route('**/*.supabase.co/**',r=>{
   const path=new URL(r.request().url()).pathname;
   if(path.includes('/rest/v1/media_files'))return r.fulfill({json:{file_name:'example',file_path:'fixture/example',media_type:saved}});
   if(path.includes('analysis_results'))return r.fulfill({json:null});
   if(path.includes('/object/sign/')&&r.request().method()==='POST')return r.fulfill({json:{signedURL:'/object/sign/media-files/fixture/example'}});
   if(path.includes('/storage/'))return r.fulfill(saved==='image'?{body:img(0).buffer,contentType:'image/jpeg'}:{path:mp4,contentType:'video/mp4'});
   return r.fallback();
 });
 await page.setViewportSize({width:390,height:844});
 await pick.setInputFiles(mp4);await check.click();await expect(preview);
 assert.match(await preview.innerText(),/16\/16/);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth),0);
 console.log('AI video replay passed');
 await check.click();await expect(page.getByText(/Reused a recent/));assert.equal(uploads,1);
 console.log('video cache passed');
 await pick.setInputFiles(video('VEO30'));
 scenario='invalid';await check.click();await expect(alert);assert.match(await alert.innerText(),/invalid result/);assert.equal(await preview.count(),0);
 scenario='hold';const before=join;await check.click();await expect(page.getByText('Sending file to ZeroGPU…'));await button('Cancel').click();await expect(check);
 await page.waitForTimeout(1700);assert.equal(join,before);
 await pick.setInputFiles({name:'invalid.mp4',mimeType:'video/mp4',buffer:Buffer.from('invalid')});await check.click();await expect(alert);assert.match(await alert.innerText(),/needs an MP4/);
 console.log('malformed response, cancel and invalid video passed');
 scenario='video';await button('Paste link').click();
 const link=page.getByLabel('Video URL');
 await link.fill('http://example.org/clip');await button('Check link').click();await expect(alert);
 assert.match(await alert.innerText(),/HTTPS/);
 await link.fill('https://example.org/sample.mp4');await button('Check link').click();await expect(preview);
 console.log('link replay passed');
 for(saved of ['image','video']){
   scenario=saved;
   const prev=uploads;
   await page.goto('http://127.0.0.1:8108/analysis/'+saved);
   const btn=button('Check '+saved);
   await expect(btn);assert.equal(uploads,prev);
   await btn.click();await expect(saved==='image'?label:preview);
   assert.equal(uploads,prev+1);
   console.log('saved '+saved+' replay passed');
 }
};
