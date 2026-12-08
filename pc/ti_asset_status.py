"""Explicit asset state and reusable QR controls, with optimistic locking."""
from ti_inventory import now
from access_control import can_activate

def change(store,body,actor,action):
    with store.db() as db:
        old=store.row(db,body.get('id'));store.version(old,body)
        if action=='qr-release':
            if not can_activate(db,actor):raise PermissionError('Solo Administrador o Superadministrador puede liberar un QR.')
            count=db.execute('SELECT count(*) FROM ti_qr_tokens WHERE asset_id=?',(old['id'],)).fetchone()[0]
            from ti_qr_lifecycle import suspend
            suspend(db,old['id'],actor,detach=True)
            db.execute('UPDATE ti_assets SET version=version+1,updated_at=? WHERE id=?',(now(),old['id']))
            store.event(db,old['id'],'Liberar QR','Etiquetas suspendidas y libres para reasignación autorizada.',actor,old,store.row(db,old['id']))
            return {'ok':True,'released':count}
        if body.get('state') not in ('Activo','Inactivo'):raise ValueError('Selecciona Activo o Inactivo.')
        return store.edit(dict(old,state=body['state'],cost=str(old['cost_cents']/100),reason='Cambio de estado desde inventario'),actor,db=db)
