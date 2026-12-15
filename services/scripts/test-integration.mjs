import {spawnSync} from 'node:child_process';
const result=spawnSync(process.execPath,['node_modules/tsx/dist/cli.mjs','tests/integration.ts'],{env:process.env,encoding:'utf8',timeout:300000,maxBuffer:10*1024*1024});
process.stdout.write(result.stdout||'');process.stderr.write(result.stderr||'');
if(result.error)console.error(result.error.message);
if(result.status!==0||!result.stdout?.includes('PASS:')){console.error('La suite de integración no completó todas sus comprobaciones.');process.exit(1);}
