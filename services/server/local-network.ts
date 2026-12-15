import os from 'node:os';

// Explicit owner-supplied addresses are accepted only on local interfaces.
export const preferredServerAddresses=['10.82.173.226','192.178.0.220'];
const privateAddress=(ip:string)=>/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|26\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)/.test(ip);
export function localAddresses(interfaces:ReturnType<typeof os.networkInterfaces> = os.networkInterfaces()){
 return [...new Set(['127.0.0.1','localhost',...Object.values(interfaces).flat().filter(a=>a?.family==='IPv4'&&!a.internal&&(privateAddress(a.address)||preferredServerAddresses.includes(a.address))).map(a=>a!.address)])];
}
export function chooseLocalHost(hosts:string[],interfaces:ReturnType<typeof os.networkInterfaces> = os.networkInterfaces()){
 return preferredServerAddresses.find(ip=>hosts.includes(ip))
  ||Object.entries(interfaces).filter(([name])=>/zerotier/i.test(name)).flatMap(([,addresses])=>addresses||[]).find(a=>a.family==='IPv4'&&hosts.includes(a.address))?.address
  ||hosts.find(h=>/^192\.168\./.test(h))||hosts.find(h=>/^10\./.test(h))||hosts.find(h=>/^172\.(1[6-9]|2\d|3[01])\./.test(h))||'127.0.0.1';
}
