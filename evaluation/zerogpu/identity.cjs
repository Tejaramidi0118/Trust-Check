// Simulate OAuth plan changes without tokens, GPU requests or account changes.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try {
 const context=await browser.newContext();
 const page=await context.newPage();
 page.setDefaultTimeout(12000);
 let paid=true, challenge, requests=0, deny=false;
 await context.route('**/*.supabase.co/**',r=>r.fulfill({json:r.request().url().includes('/signup')?{access_token:'test',refresh_token:'test',expires_in:3600,token_type:'bearer',user:{id:'fixture',is_anonymous:true}}:[]}));
 await context.routeWebSocket('**/*.supabase.co/**',()=>{});
 await context.route('https://huggingface.co/oauth/authorize**',r=>{
   const params=new URL(r.request().url()).searchParams;
   assert.equal(params.get('scope'),'openid profile');assert.equal(params.get('code_challenge_method'),'S256');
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
 await context.route('**/*.hf.space/**',r=>{requests++;return r.abort()});
 await page.goto('http://127.0.0.1:8108/auth');
 await page.getByText('Continue as guest').click();await page.waitForURL('**/dashboard');await page.goto('http://127.0.0.1:8108/upload');
 const connect=()=>page.getByRole('button',{name:'Connect free Hugging Face account'}).first().click();
 deny=true;await connect();await page.getByText(/access was declined/).first().waitFor();
 deny=false;await connect();await page.getByText(/Only verified free/).first().waitFor();
 paid=false;await connect();await page.getByText(/Connected as/).first().waitFor();
 assert(!(await page.evaluate(()=>JSON.stringify([localStorage,sessionStorage]))).includes('fixture-grant'));
 paid=true;
 const row=JSON.parse(fs.readFileSync('evaluation/reliability/frontier3/forenroute-scores.json')).results[0];
 await page.getByLabel('Choose image',{exact:true}).setInputFiles({name:'test.jpg',mimeType:'image/jpeg',buffer:fs.readFileSync('evaluation/readiness/data/forenroute/'+row.sha256)});
 await page.getByRole('button',{name:'Check image',exact:true}).click();
 await page.getByText(/Only verified free/).first().waitFor();
 assert.equal(requests,0);
 console.log('Consent denial, PKCE, paid plan rejection, session storage and free-to-paid transition checks passed');
 }finally{await browser.close()}
})()
