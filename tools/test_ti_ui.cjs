/* Headless, temporary-browser test against the synthetic TI server only. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const [url,output]=process.argv.slice(2),browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const context=await browser.newContext({viewport:{width:1440,height:1050}});
  await context.addInitScript(()=>sessionStorage.setItem('jadPrintAdmin','ti-ui-fixture'));
  const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url+'/ti');await page.locator('#workspace').waitFor({state:'visible'});
  const tab=async id=>page.locator('[data-tab='+id+']').click();
  await tab('catalogs');const c=page.locator('#catalogForm');
  await c.locator('[name=catalog]').selectOption('brands');await c.locator('[name=name]').fill('EPSON prueba');await c.locator('button').click();await page.getByText('Catálogo agregado.',{exact:false}).waitFor();
  await c.locator('[name=catalog]').selectOption('models');await c.locator('[name=brand_id]').selectOption({label:'EPSON prueba'});await c.locator('[name=name]').fill('TM-T20 prueba');await c.locator('[name=specifications]').fill('USB / Ethernet · 80 mm');await c.locator('button').click();
  await page.waitForFunction(()=>[...document.querySelector('#assetForm [name=brand_id]').options].some(o=>o.text==='EPSON prueba'));
  await tab('entry');const f=page.locator('#assetForm');
  await f.locator('[name=category_id]').selectOption({label:'Impresoras'});await f.locator('[name=type_id]').selectOption({label:'Impresora térmica de tickets'});await f.locator('[name=brand_id]').selectOption({label:'EPSON prueba'});
  await f.locator('[name=model_id]').selectOption({label:'TM-T20 prueba'});
  assert.equal(await f.locator('[name=specifications]').inputValue(),'USB / Ethernet · 80 mm');
  await f.locator('[name=branch_id]').selectOption({label:'EJIDOS'});await f.locator('[name=responsible]').fill('Ana de prueba');await f.locator('[name=area]').fill('Caja');await f.locator('[name=cost]').fill('1500.25');
  await page.locator('#units [name=serial_number]').fill('UI-SERIE-001');await page.locator('#addUnit').click();await page.locator('#units [name=serial_number]').nth(1).fill('UI-SERIE-002');await page.locator('#saveAsset').click();
  await page.locator('#rows tr').filter({hasText:'UI-SERIE-001'}).waitFor();assert.equal(await page.locator('#rows tr').count(),2);
  await page.locator('#rows input[type=checkbox]').first().check();await page.evaluate(()=>{window.print=()=>{window.__printedLabels=document.querySelectorAll('#labelSheet .asset-label').length;};});await page.locator('#labels').click();assert.equal(await page.evaluate(()=>window.__printedLabels),1);
  const first=page.locator('#rows tr').filter({hasText:'UI-SERIE-001'});await first.locator('button').click();await page.locator('#detail').waitFor({state:'visible'});
  await page.getByRole('button',{name:'Editar datos',exact:true}).click();await f.locator('[name=description]').fill('Impresora de caja');await f.locator('[name=reason]').fill('Completar descripción');await page.locator('#saveAsset').click();
  await page.locator('#rows tr').filter({hasText:'UI-SERIE-001'}).locator('button').click();
  await page.locator('#detail summary').filter({hasText:'Asignar, transferir'}).click();let movement=page.locator('#detail form').filter({has:page.locator('[name=action]')});
  await movement.locator('[name=responsible]').fill('Luis de prueba');await movement.locator('[name=reason]').fill('Entrega de equipo');await movement.getByRole('button',{name:'Guardar movimiento'}).click();await page.getByText('Movimiento registrado.',{exact:true}).waitFor();
  await page.locator('#detail summary').filter({hasText:'Asignar, transferir'}).click();movement=page.locator('#detail form').filter({has:page.locator('[name=action]')});await movement.locator('[name=action]').selectOption('Transferencia');await movement.locator('[name=branch_id]').selectOption({label:'SAN PABLO'});await movement.locator('[name=reason]').fill('Cambio de sucursal');await movement.getByRole('button',{name:'Guardar movimiento'}).click();await page.getByText('Movimiento registrado.',{exact:true}).waitFor();
  await page.locator('#detail summary').filter({hasText:'Registrar mantenimiento'}).click();const m=page.locator('#detail form').filter({has:page.locator('[name=service_date]')});await m.locator('[name=service_date]').fill('2025-06-01');await m.locator('[name=provider]').fill('Técnico de prueba');await m.locator('[name=description]').fill('Limpieza preventiva');await m.locator('[name=cost]').fill('120.50');await m.locator('[name=next_review]').fill('2027-06-01');await m.getByRole('button',{name:'Guardar mantenimiento'}).click();await page.getByText('Servicio registrado en el historial.',{exact:true}).waitFor();
  await page.locator('#detail summary').filter({hasText:'Asignar, transferir'}).click();movement=page.locator('#detail form').filter({has:page.locator('[name=action]')});await movement.locator('[name=action]').selectOption('Baja');await movement.locator('[name=reason]').fill('Daño irreparable');page.once('dialog',d=>d.accept());await movement.getByRole('button',{name:'Guardar movimiento'}).click();await page.getByText('Movimiento registrado.',{exact:true}).waitFor();assert.equal(await page.getByRole('button',{name:'Editar datos',exact:true}).count(),0);await page.locator('#closeDetail').click();
  await page.locator('#filters [name=state]').selectOption('Baja');await page.locator('#filters button[type=submit], #filters button:not([type])').first().click();await page.waitForFunction(()=>document.querySelector('#total').textContent.startsWith('1 unidad'));
  const downloadPromise=page.waitForEvent('download');await page.locator('#export').click();const download=await downloadPromise;await download.saveAs(output+'/ti-ui-export.xlsx');
  await page.locator('#clear').click();await page.waitForFunction(()=>document.querySelector('#total').textContent.startsWith('2 unidad'));await page.screenshot({path:output+'/ti-desktop.png',fullPage:true});
  await page.setViewportSize({width:390,height:844});await page.screenshot({path:output+'/ti-mobile.png',fullPage:true});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  await page.goto(url+'/');await page.getByRole('link',{name:'Inventario de TI →'}).waitFor({state:'visible'});
  assert.deepEqual(errors,[]);console.log('UI OK: catalog/model, 2 units, labels (no physical print), edit, assignment, transfer, maintenance, retirement, filtered Excel, mobile layout and original console.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
