"""Server-side roles, preserving the owner's existing two-column sessions table."""
import hmac
import re
import secrets
import time

ROLES={'auditor':'Auditor','sistemas':'Sistemas','administrador':'Superadministrador','administrador_ti':'Administrador'}

def initialize(service):
    with service.db() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS staff_users(email TEXT PRIMARY KEY,name TEXT NOT NULL,role TEXT NOT NULL,salt TEXT NOT NULL,password TEXT NOT NULL,enabled INTEGER NOT NULL DEFAULT 1,updated REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS staff_sessions(token TEXT PRIMARY KEY,email TEXT NOT NULL);
        ''')

def principal(service,token):
    from hub import digest
    with service.db() as db:
        row=db.execute('''SELECT s.token,m.email AS staff_email,u.name,u.role,u.enabled
            FROM sessions s LEFT JOIN staff_sessions m ON m.token=s.token
            LEFT JOIN staff_users u ON u.email=m.email WHERE s.token=? AND s.expires>?''',(digest(token),time.time())).fetchone()
        if not row:return None
        if row['staff_email'] is None:
            owner=db.execute('SELECT email FROM owner').fetchone()
            return {'email':owner[0],'name':'Administrador principal','role':'administrador'} if owner else None
        if not row['enabled'] or row['role'] not in ('auditor','sistemas','administrador_ti'):return None
        return {'email':row['staff_email'],'name':row['name'],'role':row['role']}

def login(service,email,password,remember=False):
    from hub import digest,password_hash
    email=str(email).strip().lower();password=str(password)[:500]
    with service.lock,service.db() as db:
        owner=db.execute('SELECT * FROM owner WHERE email=?',(email,)).fetchone()
        staff=None if owner else db.execute('SELECT * FROM staff_users WHERE email=? AND enabled=1',(email,)).fetchone()
        row=owner or staff
        if not row or not hmac.compare_digest(password_hash(password,row['salt']),row['password']):
            time.sleep(1);raise PermissionError('Correo o contraseña incorrectos.')
        token=secrets.token_urlsafe(32);key=digest(token)
        db.execute('DELETE FROM sessions WHERE expires<?',(time.time(),))
        db.execute('DELETE FROM staff_sessions WHERE token NOT IN (SELECT token FROM sessions)')
        db.execute('INSERT INTO sessions VALUES(?,?)',(key,time.time()+(30*86400 if remember is True else 8*3600)))
        if staff:db.execute('INSERT INTO staff_sessions VALUES(?,?)',(key,email))
        role=staff['role'] if staff else 'administrador'
    return {'token':token,'role':role,'email':email}

def users(service):
    with service.db() as db:
        items=[dict(r) for r in db.execute('SELECT email,name,role,enabled,updated FROM staff_users ORDER BY name,email')]
    return {'users':items,'owner':service.owner_email(),'roles':{'auditor':'Auditor: inventario de solo lectura','sistemas':'Sistemas: gestión sin eliminaciones ni bajas','administrador_ti':'Administrador: gestión y activación de equipos por QR'}}

def save_user(service,b):
    from hub import password_hash
    from ti_inventory import text
    email=text(b.get('email',''),'Correo',200,True).lower();name=text(b.get('name',''),'Nombre',120,True)
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):raise ValueError('Correo inválido.')
    if email==service.owner_email():raise ValueError('La cuenta administradora principal se conserva; usa Personalización para su contraseña.')
    role=b.get('role');enabled=b.get('enabled',True);op=b.get('operation','create');password=b.get('password','')
    if role not in ('auditor','sistemas','administrador_ti') or not isinstance(enabled,bool) or op not in ('create','update'):raise ValueError('Perfil u operación inválidos.')
    if not isinstance(password,str) or (password and not 4<=len(password)<=200) or op=='create' and not password:raise ValueError('La contraseña debe tener de 4 a 200 caracteres.')
    with service.lock,service.db() as db:
        existing=db.execute('SELECT 1 FROM staff_users WHERE email=?',(email,)).fetchone()
        if op=='create' and existing:raise ValueError('Ya existe un usuario con ese correo.')
        if op=='update' and not existing:raise ValueError('Usuario inexistente.')
        if op=='create':
            salt=secrets.token_hex(16);db.execute('INSERT INTO staff_users VALUES(?,?,?,?,?,?,?)',(email,name,role,salt,password_hash(password,salt),int(enabled),time.time()))
        else:
            db.execute('UPDATE staff_users SET name=?,role=?,enabled=?,updated=? WHERE email=?',(name,role,int(enabled),time.time(),email))
            if password:
                salt=secrets.token_hex(16);db.execute('UPDATE staff_users SET salt=?,password=? WHERE email=?',(salt,password_hash(password,salt),email))
            # Revocation and role/password changes invalidate existing staff sessions.
            db.execute('DELETE FROM sessions WHERE token IN (SELECT token FROM staff_sessions WHERE email=?)',(email,))
    return {'ok':True}

def reject(handler,message):
    # Consume a small denied body so Windows clients receive HTTP 403, not a TCP reset.
    if getattr(handler,'_json_body',None) is None:
        try:
            length=int(handler.headers.get('Content-Length','0'))
            if 0<length<=128*1024 and not handler.headers.get('Transfer-Encoding'):handler.read_body(128*1024)
            elif length or handler.headers.get('Transfer-Encoding'):handler.close_connection=True
        except (ValueError,TimeoutError):handler.close_connection=True
    raise PermissionError(message)

def authorize(handler,method,path):
    user=principal(handler.service,handler.token())
    if not user:reject(handler,'Inicia sesión para continuar.')
    handler.principal=user;role=user['role']
    if role=='administrador':return user
    if method=='GET' and path=='/api/admin/me':return user
    if role=='administrador_ti' and path.startswith('/api/admin/remote/'):return user
    if role in ('sistemas','administrador_ti') and method=='POST' and path=='/api/admin/quick-assignment':return user
    reads={'/api/admin/ti/'+p for p in ('catalogs','assets','selection','asset','reports','export.xlsx','audits','peripheral-preview','service-bridge','service-history')}
    reads.update(('/api/admin/inventory','/api/admin/inventory.xlsx','/api/admin/ti/services-status'))
    if method=='GET' and path in reads:return user
    if role=='auditor':reject(handler,'El perfil Auditor solo puede consultar el inventario y sus reportes.')
    if method=='GET' and path in ('/api/admin/state','/api/admin/updates','/api/admin/network-addresses','/api/admin/ti/qr-settings','/api/admin/ti/import-template.xlsx'):return user
    writes={'/api/admin/ti/'+p for p in ('catalog','create','edit','move','maintenance','labels','label-batch','qr-blank','sync-audits','import-preview','import-commit','peripheral-approve','asset-status','qr-release')}
    writes.update('/api/admin/'+p for p in ('device/branch','inventory/request','register-pc','code','device','printer-sharing','grants'))
    if method=='POST' and path in writes:
        if path=='/api/admin/ti/qr-release' and role!='administrador_ti':reject(handler,'Solo Administrador o Superadministrador puede liberar QR.')
        if path=='/api/admin/ti/move' and handler.body_json().get('action')=='Baja':reject(handler,'Sistemas no puede dar de baja activos.')
        if path=='/api/admin/device' and not handler.body_json().get('enabled'):reject(handler,'Sistemas no puede desactivar equipos.')
        return user
    reject(handler,'Esta operación está reservada al Administrador. Sistemas no puede eliminar ni restablecer datos.')

def capabilities(user):
    role=user['role']
    return dict(user,role_label=ROLES[role],can_edit_inventory=role!='auditor',can_activate=role in ('administrador','administrador_ti'),can_delete=role=='administrador',can_manage_users=role=='administrador',can_backup=role=='administrador')


def can_activate(db,actor):
    return bool(db.execute('SELECT 1 FROM owner WHERE email=?',(actor,)).fetchone() or db.execute("SELECT 1 FROM staff_users WHERE email=? AND enabled=1 AND role='administrador_ti'",(actor,)).fetchone())

def visible_inventory(service,items):
    with service.db() as db:
        hidden={r[0] for r in db.execute("SELECT l.device FROM ti_audit_links l JOIN ti_assets a ON a.id=l.asset_id WHERE a.state='Inactivo'")}
    return [r for r in items if r['id'] not in hidden]
