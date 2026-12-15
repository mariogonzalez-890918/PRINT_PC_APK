const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os'),net=require('node:net'),{spawnSync}=require('node:child_process');
const {configure}=require('../portable/network8090.cjs');
async function fixture(fn){const home=await fs.mkdtemp(path.join(os.tmpdir(),'gmp-net-8090-'));try{await fn(home);}finally{await fs.rm(home,{recursive:true,force:true});}}
test('puerto 8090 conserva datos y claves; respalda opciones previas y es idempotente',()=>fixture(async home=>{
 await fs.mkdir(path.join(home,'data'));await fs.writeFile(path.join(home,'data/servicios.sqlite'),'datos-no-tocar');await fs.writeFile(path.join(home,'data/.clave-servidor'),'clave-no-tocar');const original=JSON.stringify({port:8088,url:'http://10.82.173.226:8088',extra:'conservar'});await fs.writeFile(path.join(home,'servidor.json'),original);
 await configure(home);const c=JSON.parse(await fs.readFile(path.join(home,'servidor.json'),'utf8'));assert.equal(c.port,8090);assert.equal(c.url,'');assert.equal(c.extra,'conservar');assert.equal(await fs.readFile(path.join(home,'data/servicios.sqlite'),'utf8'),'datos-no-tocar');assert.equal(await fs.readFile(path.join(home,'data/.clave-servidor'),'utf8'),'clave-no-tocar');const files=(await fs.readdir(home)).filter(n=>n.startsWith('servidor.json.antes-'));assert.equal(files.length,1);assert.equal(await fs.readFile(path.join(home,files[0]),'utf8'),original);await configure(home);assert.equal((await fs.readdir(home)).filter(n=>n.startsWith('servidor.json.antes-')).length,1);
}));
test('8090 ocupado no cambia configuración ni elige puertos de otros proyectos',()=>fixture(async home=>{
 const s=net.createServer();await new Promise(r=>s.listen(8090,'0.0.0.0',r));try{await assert.rejects(()=>configure(home),/8090.*ocupado/);assert.equal(await fs.access(path.join(home,'servidor.json')).then(()=>true,()=>false),false);}finally{await new Promise(r=>s.close(r));}
}));
test('instancia anterior activa exige cerrarla antes de cambiar la red',()=>fixture(async home=>{await fs.writeFile(path.join(home,'.servidor.lock'),String(process.pid));await assert.rejects(()=>configure(home),/Cierra la ventana anterior/);}));
test('política PowerShell simulada limita programa, interfaz ZeroTier y TCP 8090',()=>fixture(async home=>{
 const capture=path.join(home,'rule.json'),script=path.resolve('portable/zerotier-firewall.ps1');const q=s=>"'"+s.replaceAll("'","''")+"'";
 const wrapper=`
function Get-NetIPAddress { param($AddressFamily) [pscustomobject]@{InterfaceAlias='ZeroTier One [test]';IPAddress='10.82.173.226'} }
function Get-NetFirewallRule { param($Name,$ErrorAction) return $null }
function New-NetFirewallRule {
 [CmdletBinding(SupportsShouldProcess=$true)]param($Name,$DisplayName,$Enabled,$Direction,$Action,$Profile,$Protocol,$LocalPort,$LocalAddress,$RemoteAddress,$InterfaceAlias,$Program)
 if(!$WhatIfPreference){throw 'Solo se permiten simulaciones en esta prueba'}
 [System.IO.File]::WriteAllText(${q(capture)}, ($PSBoundParameters | ConvertTo-Json -Depth 5))
}
& ${q(script)} -ProgramPath 'C:\\MiPan\\runtime\\node.exe' -WhatIf
`;
 const file=path.join(home,'test.ps1');await fs.writeFile(file,wrapper);const p=spawnSync('powershell.exe',['-NoProfile','-ExecutionPolicy','Bypass','-File',file],{encoding:'utf8',windowsHide:true,timeout:15000});assert.equal(p.status,0,p.stdout+p.stderr);const c=JSON.parse((await fs.readFile(capture,'utf8')).replace(/^\uFEFF/,''));assert.equal(c.Name,'GrupoMiPan-Servicios-ZeroTier-8090');assert.equal(c.LocalPort,8090);assert.equal(c.Protocol,'TCP');assert.equal(c.InterfaceAlias,'ZeroTier*');assert.equal(c.RemoteAddress,'LocalSubnet');assert.deepEqual(c.LocalAddress,['10.82.173.226']);assert.equal(c.Program,'C:\\MiPan\\runtime\\node.exe');assert.equal(c.Direction,'Inbound');assert.match(p.stdout,/WHAT_IF/);
}));
