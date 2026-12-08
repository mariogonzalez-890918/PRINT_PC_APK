"""Run the headless browser against a temporary synthetic server, never user data."""
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from hub import Service,Server,digest

root=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(root/'tools/prepare_qr_test.py')],check=True)
with tempfile.TemporaryDirectory(prefix='printer-tab-ti-ui-') as folder:
    service=Service(folder);service.create_owner('demo@example.test','1234')
    with service.db() as db:db.execute('INSERT INTO sessions VALUES(?,?)',(digest('ti-ui-fixture'),time.time()+600))
    fixture=service.register_pc('AUDIT-PC',['bixo fixture'])
    from ti_import import template,COLUMNS
    from openpyxl import load_workbook
    import io
    book=load_workbook(io.BytesIO(template(service.ti)));values=dict(category='Periféricos',equipment_type='Mouse',brand='Marca importada',model='Modelo importado',description='Mouse importado UI',serial_number='IMPORT-UI-001',branch='EJIDOS',state='En stock por asignarse')
    for col,(key,_) in enumerate(COLUMNS,1):book['Importar'].cell(2,col,values.get(key,''))
    book.save(root/'.build/ti-import-ui.xlsx')
    server=Server(('127.0.0.1',0),service);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        if '--qr-only' not in sys.argv:
            result=subprocess.run(['node',str(root/'tools/test_ti_ui.cjs'),'http://127.0.0.1:'+str(server.server_port),str(root/'.build'),fixture['token']],timeout=180,cwd=root)
            if result.returncode:raise SystemExit(result.returncode)
        result=subprocess.run(['node',str(root/'tools/test_qr_lifecycle_ui.cjs'),'http://127.0.0.1:'+str(server.server_port),str(root/'.build')],timeout=180,cwd=root)
        if result.returncode:raise SystemExit(result.returncode)
    finally:server.shutdown();server.server_close();thread.join(3)
