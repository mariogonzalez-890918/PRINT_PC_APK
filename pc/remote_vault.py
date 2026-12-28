"""Windows DPAPI, CurrentUser scope. No portable/plaintext password fallback."""
import base64
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path


class Blob(ctypes.Structure):
    _fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_ubyte))]


def protect(content,entropy,decrypt=False,machine=False):
    if os.name!='nt':raise ValueError('Guardar credenciales de soporte requiere un servidor Windows.')
    crypt=ctypes.WinDLL('crypt32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    source=ctypes.create_string_buffer(content);extra=ctypes.create_string_buffer(entropy)
    incoming=Blob(len(content),ctypes.cast(source,ctypes.POINTER(ctypes.c_ubyte)))
    optional=Blob(len(entropy),ctypes.cast(extra,ctypes.POINTER(ctypes.c_ubyte)));out=Blob()
    function=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    function.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    function.restype=wintypes.BOOL
    kernel.LocalFree.argtypes=[ctypes.c_void_p];kernel.LocalFree.restype=ctypes.c_void_p
    flags=1|(4 if machine and not decrypt else 0)
    if not function(ctypes.byref(incoming),None,ctypes.byref(optional),None,None,flags,ctypes.byref(out)):
        raise ValueError('Windows no pudo abrir la credencial protegida. Vuelve a guardarla con el usuario que ejecuta este servidor.')
    try:return ctypes.string_at(out.data,out.size)
    finally:kernel.LocalFree(ctypes.cast(out.data,ctypes.c_void_p))


class Vault:
    def __init__(self,service):
        self.path=Path(service.home)/'remote-credentials.json'
        self.entropy=('PRINTER-TAB Remote '+service.server_id()).encode()

    def entries(self):
        try:
            value=json.loads(self.path.read_text('utf-8'))
            return value if isinstance(value,dict) else {}
        except FileNotFoundError:return {}
        except (ValueError,OSError):raise ValueError('No se pudo leer la bóveda de soporte; vuelve a guardar la credencial.') from None

    def write(self,entries):
        from agent import atomic_json
        atomic_json(self.path,entries)

    def save(self,email,password):
        sealed=base64.b64encode(protect(password.encode('utf-8'),self.entropy)).decode('ascii')
        entries=self.entries();entries[email]=sealed;self.write(entries)

    def read(self,email):
        encoded=self.entries().get(email)
        if not encoded:return None
        try:return protect(base64.b64decode(encoded,validate=True),self.entropy,True).decode('utf-8')
        except (ValueError,UnicodeError,TypeError):raise ValueError('La credencial guardada no pertenece a este usuario Windows o servidor. Vuelve a guardarla.') from None

    def forget(self,email):
        entries=self.entries();entries.pop(email,None);self.write(entries)
