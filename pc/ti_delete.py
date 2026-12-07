"""Administrator-only inventory deletion; no user-entered reason required."""
from ti_inventory import now

def initialize(store):
    with store.db() as db:db.executescript('''
    CREATE TABLE IF NOT EXISTS ti_excluded_sources(device TEXT PRIMARY KEY,deleted_at TEXT NOT NULL,actor TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS ti_deletions(asset_id TEXT PRIMARY KEY,sku TEXT NOT NULL,deleted_at TEXT NOT NULL,actor TEXT NOT NULL);
    ''')

def delete(store,body,actor):
    ids=body.get('ids')
    if body.get('confirm') is not True:raise ValueError('Confirma la eliminación de los activos seleccionados.')
    if not isinstance(ids,list) or not 1<=len(ids)<=50000 or not all(isinstance(i,str) and len(i)==36 for i in ids):raise ValueError('Selecciona entre 1 y 50,000 activos.')
    ids=list(dict.fromkeys(ids));stamp=now()
    with store.db() as db:
        assets=[store.row(db,ident) for ident in ids]
        for asset in assets:
            ident=asset['id']
            for source in db.execute('SELECT device FROM ti_audit_links WHERE asset_id=?',(ident,)).fetchall():
                db.execute('INSERT OR REPLACE INTO ti_excluded_sources VALUES(?,?,?)',(source['device'],stamp,actor))
            # Keep original device audits/print permissions; remove this asset and its dependents.
            for table in ('ti_qr_tokens','ti_sku_aliases','ti_maintenance','ti_events','ti_audit_links'):
                db.execute('DELETE FROM '+table+' WHERE asset_id=?',(ident,))
            db.execute('INSERT INTO ti_deletions VALUES(?,?,?,?)',(ident,asset['sku'],stamp,actor))
            db.execute('DELETE FROM ti_assets WHERE id=?',(ident,))
    return {'deleted':len(ids)}
