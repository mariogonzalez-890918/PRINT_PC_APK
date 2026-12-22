let browserTools;try{browserTools=require('playwright');}catch{browserTools=require('playwright-core');}
const {chromium}=browserTools,assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const [url,file,output]=process.argv.slice(2),fixture=JSON.parse(fs.readFileSync(file,'utf8'));
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const context=await browser.newContext({viewport:{width:1365,height:1000}});
  await context.addInitScript(()=>sessionStorage.setItem('jadPrintAdmin','remote-ui-fixture'));
  const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url+'/soporte');await page.locator('#workspace').waitFor({state:'visible'});
  await page.locator('summary').first().click();await page.locator('#password').fill('fixture-remote-only');await page.locator('#credentials button').first().click();
  await page.getByText('Tu credencial está guardada y protegida.',{exact:true}).waitFor();assert.equal(await page.locator('#password').inputValue(),'');
  const open=async()=>{const response=page.waitForResponse(r=>r.url().endsWith('/api/admin/remote/open')&&r.request().method()==='POST');await page.getByRole('button',{name:'Conectar',exact:true}).click();const result=await (await response).json();assert.ok(result.id);return result.id;};
  const agent=async(id,body={})=>{const r=await context.request.post(url+'/api/pc/remote/poll',{headers:{Authorization:'Bearer '+fixture.token},data:{id,instance:'remote-ui-instance-1234',ack:0,...body}});assert.equal(r.status(),200);return r.json();};
  let id=await open();await agent(id,{frame:fixture.frame});await page.waitForFunction(()=>document.getElementById('screen').width===800);
  await page.locator('#screen').click();await page.keyboard.press('x');assert.deepEqual((await agent(id)).events,[]);
  await page.locator('#stop').click();await page.getByText('Conexión terminada.',{exact:true}).waitFor();
  await page.locator('#mode').selectOption('control');id=await open();await agent(id,{frame:fixture.frame});await page.getByText('Conectado. El aviso de soporte permanece visible en la PC.',{exact:true}).waitFor();
  await page.locator('#screen').click({position:{x:150,y:100}});
  const sent=page.waitForResponse(r=>r.url().endsWith('/api/admin/remote/input')&&r.request().postDataJSON().events.some(e=>e.type==='text'&&e.text==='a'));
  await page.keyboard.press('a');await sent;
  const events=(await agent(id)).events;assert.ok(events.some(e=>e.type==='pointer'));assert.ok(events.some(e=>e.type==='text'&&e.text==='a'));
  await page.screenshot({path:output,fullPage:true});await page.locator('#stop').click();await page.getByText('Conexión terminada.',{exact:true}).waitFor();assert.equal((await agent(id)).stop,true);
  await page.locator('#forget').click();await page.getByText('Guarda tu credencial una vez antes de conectar.',{exact:true}).waitFor();assert.deepEqual(errors,[]);
  console.log('PASS remote UI: protected credential, cleared password field, read-only, decoded frame, pointer/keyboard events, stop, forget and no browser errors.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
