import {matchKey} from './printer-match.js';
export function reconcilePrinterFields(beforeRemote:Record<string,string>,beforeLocal:Record<string,string>,remote:Record<string,string>,local:Record<string,string>){
 const toLocal:Record<string,string>={},toRemote:Record<string,string>={},conflicts:{field:string;printer:string;services:string}[]=[];
 for(const key of Object.keys(remote)){
  // The two catalogs may spell the same branch with different accents/case.
  if(key==='branch'&&matchKey(remote[key])===matchKey(local[key]))continue;
  const rc=remote[key]!==beforeRemote[key],lc=local[key]!==beforeLocal[key];
  if(!rc&&!lc)continue;
  if(rc&&lc&&remote[key]!==local[key]||lc&&['sku','nextReview'].includes(key)&&remote[key]!==local[key]){conflicts.push({field:key,printer:remote[key],services:local[key]});continue;}
  if(rc)toLocal[key]=remote[key];else if(lc&&remote[key]!==local[key])toRemote[key]=local[key];
 }
 return {toLocal,toRemote,conflicts};
}
