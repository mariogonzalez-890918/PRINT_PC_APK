"""TI routes are dispatched only after the hub's admin authentication."""
import urllib.parse

def route(handler,method,path):
    store=handler.service.ti
    query=urllib.parse.parse_qs(urllib.parse.urlsplit(handler.path).query)
    if any(len(values)!=1 for values in query.values()):raise ValueError('Filtro repetido.')
    filters={key:values[0] for key,values in query.items()}
    endpoint=path.removeprefix('/api/admin/ti/')
    if method=='GET':
        if endpoint=='qr-settings':
            from ti_qr import settings
            result=settings(store,handler.server.server_port)
        elif endpoint=='audits':result=store.audits()
        elif endpoint=='catalogs':result=store.catalogs()
        elif endpoint=='assets':result=store.listing(filters)
        elif endpoint=='selection':result=store.selection(filters)
        elif endpoint=='asset':result=store.detail(filters.get('id',''))
        elif endpoint=='reports':result=store.reports(filters)
        elif endpoint=='export.xlsx':
            handler.respond(store.excel(filters),mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');return
        else:raise ValueError('Consulta de Inventario TI inexistente.')
    elif method=='POST':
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
        result=operations[endpoint](body) if endpoint=='catalog' else operations[endpoint](body,handler.service.owner_email())
    else:raise ValueError('Método no admitido.')
    handler.respond(result)
