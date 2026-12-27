"""Account-authorized directory for native LAN/VPN support. No desktop relay."""
import ipaddress,json,re,time
from remote_vault import protect

def initialize(service):
    with service.db() as db:db.execute('CREATE TABLE IF NOT EXISTS native_endpoints(device TEXT PRIMARY KEY,addresses TEXT NOT NULL,secret BLOB NOT NULL,version TEXT NOT NULL,updated REAL NOT NULL)')

def addresses(raw):
    if not isinstance(raw,list) or not 1<=len(raw)<=8:raise ValueError('Indica de 1 a 8 direcciones LAN/VPN de este equipo.')
    result=[]
    for value in raw:
        try:ip=ipaddress.IPv4Address(value)
        except (ValueError,TypeError):raise ValueError('Dirección IPv4 de soporte inválida.') from None
        if ip.is_loopback or ip.is_unspecified or ip.is_multicast or ip.is_link_local or str(ip)=='255.255.255.255':raise ValueError('Usa una dirección LAN o VPN alcanzable.')
        if str(ip) not in result:result.append(str(ip))
    return result

class Directory:
    def __init__(self,support):
        self.support=support;self.service=support.service;self.entropy=support.vault.entropy+b'-native-endpoints'
        initialize(self.service)
    def register(self,device,body):
        ips=addresses(body.get('addresses'));password=body.get('password');version=body.get('version','')
        if not isinstance(password,str) or not 12<=len(password)<=128 or any(ord(c)<32 for c in password):raise ValueError('La contraseña del componente debe tener de 12 a 128 caracteres.')
        if not isinstance(version,str) or len(version)>40:raise ValueError('Versión del componente inválida.')
        with self.service.db() as db:
            existing=db.execute('SELECT * FROM native_endpoints WHERE device=?',(device,)).fetchone()
            # Registration cannot rotate a known secret silently from a stolen device token.
            if existing and protect(existing['secret'],self.entropy,True).decode()!=password:raise ValueError('El equipo ya tiene otra credencial de soporte. Un administrador debe retirar su registro anterior.')
            sealed=protect(password.encode(),self.entropy)
            db.execute('INSERT INTO native_endpoints VALUES(?,?,?,?,?) ON CONFLICT(device) DO UPDATE SET addresses=excluded.addresses,version=excluded.version,updated=excluded.updated',(device,json.dumps(ips),sealed,version,time.time()))
        return {'ok':True}
    def fleet(self):
        with self.service.db() as db:rows=[dict(r) for r in db.execute("SELECT d.id,d.name,d.role,d.branch,d.area,d.enabled,d.seen,n.addresses,n.version,n.updated FROM devices d LEFT JOIN native_endpoints n ON n.device=d.id ORDER BY d.branch,d.name")]
        for row in rows:
            row['addresses']=json.loads(row['addresses'] or '[]');row['native_ready']=bool(row['enabled'] and row['addresses'])
        return {'devices':rows,'server_id':self.service.server_id(),'provider':'RustDesk directo LAN/VPN'}
    def connect(self,user,device,files=False):
        with self.service.db() as db:row=db.execute('SELECT n.*,d.enabled,d.name FROM native_endpoints n JOIN devices d ON d.id=n.device WHERE n.device=?',(device,)).fetchone()
        if not row or not row['enabled']:raise ValueError('Prepara primero el soporte nativo de este equipo.')
        self.support.audit('',device,user['email'],'native_files' if files else 'native_open','Autorización para abrir el componente nativo LAN/VPN; no confirma conexión.')
        return {'device':device,'name':row['name'],'addresses':addresses(json.loads(row['addresses'])),'password':protect(row['secret'],self.entropy,True).decode(),'files':files,'port':21118}
    def remove(self,user,device):
        with self.service.db() as db:db.execute('DELETE FROM native_endpoints WHERE device=?',(device,))
        self.support.audit('',device,user['email'],'native_removed','Directorio retirado; desactiva también el componente en el equipo para cortar accesos conocidos.')
        return {'ok':True}

def directory(service):
    from remote_support import manager
    support=manager(service)
    with support.lock:
        if not hasattr(support,'native_directory'):support.native_directory=Directory(support)
        return support.native_directory

def route(handler,method,path):
    service=handler.service;book=directory(service)
    if path=='/api/client/native-register' and method=='POST':
        body=handler.body_json(8192);device=service.device(handler.token())['id'];result=book.register(device,body)
    else:
        user=handler.principal
        if not user or user['role'] not in ('administrador','administrador_ti'):
            from access_control import reject
            reject(handler,'Solo los administradores de TI pueden iniciar soporte.')
        if method=='GET' and path.endswith('native-fleet'):result=book.fleet()
        elif method=='POST' and path.endswith('native-open'):
            body=handler.body_json(4096);result=book.connect(user,body.get('device'),body.get('files') is True)
        elif method=='POST' and path.endswith('native-remove'):result=book.remove(user,handler.body_json(4096).get('device'))
        else:raise ValueError('Operación de soporte nativo inválida.')
    handler.respond(result)
