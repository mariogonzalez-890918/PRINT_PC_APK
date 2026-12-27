"""Separate remote-support password and narrowly scoped operator sessions."""
import hmac,secrets,time

def initialize(service):
    with service.db() as db:db.executescript('''CREATE TABLE IF NOT EXISTS native_credentials(email TEXT PRIMARY KEY,salt TEXT NOT NULL,password TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS native_sessions(token TEXT PRIMARY KEY,email TEXT NOT NULL,expires REAL NOT NULL);''')

def eligible(db,email):
    if db.execute('SELECT 1 FROM owner WHERE email=?',(email,)).fetchone():return {'email':email,'role':'administrador'}
    row=db.execute("SELECT email,role FROM staff_users WHERE email=? AND enabled=1 AND role='administrador_ti'",(email,)).fetchone()
    return dict(row) if row else None

def principal(service,token):
    from hub import digest
    with service.db() as db:
        row=db.execute('SELECT email FROM native_sessions WHERE token=? AND expires>?',(digest(token),time.time())).fetchone()
        user=eligible(db,row['email']) if row else None
    return dict(user,native_only=True) if user else None

def login(service,body):
    from hub import password_hash,digest
    email=body.get('email','');password=body.get('password','')
    if not isinstance(email,str) or not isinstance(password,str) or not 1<=len(password)<=200:raise PermissionError('Credencial de soporte remoto inválida.')
    email=email.strip().lower()
    with service.db() as db:
        row=db.execute('SELECT * FROM native_credentials WHERE email=?',(email,)).fetchone();user=eligible(db,email)
        value=password_hash(password,row['salt'] if row else '00'*16)
        if not row or not user or not hmac.compare_digest(value,row['password']):raise PermissionError('Credencial remota inválida. Es distinta de PRINTER-TAB; un administrador debe definirla en Soporte técnico de la consola.')
        token=secrets.token_urlsafe(32);db.execute('DELETE FROM native_sessions WHERE expires<?',(time.time(),));db.execute('INSERT INTO native_sessions VALUES(?,?,?)',(digest(token),email,time.time()+(30*86400 if body.get('remember') is True else 8*3600)))
    return {'token':token,'email':email,'scope':'native-support','server_id':service.server_id()}

def configure(service,user,body):
    from remote_support import password_valid
    from hub import password_hash
    if not password_valid(service,user,body.get('currentPassword')):raise PermissionError('Escribe la contraseña actual de PRINTER-TAB para definir la clave remota.')
    password=body.get('password','')
    if not isinstance(password,str) or not 8<=len(password)<=200:raise ValueError('Usa de 8 a 200 caracteres para la contraseña de soporte remoto.')
    salt=secrets.token_hex(16)
    with service.db() as db:
        db.execute('INSERT INTO native_credentials VALUES(?,?,?) ON CONFLICT(email) DO UPDATE SET salt=excluded.salt,password=excluded.password',(user['email'],salt,password_hash(password,salt)))
        db.execute('DELETE FROM native_sessions WHERE email=?',(user['email'],))
    from remote_support import manager
    manager(service).audit('','',user['email'],'native_password_changed','Se revocaron las sesiones del panel nativo de este usuario.')
    return {'ok':True,'message':'Contraseña remota actualizada. PRINTER-TAB y Servicios conservan sus contraseñas.'}

def public_route(handler,path):
    if path=='/api/remote/native-logout':
        from hub import digest
        with handler.service.db() as db:db.execute('DELETE FROM native_sessions WHERE token=?',(digest(handler.token()),))
        handler.body_json(4096);handler.respond({'ok':True});return
    body=handler.body_json(4096)
    if not handler.server.auth_allowed(handler.client_address[0]):raise PermissionError('Espera un minuto antes de volver a entrar al soporte remoto.')
    try:result=login(handler.service,body)
    except PermissionError:handler.server.auth_failure(handler.client_address[0]);raise
    handler.respond(result)
