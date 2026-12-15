import {test} from 'node:test';
import assert from 'node:assert/strict';
import {matchPrinterAssets,validSerial,type RemoteAsset} from '../shared/printer-match.js';
import {reconcilePrinterFields} from '../shared/printer-reconcile.js';
const local=(id:string,details:any={})=>({id,name:'PC',branchId:'branch',branch:{name:'Cuautitlán'},active:true,details});
const remote=(id='r',more:any={}):RemoteAsset=>({id,sku:'TI-001',patrimonial_id:'PAT-01',description:'PC',branch:'CUAUTITLAN',...more});
test('relaciona identificadores, aliases y series de sucursal sin usar placeholders',()=>{
 assert.equal(matchPrinterAssets([remote()],[local('l',{sku:'TI-001'})],[])[0].localId,'l');
 assert.equal(matchPrinterAssets([remote('r',{sku:'NUEVO',aliases:['ANTERIOR']})],[local('l',{sku:'ANTERIOR'})],[])[0].localId,'l');
 assert.equal(matchPrinterAssets([remote('r',{serial_number:'Serie 123'})],[local('l',{serial:'Serie 123'})],[])[0].localId,'l');
 for(const v of ['N/A','No disponible','To Be Filled By O.E.M.','00000000',''])assert.equal(validSerial(v),false);
});
test('identidades ambiguas, repetidas y fichas por nombre requieren revisión',()=>{
 assert.equal(matchPrinterAssets([remote()],[local('a',{sku:'TI-001'}),local('b',{patrimonialId:'PAT-01'})],[])[0].status,'CONFLICTO');
 assert.ok(matchPrinterAssets([remote('r'),remote('r2')],[],[]).every(r=>r.status==='CONFLICTO'));
 assert.equal(matchPrinterAssets([remote()],[local('a')],[])[0].status,'CONFLICTO');
 assert.equal(matchPrinterAssets([remote()],[local('a')],[],{r:'a'})[0].localId,'a');
});
test('vínculos estables sobreviven cambios de SKU y no se reasignan ni duplican',()=>{
 const links=[{remoteId:'r',localId:'a'}];
 assert.equal(matchPrinterAssets([remote('r',{sku:'OTRO'})],[local('a')],links)[0].status,'VINCULADO');
 assert.equal(matchPrinterAssets([remote()],[],links)[0].status,'CONFLICTO');
 assert.equal(matchPrinterAssets([remote('r2')],[local('a',{sku:'TI-001'})],links)[0].status,'CONFLICTO');
});
test('reconciliación replica cambios independientes y bloquea cambios simultáneos del mismo campo',()=>{
 const before={name:'PC',area:'TI',active:'1',sku:'SKU'};
 const result=reconcilePrinterFields(before,before,{...before,name:'PC nueva'},{...before,area:'RH'});
 assert.deepEqual(result.toLocal,{name:'PC nueva'});assert.deepEqual(result.toRemote,{area:'RH'});assert.equal(result.conflicts.length,0);
 assert.equal(reconcilePrinterFields(before,before,{...before,area:'Producción'},{...before,area:'RH'}).conflicts.length,1);
 assert.deepEqual(reconcilePrinterFields(before,before,before,{...before,active:'0'}).toRemote,{active:'0'});
 assert.equal(reconcilePrinterFields(before,before,before,{...before,sku:'MANUAL'}).conflicts.length,1);
 const branch=reconcilePrinterFields({branch:'CUAUTITLAN'},{branch:'CUAUTITLAN'},{branch:'CUAUTITLAN'},{branch:'Cuautitlán'});assert.deepEqual(branch.toRemote,{});assert.deepEqual(branch.conflicts,[]);
});
