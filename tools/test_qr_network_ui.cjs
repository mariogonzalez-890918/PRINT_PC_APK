const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const [url,old,token,id]=process.argv.slice(2),browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const context=await browser.newContext(),page=await context.newPage();
  const login=await context.request.post(url+'/api/login',{data:{email:'network@example.test',password:'1234'}});assert.equal(login.status(),200);const auth=(await login.json()).token;await context.addInitScript(value=>sessionStorage.setItem('jadPrintAdmin',value),auth);await page.goto(url+'/ti');await page.locator('#workspace').waitFor({state:'visible'});await page.locator('.label-settings:not(#excludedAssets) summary').click();assert.equal(await page.locator('#qrLegacyBase').inputValue(),'http://192.178.0.220:8765');await page.locator('#qrBase').fill('http://192.178.0.220:8765');await page.locator('#qrNetworkEnabled').check();const saved=page.waitForResponse(r=>r.url().endsWith('/qr-settings')&&r.request().method()==='POST');await page.locator('#saveQrBase').click();assert.equal((await saved).status(),200);
  await page.goto(url+'/q/'+old);assert.equal(await page.locator('[data-qr-network]').count(),0);assert.equal(await page.locator('script[src="/qr-network.js"]').count(),0);
  let scenario=1,attempts=[];
  await context.route('**/qr-health/*',async route=>{
   const host=new URL(route.request().url()).hostname;attempts.push(host);
   if((scenario===1&&host==='192.178.0.220')||(scenario===2&&host==='26.18.148.82')){await new Promise(r=>setTimeout(r,5500));try{await route.abort();}catch{}return;}
   if(scenario===2&&host==='192.178.0.220'){await route.abort();return;}
   await route.fulfill({json:{ready:true,token,server_id:id},headers:{'Access-Control-Allow-Origin':'*','Access-Control-Allow-Private-Network':'true'}});
  });
  await context.route('**/q/'+token,async route=>{if(new URL(route.request().url()).hostname==='127.0.0.1')await route.continue();else await route.fulfill({contentType:'text/html',body:'<h1>Ruta de prueba</h1>'});});
  let start=Date.now();await page.goto(url+'/q/'+token);await page.waitForURL('http://26.18.148.82:8765/q/'+token);assert.ok(Date.now()-start>=4800);assert.deepEqual(attempts,['192.178.0.220','26.18.148.82']);
  scenario=2;attempts=[];start=Date.now();await page.goto(url+'/q/'+token);await page.waitForURL('http://10.82.173.226:8765/q/'+token);assert.ok(Date.now()-start>=4800);assert.deepEqual(attempts,['192.178.0.220','26.18.148.82','10.82.173.226']);
  console.log('QR network UI OK: old QR unaffected; loaded page probes LAN, Radmin, ZeroTier in order; 5-second timeout, server/token verification and same token after redirect. Synthetic routes only; no real VPN connection. Initial unreachable-URL limitation remains.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
