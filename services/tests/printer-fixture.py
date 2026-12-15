"""Synthetic Printer Tab instance; credentials arrive only through stdin."""
import json
from pathlib import Path
import sys
import os
sys.path.insert(0,os.environ.get('PRINTER_TAB_PC') or str(Path(__file__).resolve().parents[2]/'impresion-red'/'pc'))
from hub import Service,Server
service=Service(sys.argv[1]);credentials=json.loads(sys.stdin.readline())
if '--resume' in sys.argv:
    print(json.dumps({'serverId':service.server_id()}),flush=True)
    Server(('127.0.0.1',8765),service).serve_forever()
    sys.exit(0)
service.create_owner('printer@example.test',credentials['password'])
with service.db() as db:db.execute("INSERT OR REPLACE INTO branding VALUES('maintenance_bridge_services_port',?)",(str(credentials.get('servicesPort',8090)),))
store=service.ti;brand=store.add_catalog({'catalog':'brands','name':'QA marca'})['id'];model=store.add_catalog({'catalog':'models','brand_id':brand,'name':'QA modelo'})['id'];catalog=store.catalogs();kind=catalog['types'][0];branch=catalog['branches'][0]
ids=[]
for i,name in enumerate(['PC vinculada','Mouse vinculado','Escáner conservado']):
    equipment=next(t for t in catalog['types'] if t['name']==['Computadora de escritorio','Mouse','Escáner de documentos'][i])
    ids.append(store.create({'category_id':equipment['category_id'],'type_id':equipment['id'],'brand_id':brand,'model_id':model,'kind':'Activo inventariable','connection':'USB','state':'Operativo','branch_id':branch['id'],'area':'TI','description':name,'units':[{'serial_number':'PT-QA-'+str(i),'patrimonial_id':'PAT-QA-'+str(i)}]},'printer@example.test')['ids'][0])
print(json.dumps({'ids':ids,'serverId':service.server_id(),'branch':branch['name']}),flush=True)
Server(('127.0.0.1',8765),service).serve_forever()
