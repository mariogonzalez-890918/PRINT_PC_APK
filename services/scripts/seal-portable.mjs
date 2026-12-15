import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {build} from 'esbuild';
import {inject} from 'postject';
export async function sealPortable(archive=path.resolve('tmp/portable-payload.tgz'),temp=path.resolve('tmp'),release=path.resolve('release'),{standalone=false,network8090=false}={}){
 const prefix=network8090?'network8090':standalone?'standalone':'portable',launcher=path.join(temp,prefix+'-launcher.cjs'),blob=path.join(temp,prefix+'.blob'),config=path.join(temp,prefix+'-sea.json');
 await build({entryPoints:[network8090?'portable/launcher8090.cjs':standalone?'portable/standalone-launcher.cjs':'portable/launcher.cjs'],outfile:launcher,bundle:true,platform:'node',format:'cjs',define:network8090?{GMP_ZT_FIREWALL_SCRIPT:JSON.stringify(await fs.readFile('portable/zerotier-firewall.ps1','utf8'))}:{}});
 await fs.writeFile(config,JSON.stringify({main:launcher,output:blob,disableExperimentalSEAWarning:true,assets:{application:archive}}));
 const r=spawnSync(process.execPath,['--experimental-sea-config',config],{encoding:'utf8'});if(r.status!==0)throw new Error('No se pudo generar el ejecutable: '+r.stderr);
 const exe=path.join(release,network8090?'MiPan-Servicios-8090.exe':standalone?'MiPan-Servicios-Portable.exe':'Servicios-GrupoMiPan.exe'),binary=await fs.readFile(process.execPath),pe=binary.readUInt32LE(0x3c),opt=pe+24,cert=opt+(binary.readUInt16LE(opt)===0x20b?112:96)+32;
 binary.writeUInt32LE(0,cert);binary.writeUInt32LE(0,cert+4);await fs.writeFile(exe,binary);await inject(exe,'NODE_SEA_BLOB',await fs.readFile(blob),{sentinelFuse:'NODE_SEA_FUSE_fce680ab2cc467b6e072b8b5df1996b2'});
 await fs.copyFile(network8090?'docs/INVENTARIO-RESPALDOS-8090.md':standalone?'portable/LEEME-NUEVO.md':'portable/LEEME.md',path.join(release,network8090?'LEEME-INVENTARIO-RESPALDOS-8090.md':standalone?'LEEME-NUEVO-PORTABLE.md':'LEEME-PORTABLE.md'));console.log('LISTO: '+exe);
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url))await sealPortable();
