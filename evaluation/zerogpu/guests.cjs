// Two fresh browser contexts. Queue fixtures prevent GPU consumption during quota tests.
const {chromium}=require('playwright-core');
const fs=require('node:fs'), assert=require('node:assert/strict');
const base='http://127.0.0.1:8108', live=process.argv.includes('--real-guests');
const rows=JSON.parse(fs.readFileSync('evaluation/reliability/frontier3/forenroute-scores.json')).results;
const photo=i=>({name:'sample.jpg',mimeType:'image/jpeg',buffer:fs.readFileSync('evaluation/readiness/data/forenroute/'+rows[i].sha256)});
const host='tejaramidi-trustcheck-screening-pilot.hf.space';
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try {
 const metadata=new Map();
 const clients=[];
 for (let i=0;i<2;i++){
   const page=await browser.newPage({viewport:{width:i?390:1280,height:870}});
   const client={page,uploads:0,queue:0,quota:false};
   clients.push(client);
   page.setDefaultTimeout(18000);
   if(!live) {
     await page.route('**/*.supabase.co/**',r=>r.fulfill({json:r.request().url().includes('/signup')?{access_token:'test',refresh_token:'test',expires_in:3600,token_type:'bearer',user:{id:'fixture-'+i,is_anonymous:true}}:[]}));
     await page.routeWebSocket('**/*.supabase.co/**',()=>{});
   }
   await page.route('https://'+host+'/**',async r=>{
     const req=r.request(),path=new URL(req.url()).pathname;
     assert(!req.headers().authorization);
     if(path==='/config'||path.endsWith('/info')){
       if(!metadata.has(path))metadata.set(path,await r.fetch());
       return r.fulfill({response:metadata.get(path)});
     }
     if(path.endsWith('/upload')){client.uploads++;return r.fulfill({json:['/tmp/gradio/test/sample.jpg']})}
     if(path.endsWith('/queue/join')){client.queue++;return r.fulfill({json:{event_id:'test'}})}
     if(path.endsWith('/queue/data')){
       const output=client.quota?{error:'GPU quota exhausted. Try again in 1h 5m 20s'}:{data:[{model:'Frontier',label:'Likely real'}]};
       const msg={msg:'process_completed',success:!client.quota,event_id:'test',output};
       return r.fulfill({contentType:'text/event-stream',body:'data: '+JSON.stringify(msg)+'\n\n'});
     }
     return r.fulfill({json:{}});
   });
   await page.goto(base+'/auth'); await page.getByText('Continue as guest').click();
   await page.waitForURL('**/dashboard');
   await page.goto(base+'/upload');
   await page.getByLabel('Choose image',{exact:true}).setInputFiles(photo(0));
   const btn=name=>page.getByRole('button',{name,exact:true});
   client.run=async (name='Check image')=>btn(name).click();
   client.ready=()=>page.getByText('Likely real',{exact:true}).waitFor();
   await btn('Check image').waitFor();
   assert.equal(client.uploads,0);
 }
 await Promise.all(clients.map(async c=>{
   await c.run();await c.ready();await c.run('Check again');
   await c.page.getByText(/Reused a recent result/).waitFor();
   assert.equal(c.uploads,1);assert.equal(c.queue,1);
   assert.equal(await c.page.evaluate(()=>document.documentElement.scrollWidth-innerWidth),0);
 }));
 console.log('Two independent guest checks and duplicate hits passed',live?'live auth':'simulated auth');
 const [a,b]=clients;
 async function select(c,n){await c.page.getByLabel('Choose image',{exact:true}).setInputFiles(photo(n));await c.run()}
 a.quota=true;
 await select(a,1);
 const alert=a.page.getByRole('alert');
 await alert.waitFor();console.log(await alert.innerText());
 assert.match(await alert.innerText(),/Try after/);
 await select(a,2);await alert.waitFor();
 assert.equal(a.uploads,2);
 await select(b,1);await b.ready();assert.equal(b.uploads,2);
 await select(a,0);await a.ready();assert.equal(a.uploads,2);
 console.log('Cooldown blocked duplicate submission, did not affect guest B, allowed guest A cache hits');
 if(live) for(const c of clients){
   await c.page.getByRole('button',{name:'Leave guest session'}).click();
   await c.page.getByRole('alertdialog').getByRole('button',{name:'Leave guest session'}).click();
   await c.page.waitForURL('**/auth');
 }
 }finally{await browser.close()}
})();
