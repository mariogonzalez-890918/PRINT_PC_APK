let browserTools;try{browserTools=require('playwright');}catch{browserTools=require('playwright-core');}
const {chromium}=browserTools,assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const [url,file,output]=process.argv.slice(2),fixture=JSON.parse(fs.readFileSync(file,'utf8'));
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const context=await browser.newContext({viewport:{width:1365,height:1000}});
  await context.addInitScript(()=>sessionStorage.setItem('jadPrintAdmin','remote-ui-fixture'));
  const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url+'/');await page.locator('#dashboard').waitFor({state:'visible'});
  await page.locator('#openRemote').waitFor({state:'visible'});assert.equal(await page.locator('#openRemote').textContent(),'Soporte remoto');
  await page.getByRole('link',{name:'Mantenimientos',exact:true}).click();await page.locator('#workspace').waitFor({state:'visible'});assert.equal(await page.locator('#maintenance').isVisible(),true);
  await page.goto(url+'/soporte');await page.locator('#workspace').waitFor({state:'visible'});
  await page.locator('#nativeDevices a').waitFor();const nativeLink=await page.locator('#nativeDevices a').getAttribute('href');assert.ok(nativeLink.startsWith('printer-tab://support/'+fixture.device+'?server='));assert.ok(!nativeLink.includes('password')&&!nativeLink.includes('token'));
  await page.locator('summary').filter({hasText:'Definir / cambiar contraseña de soporte remoto'}).click();await page.locator('#nativeCurrent').fill('fixture-remote-only');await page.locator('#nativeSecret').fill('fixture-separate-native-password');await page.locator('#nativeRepeat').fill('fixture-separate-native-password');
  const configured=page.waitForResponse(r=>r.url().endsWith('/api/admin/remote/native-password'));await page.locator('#nativePassword button').click();assert.equal((await configured).status(),200);await page.getByText('Contraseña remota actualizada. PRINTER-TAB y Servicios conservan sus contraseñas.',{exact:true}).waitFor();assert.equal(await page.locator('#nativeSecret').inputValue(),'');
  const remoteSession=await context.request.post(url+'/api/remote/native-login',{data:{email:'fixture@example.test',password:'fixture-separate-native-password'}});assert.equal(remoteSession.status(),200);const remoteToken=(await remoteSession.json()).token;assert.equal((await context.request.get(url+'/api/admin/state',{headers:{Authorization:'Bearer '+remoteToken}})).status(),403);assert.equal((await context.request.get(url+'/api/admin/remote/native-fleet',{headers:{Authorization:'Bearer '+remoteToken}})).status(),200);
  await page.locator('summary').filter({hasText:'Credencial guardada de soporte'}).click();await page.locator('#password').fill('fixture-remote-only');await page.locator('#credentials button').first().click();
  await page.getByText('Tu credencial está guardada y protegida.',{exact:true}).waitFor();assert.equal(await page.locator('#password').inputValue(),'');
  const open=async()=>{const response=page.waitForResponse(r=>r.url().endsWith('/api/admin/remote/open')&&r.request().method()==='POST');await page.getByRole('button',{name:'Modo compatible',exact:true}).click();const result=await (await response).json();assert.ok(result.id);return result.id;};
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
  await page.locator('#adminPc').selectOption(fixture.device);await page.getByText('Enviar archivo a la PC',{exact:true}).click();
  await page.locator('#remoteFile').setInputFiles({name:'qa-transfer.txt',mimeType:'text/plain',buffer:Buffer.from('QA fixture; never executed')});
  const created=page.waitForResponse(r=>r.url().endsWith('/api/admin/remote/send-file'));await page.locator('#sendRemoteFile').click();const transfer=await (await created).json();assert.ok(transfer.id);
  const headers={Authorization:'Bearer '+fixture.token};const claimed=await context.request.post(url+'/api/pc/remote-task/claim',{headers,data:{id:transfer.id}});assert.equal(claimed.status(),200);assert.equal((await claimed.json()).payload.name,'qa-transfer.txt');
  const received=await context.request.get(url+'/api/pc/remote/file/'+transfer.id,{headers});assert.equal(await received.text(),'QA fixture; never executed');
  await context.request.post(url+'/api/pc/remote-task/finish',{headers,data:{id:transfer.id,state:'completed',result:{file:'qa-transfer.txt'},detail:'QA simulated receipt'}});
  await page.locator('#forget').click();await page.getByText('Guarda tu credencial una vez antes de conectar.',{exact:true}).waitFor();assert.deepEqual(errors,[]);
  console.log('PASS remote UI: protected credential, cleared password field, read-only, decoded frame, pointer/keyboard events, stop, forget and no browser errors.');
  const remembered=await browser.newContext(),login=await remembered.newPage();
  await login.goto(url+'/');await login.locator('#email').fill('fixture@example.test');await login.locator('#password').fill('fixture-remote-only');await login.locator('#loginForm button').click();await login.locator('#dashboard').waitFor({state:'visible'});
  const cookie=(await remembered.cookies()).find(c=>c.name==='printerTabRemember');assert.ok(cookie?.httpOnly);
  const again=await remembered.newPage();await again.goto(url+'/');await again.locator('#dashboard').waitFor({state:'visible'});await again.locator('#openRemote').waitFor({state:'visible'});
  await again.locator('#logout').click();await again.locator('#login').waitFor({state:'visible'});await remembered.close();
  console.log('PASS stable navigation and file upload: visible Remote button, Maintenance, scoped file delivery, remembered administrator in new tab and logout revocation.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
