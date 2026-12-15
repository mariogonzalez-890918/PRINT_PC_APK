import net from 'node:net';
import {spawn} from 'node:child_process';
const probe=net.createServer();await new Promise(r=>probe.listen(0,'0.0.0.0',r));const port=probe.address().port;await new Promise(r=>probe.close(r));
const child=spawn(process.execPath,['--disable-warning=ExperimentalWarning','tests/standalone.mjs','--8090',...process.argv.slice(2)],{env:{...process.env,GMP_TEST_PORT:String(port)},stdio:'inherit',windowsHide:true});
process.exitCode=await new Promise((r,j)=>{child.on('exit',r);child.on('error',j);});
