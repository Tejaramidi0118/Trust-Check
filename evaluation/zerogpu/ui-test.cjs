const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('fs');
const args=process.argv.slice(2);
const base='http://127.0.0.1:8108';
const hf='tejaramidi-trustcheck-screening-pilot.hf.space';
const rows=JSON.parse(fs.readFileSync('evaluation/reliability/frontier3/forenroute-scores.json')).results;
const img=f=>({name:'test.jpg',mimeType:'image/jpeg',buffer:fs.readFileSync('evaluation/readiness/data/forenroute/'+rows.find(r=>r.fake===f).sha256)});
const video=n=>'evaluation/video/cache/'+n+'.mp4';
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const page=await browser.newPage();
 const button=name=>page.getByRole('button',{name,exact:true});
 let requests=0,assets=0;
 page.setDefaultTimeout(20000);
 page.on('pageerror',e=>console.log('pageerror',e.message.slice(0,180)));
 page.on('console',m=>{if(m.type()==='error')console.log('error',m.text().slice(0,200))});
 page.on('request',r=>{const u=new URL(r.url());if(u.hostname===hf){requests++;console.log(r.method(),u.pathname.slice(0,60))} if(u.pathname.includes('video-assets'))assets++});
 try{
 if(!args.includes('guest')){
 await page.route('**/*.supabase.co/**',route=>{
  const p=new URL(route.request().url()).pathname;
  if(p.includes('/signup'))return route.fulfill({json:{access_token:'test',refresh_token:'test',expires_in:3600,token_type:'bearer',user:{id:'fixture',is_anonymous:true}}});
  return route.fulfill({json:[]});
 });
 await page.routeWebSocket('**/*.supabase.co/**',()=>{});
 }
 await page.goto(base+'/auth');await page.getByText('Continue as guest').click();await page.waitForURL('**/dashboard');await page.goto(base+'/upload');
 const imageInput=page.getByLabel('Choose image',{exact:true});
 const videoInput=page.getByLabel('Choose video',{exact:true});
 await imageInput.setInputFiles(img(0));await button('Check image').waitFor();
 assert.equal(requests,0);
 if(args.includes('social')){
   const links=fs.readFileSync('../4. Link Testing/Links.txt','utf8').split(/\r?\n/).filter(s=>s.startsWith('https')).map(s=>s.split('?')[0]);
   await page.getByRole('group',{name:'video processing'}).getByText('Local',{exact:true}).click();
   await button('Paste link').click();
   for(const link of [...links,'https://youtu.be/jNQXAC9IVRw','https://twitter.com/BrooklynNets/status/1349794411333394432']){
     await page.getByLabel('Video URL').fill(link);
     await button('Check link').click();
     const out=page.getByText('of sampled frames flagged').or(page.getByRole('alert'));
     await out.waitFor({timeout:180000});
     console.log(new URL(link).hostname,(await out.innerText()).slice(0,155));
   }
   assert.equal(requests,0);return;
 }
 if(args.includes('local')){
   await page.getByRole('group',{name:'image processing'}).getByText('Local',{exact:true}).click();
   await button('Check image').click();
   await page.getByText('Likely real',{exact:true}).waitFor({timeout:60000});
   console.log('Local image passed');
   await videoInput.setInputFiles(video('Sora0'));
   await page.getByRole('group',{name:'video processing'}).getByText('Local',{exact:true}).click();
   await button('Check video').click();
   const output=page.getByText('of sampled frames flagged').or(page.getByRole('alert'));
   await output.waitFor({timeout:130000});
   console.log('Local video:',await output.innerText());
   assert.match(await output.innerText(),/16\/16/);
   assert.equal(requests,0);
   return;
 }
 if(args.includes("replay")){await require("./replay.cjs")(page,hf,img,video);assert.equal(assets,0);return;}
 for (const arg of args){
  if(arg==='guest')continue;
  const isImage=arg.startsWith('img');
  if(isImage)await imageInput.setInputFiles(img(Number(arg.at(-1))));
  else await videoInput.setInputFiles(video(arg));
  const section=(isImage?imageInput:videoInput).locator('xpath=ancestor::section[1]');
  const start=Date.now();
  await button(isImage?'Check image':'Check video').click();
  const result=section.locator(isImage?'[role=status] .text-xl':'[role=status] h3').or(section.locator('[role=alert]')).first();
  await result.waitFor({timeout:160000});
  console.log('result',arg,await result.innerText(),(Date.now()-start)/1000,await section.locator('strong').allTextContents());
  if(await section.locator('[role=alert]').count())throw Error('UI error');
  const expected=isImage?(arg==='img0'?'Likely real':'Likely AI'):(arg==='Sora0'?'Strong AI-generation signals':'No strong AI-generation signals');
  assert.equal(await result.innerText(),expected);
  await page.setViewportSize({width:390,height:844});
  console.log('overflow',await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth));
 }
 assert.equal(assets,0);
 }catch(e){console.log((await page.locator('body').innerText()).slice(0,550));throw e}finally{await browser.close()}
})()
