"""TI routes are dispatched only after the hub's admin authentication."""
import urllib.parse

def route(handler,method,path):
    store=handler.service.ti
    query=urllib.parse.parse_qs(urllib.parse.urlsplit(handler.path).query)
    if any(len(values)!=1 for values in query.values()):raise ValueError('Filtro repetido.')
    filters={key:values[0] for key,values in query.items()}
    endpoint=path.removeprefix('/api/admin/ti/')
    if endpoint=='services-access':
        from services_access import route as access_route
        access_route(handler,method);return
    if endpoint in ('services-status','services-preview','services-migrate','services-start','services-recover-key'):
        from unified_services import admin_route
        admin_route(handler,endpoint,method);return
    if endpoint in ('service-bridge','service-history'):
        from service_bridge import admin_route
        admin_route(handler,endpoint,method);return
    auditor=handler.principal['role']=='auditor'
    if auditor:filters['_hide_inactive']=True
    if method=='GET':
        if endpoint=='peripheral-preview':
            from peripheral_review import listing
            handler.respond({'items':[]} if auditor else listing(store));return
        if endpoint=='excluded':
            if handler.principal['role']!='administrador':raise PermissionError('Solo Administrador puede autorizar detecciones.')
            from ti_delete import excluded
            handler.respond(excluded(store,filters.get('q','')));return
        if endpoint=='import-template.xlsx':
            from ti_import import template
            handler.respond(template(store),mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');return
        elif endpoint=='qr-settings':
            from ti_qr import settings
            result=settings(store,handler.server.server_port)
        elif endpoint=='audits':
            result=store.audits()
            if auditor:
                from access_control import visible_inventory
                result['devices']=visible_inventory(handler.service,result['devices'])
        elif endpoint=='catalogs':result=store.catalogs()
        elif endpoint=='assets':result=store.listing(filters)
        elif endpoint=='selection':result=store.selection(filters)
        elif endpoint=='asset':
            result=store.detail(filters.get('id',''))
            if auditor and result['asset']['state']=='Inactivo':raise PermissionError('Artículo no disponible para este perfil.')
        elif endpoint=='reports':result=store.reports(filters)
        elif endpoint=='export.xlsx':
            handler.respond(store.excel(filters),mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');return
        else:raise ValueError('Consulta de Inventario TI inexistente.')
    elif method=='POST':
        if endpoint in ('asset-status','qr-release'):
            from ti_asset_status import change
            handler.respond(change(store,handler.body_json(),handler.principal['email'],endpoint));return
        if endpoint=='peripheral-approve':
            from peripheral_review import decide
            handler.respond(decide(store,handler.body_json(1024*1024),handler.principal['email']));return
        if endpoint=='label-batch':
            from ti_qr import label_batch
            handler.respond(label_batch(store,handler.body_json()));return
        if endpoint=='qr-blank':
            from ti_qr import blank_labels
            handler.respond(blank_labels(store,handler.body_json()));return
        if endpoint=='authorize-detection':
            if handler.principal['role']!='administrador':raise PermissionError('Solo Administrador puede autorizar detecciones.')
            from ti_delete import authorize
            handler.respond(authorize(store,handler.body_json(),handler.principal['email']));return
        if endpoint=='delete':
            from ti_delete import delete
            if handler.principal['role']!='administrador':raise PermissionError('Solo Administrador puede eliminar activos.')
            handler.respond(delete(store,handler.body_json(3*1024*1024),handler.principal['email']));return
        if endpoint in ('import-preview','import-commit'):
            from ti_import import process
            content=handler.read_body(5*1024*1024)
            result=process(store,content,handler.principal['email'],endpoint=='import-commit',handler.headers.get('X-Import-SHA256',''))
            handler.respond(result);return
        if endpoint=='sync-audits':
            handler.body_json()
            from ti_audits import sync
            sync(store);handler.respond({'ok':True});return
        from ti_qr import labels,save_settings
        if endpoint in ('labels','qr-settings'):
            result=(labels if endpoint=='labels' else save_settings)(store,handler.body_json())
            handler.respond(result);return
        operations={'catalog':store.add_catalog,'create':store.create,'edit':store.edit,'move':store.move,'maintenance':store.maintain}
        if endpoint not in operations:raise ValueError('Operación de Inventario TI inexistente.')
        body=handler.body_json()
        result=operations[endpoint](body) if endpoint=='catalog' else operations[endpoint](body,handler.principal['email'])
    else:raise ValueError('Método no admitido.')
    handler.respond(result)
