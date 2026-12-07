"""Bounded GET transport using Windows TLS validation; never ignores certificate errors."""
import ctypes as C
from ctypes import wintypes as W
from email.parser import Parser
import io
import os
import socket
import ssl
import urllib.error
import urllib.parse

HOSTS={'github.com','api.github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}

def validate(url):
    p=urllib.parse.urlsplit(url)
    if any(c in url for c in '\r\n') or p.scheme!='https' or p.hostname not in HOSTS or p.username is not None or p.password is not None or p.port not in (None,443):raise ValueError('Destino HTTPS de actualización no autorizado.')
    return p

def library():
    if os.name!='nt':raise urllib.error.URLError('Windows HTTPS no está disponible.')
    dll=C.WinDLL('winhttp.dll',use_last_error=True);H=W.HANDLE;P=C.c_void_p;D=W.DWORD;S=W.LPCWSTR;B=W.BOOL
    signatures={
      'WinHttpOpen':([S,D,S,S,D],H),'WinHttpConnect':([H,S,W.WORD,D],H),
      'WinHttpOpenRequest':([H,S,S,S,S,P,D],H),'WinHttpSetOption':([H,D,P,D],B),
      'WinHttpSetTimeouts':([H,C.c_int,C.c_int,C.c_int,C.c_int],B),
      'WinHttpSendRequest':([H,S,D,P,D,D,C.c_size_t],B),'WinHttpReceiveResponse':([H,P],B),
      'WinHttpQueryHeaders':([H,D,S,P,C.POINTER(D),C.POINTER(D)],B),
      'WinHttpReadData':([H,P,D,C.POINTER(D)],B),'WinHttpCloseHandle':([H],B)}
    for name,(args,result) in signatures.items():getattr(dll,name).argtypes=args;getattr(dll,name).restype=result
    return dll

def fail():
    code=C.get_last_error()
    if code in (12037,12038,12045,12057,12169,12170,12175):reason=ssl.SSLCertVerificationError('Windows rechazó el certificado HTTPS (WinHTTP '+str(code)+').')
    elif code==12002:reason=TimeoutError('Windows HTTPS: tiempo agotado.')
    elif code==12007:reason=socket.gaierror('Windows HTTPS: DNS no disponible.')
    else:reason=OSError(code,'Windows HTTPS falló (WinHTTP '+str(code)+').')
    reason.winhttp_code=code
    raise urllib.error.URLError(reason)

def option(dll,handle,key,value):
    data=W.DWORD(value)
    if not dll.WinHttpSetOption(handle,key,C.byref(data),C.sizeof(data)):fail()

def headers(dll,request):
    status=W.DWORD();size=W.DWORD(C.sizeof(status))
    if not dll.WinHttpQueryHeaders(request,19|0x20000000,None,C.byref(status),C.byref(size),None):fail()
    size=W.DWORD();dll.WinHttpQueryHeaders(request,22,None,None,C.byref(size),None)
    if not 0<size.value<=65536:raise ValueError('Encabezados HTTPS de tamaño inválido.')
    raw=C.create_unicode_buffer(size.value//C.sizeof(C.c_wchar)+1)
    if not dll.WinHttpQueryHeaders(request,22,None,raw,C.byref(size),None):fail()
    return status.value,Parser().parsestr(raw.value.partition('\r\n')[2])

class Response:
    def __init__(self,dll,handles):self.dll=dll;self.handles=handles
    def close(self):
        for handle in reversed(self.handles):self.dll.WinHttpCloseHandle(handle)
        self.handles=[]
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def read(self,size):
        if not isinstance(size,int) or not 0<=size<=2*1024*1024:raise ValueError('Lectura HTTPS debe estar limitada a 2 MB por bloque.')
        result=[];remaining=size
        while remaining:
            count=min(remaining,65536);buffer=C.create_string_buffer(count);got=W.DWORD()
            if not self.dll.WinHttpReadData(self.handles[-1],buffer,count,C.byref(got)):fail()
            if not got.value:break
            if got.value>count:raise ValueError('Respuesta HTTPS inválida.')
            result.append(buffer.raw[:got.value]);remaining-=got.value
        return b''.join(result)

def open_url(url,timeout=30):
    dll=library()
    for hop in range(6):
        p=validate(url);handles=[]
        try:
            session=dll.WinHttpOpen('PRINTER-TAB-Windows-HTTPS',4,None,None,0)
            if not session:fail()
            handles.append(session)
            if not dll.WinHttpSetTimeouts(session,*([int(timeout*1000)]*4)):fail()
            # TLS 1.2/1.3 only; older modern Windows may only understand the TLS 1.2 flag.
            try:option(dll,session,84,0x800|0x2000)
            except urllib.error.URLError:option(dll,session,84,0x800)
            option(dll,session,88,0)  # No automatic redirects; every destination is validated below.
            connection=dll.WinHttpConnect(session,p.hostname,443,0)
            if not connection:fail()
            handles.append(connection);resource=(p.path or '/')+('?' + p.query if p.query else '')
            request=dll.WinHttpOpenRequest(connection,'GET',resource,None,None,None,0x00800000)
            if not request:fail()
            handles.append(request);option(dll,request,77,2)  # Do not automatically send Windows credentials.
            if not dll.WinHttpSendRequest(request,'Accept: */*\r\n',0xFFFFFFFF,None,0,0,0):fail()
            if not dll.WinHttpReceiveResponse(request,None):fail()
            code,info=headers(dll,request)
            if code in (301,302,303,307,308):
                target=info.get('Location')
                if not target:raise ValueError('Redirección HTTPS sin destino.')
                url=urllib.parse.urljoin(url,target);validate(url);continue
            if not 200<=code<300:raise urllib.error.HTTPError(url,code,'Windows HTTPS HTTP '+str(code),info,io.BytesIO())
            result=Response(dll,handles);handles=[];return result
        finally:
            for handle in reversed(handles):dll.WinHttpCloseHandle(handle)
    raise ValueError('Demasiadas redirecciones HTTPS.')
