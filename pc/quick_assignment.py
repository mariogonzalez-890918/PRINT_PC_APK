"""Atomic additive printer assignment for the console's three-step view."""
def assign(service,body):
    source=body.get('source');printers=body.get('printers');receivers=body.get('receivers')
    for values,limit in [(printers,200),(receivers,1000)]:
        if not isinstance(values,list) or not 1<=len(values)<=limit or not all(isinstance(v,str) for v in values):raise ValueError('Elige impresoras y equipos receptores.')
    printers=set(printers);receivers=set(receivers)
    with service.lock,service.db() as db:
        if not db.execute("SELECT 1 FROM devices WHERE id=? AND role='pc' AND enabled=1",(source,)).fetchone():raise ValueError('La PC de origen está desactivada o no existe.')
        for pid in printers:
            if not db.execute('SELECT 1 FROM printers WHERE id=? AND pc=?',(pid,source)).fetchone():raise ValueError('Una impresora no pertenece a la PC elegida. Actualiza la lista.')
        for device in receivers:
            if not db.execute("SELECT 1 FROM devices WHERE id=? AND enabled=1 AND role IN ('pc','tablet')",(device,)).fetchone():raise ValueError('Un equipo receptor está desactivado o no existe.')
        for pid in printers:
            db.execute('INSERT INTO printer_sharing VALUES(?,1) ON CONFLICT(printer) DO UPDATE SET enabled=1',(pid,))
            db.executemany('INSERT OR IGNORE INTO grants VALUES(?,?)',[(device,pid) for device in receivers])
    return {'ok':True,'printers':len(printers),'receivers':len(receivers)}
