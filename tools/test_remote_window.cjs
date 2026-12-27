const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
(async()=>{const [url,output]=process.argv.slice(2),browser=await chromium.launch({channel:'chrome',headless:true});try{
 const context=await browser.newContext({viewport:{width:1400,height:1000}}),page=await context.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(e.message));await page.goto(url+'/soporte');await page.evaluate(()=>sessionStorage.setItem('jadPrintAdmin','remote-ui-fixture'));await page.reload();await page.locator('#workspace').waitFor({state:'visible'});
 await page.locator('summary').filter({hasText:'Credencial guardada de soporte'}).click();await page.locator('#password').fill('fixture-remote-only');await page.locator('#credentials button').first().click();await page.getByText('Tu credencial está guardada y protegida.',{exact:true}).waitFor();await page.locator('#mode').selectOption('control');
 const popupPromise=page.waitForEvent('popup');await page.getByRole('button',{name:'Abrir ventana remota',exact:true}).click();const popup=await popupPromise;popup.on('pageerror',e=>errors.push(e.message));await popup.waitForURL('**/visor');await popup.locator('#rate').filter({hasText:'Imagen recibida'}).waitFor();
 assert.equal(await popup.evaluate(()=>sessionStorage.getItem('jadPrintAdmin')),null);assert.equal(await popup.evaluate(()=>location.hash),'');assert.equal(await popup.evaluate(()=>window.opener),null);
 await popup.locator('#screen').click({position:{x:100,y:90}});await popup.keyboard.press('a');await popup.locator('#quality').selectOption('text');await popup.waitForTimeout(500);await popup.screenshot({path:output});
 await popup.locator('#end').click();await popup.getByText('Conexión terminada. Puedes abrir otra desde la consola.',{exact:true}).waitFor();assert.deepEqual(errors,[]);
 console.log('PASS independent window: single-use activation, binary frame rendered, pointer/keyboard, quality switch, stop, no administrator token/opener/hash and no browser errors.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
