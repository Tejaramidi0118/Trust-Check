// Simulate OAuth plan changes without tokens, GPU requests or account changes.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try {
 const context=await browser.newContext();
 const root=process.env.TEST_DIST;
 const meta=process.env.TEST_META;
 const video=process.env.TEST_MP4;
 const base='https://trustcheck.test';
 const apiCalls=[];
 let reviewMode='missing', testedClaim=false;
 const {spawnSync}=require('node:child_process');
 await context.route('**/*',r=>r.abort());
 await context.route('https://*.test/**',r=>{
   const path=new URL(r.request().url()).pathname;
   if(path==='/api/youtube' || (path==='/api/claim' && !testedClaim)){
     const req=r.request();
     const data=path==='/api/youtube'?Object.fromEntries(new URLSearchParams(req.postData())):
       {text:req.postData().split('\r\n\r\n')[1].split('\r\n')[0]};
     const input=JSON.stringify({path,mode:reviewMode,data,authorization:req.headers().authorization});
     const run=spawnSync('backend/.venv/bin/python',['-m','evaluation.zerogpu.review_fixture'],{input,encoding:'utf8'});
     assert.equal(run.status,0,run.stderr);
     const response=JSON.parse(run.stdout);
     if(path==='/api/claim'){
       testedClaim=true;
       console.log('Article coverage:',response.json.sources.map(s=>s.coverage));
     }
     return r.fulfill(response);
   }
   if(path==='/api/claim'){
     apiCalls.push(r.request().headers().authorization);
     return r.fulfill({status:429,json:{detail:'Test rate limit'}});
   }
   if(path.startsWith('/analyze/') || path==='/capabilities')throw Error('Local API called');
   return r.fulfill({path:root+(path.startsWith('/assets/')?path:'/index.html')});
 });
 const page=await context.newPage();
 page.setDefaultTimeout(12000);
 let paid=true, challenge, requests=0, deny=false;
 await context.route('**/*.supabase.co/**',r=>r.fulfill({json:r.request().url().includes('/signup')?{access_token:'test',refresh_token:'test',expires_in:3600,token_type:'bearer',user:{id:'fixture',is_anonymous:true}}:[]}));
 await context.routeWebSocket('**/*.supabase.co/**',()=>{});
 await context.route('https://huggingface.co/oauth/authorize**',r=>{
   const params=new URL(r.request().url()).searchParams;
   assert.equal(params.get('scope'),'openid profile');assert.equal(params.get('code_challenge_method'),'S256');
   assert.equal(params.get('client_id'),'test-public-client');
   assert.equal(params.get('redirect_uri'),base+'/auth/hf');
   challenge=params.get('code_challenge');
   const location=params.get('redirect_uri')+'?state='+params.get('state')+(deny?'&error=access_denied':'&code=fixture');
   return r.fulfill({status:302,headers:{location}});
 });
 await context.route('https://huggingface.co/oauth/token',r=>{
   const params=new URLSearchParams(r.request().postData());
   assert.equal(createHash('sha256').update(params.get('code_verifier')).digest('base64url'),challenge);
   assert(!params.has('client_secret'));
   return r.fulfill({json:{access_token:'fixture-grant',expires_in:300}});
 });
 await context.route('https://huggingface.co/api/whoami-v2',r=>r.fulfill({json:{name:'example',type:'user',isPro:paid}}));
 await context.route('**/*.hf.space/**',r=>{
    const pathname=new URL(r.request().url()).pathname;
    if(pathname==='/config'||pathname.endsWith('/info'))
      return r.fulfill({path:meta+(pathname==='/config'?'config':'info')+'.json',contentType:'application/json'});
    if(pathname.endsWith('/upload')){
      assert.equal(r.request().headers().authorization,'Bearer fixture-grant');
      requests++;
      return r.fulfill({json:['/tmp/gradio/mock/sample.mp4']});
    }
    if(pathname.endsWith('/queue/join'))return r.fulfill({json:{event_id:'fixture'}});
    if(pathname.endsWith('/queue/data')){
      const result={model:'GPTTrace',label:'Inconclusive',flagged:3,sampled:16,percentage:19};
      const msg={msg:'process_completed',event_id:'fixture',success:true,output:{data:[result],is_generating:false}};
      return r.fulfill({contentType:'text/event-stream',body:'data: '+JSON.stringify(msg)+'\n\n'});
    }
    return r.fulfill({json:{}});
 });
 await context.route('https://example.org/sample.mp4',r=>r.fulfill({path:video,contentType:'video/mp4',headers:{'Access-Control-Allow-Origin':'*'}}));
 await page.goto('https://trustcheck.test/auth');
 await page.getByText('Continue as guest').click();await page.waitForURL('**/dashboard');await page.goto('https://trustcheck.test/upload');
 const connect=()=>page.getByRole('button',{name:'Connect free Hugging Face account'}).first().click();
 deny=true;await connect();await page.getByText(/access was declined/).first().waitFor();
 deny=false;await connect();await page.getByText(/Only verified free/).first().waitFor();
 paid=false;await connect();await page.getByText(/Connected as/).first().waitFor();
 assert(!(await page.evaluate(()=>JSON.stringify([localStorage,sessionStorage]))).includes('fixture-grant'));
 const button=name=>page.getByRole('button',{name,exact:true});
 assert.equal(await button('Local').count(),0);
 await page.setViewportSize({width:390,height:844});
 await button('Paste link').click();
 const url=page.getByLabel('Video URL');
 await url.fill('https://example.org/sample.mp4');
 await button('Check link').click();
 await page.getByText(/3\/16/).waitFor();
 assert.equal(requests,1);
 for(const [name,link] of [['Instagram','https://www.instagram.com/reel/ABCDE/'],['X','https://twitter.com/abc/status/12345678'],['YouTube','https://youtu.be/dQw4w9WgXcQ']]){
   await url.fill(link);
   await page.getByText('Open original '+name+' post',{exact:false}).waitFor();
   assert(await button('Check attached video').isDisabled());
 }
 await button('Review YouTube video').click();
 await page.getByText(/review is not configured/).waitFor();
 reviewMode='quota';
 await button('Review YouTube video').click();
 await page.getByText(/Gemini quota reached/).waitFor();
 reviewMode='success';
 await button('Review YouTube video').click();
 await page.getByText('Check this claim',{exact:false}).waitFor();
 assert.equal(requests,1);
 await page.getByLabel('Attach MP4').setInputFiles(video);
 await button('Check attached video').click();
 await page.getByText(/Reused a recent result/).waitFor();
 assert.equal(requests,1);
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.getByText('Check this claim',{exact:false}).click();
 assert.equal(await page.locator('textarea').inputValue(),'Apollo 11 landed on the Moon in July 1969.');
 assert(!testedClaim);
 await button('Verify Claim').click();
 await page.getByText(/Tavily article ·/).first().waitFor({timeout:30000});
 assert(testedClaim);
 await page.goBack();
 await button('Paste link').click();
 await url.fill('https://www.youtube.com.invalid/watch?v=dQw4w9WgXcQ');
 await button('Check link').click();
 await page.getByText(/Use a direct HTTPS MP4/).waitFor();
 paid=true;
 await url.fill('https://x.com/name/status/123456');
 await page.getByLabel('Attach MP4').setInputFiles({name:'other.mp4',mimeType:'video/mp4',buffer:Buffer.concat([fs.readFileSync(video),Buffer.from([0])])});
 await button('Check attached video').click();
 await page.getByText(/Only verified free/).first().waitFor();
 assert.equal(requests,1);
 await page.goto(base+'/verify-claim');
 await page.locator('textarea').fill('A sample claim for a local UI test');
 await button('Verify Claim').click();
 await page.getByText('Test rate limit',{exact:false}).first().waitFor();
 assert.deepEqual(apiCalls,['Bearer test']);
 await page.goto('https://preview.test/auth');
 await page.getByText('Continue as guest').click();
 await page.waitForURL('**/dashboard');
 await page.goto('https://preview.test/upload');
 await button('Paste link').waitFor();
 assert.equal(await button('Connect free Hugging Face account').count(),0);
 console.log('Passed HTTPS callback, consent, PKCE, plan checks, direct link, 3 social attachments, cache, invalid URL, mobile, API routing and preview isolation');
 }finally{await browser.close()}
})()
