"""Explicit allowlisted Windows administration. Never accepts shell commands."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import subprocess

def computer_name():
    api=ctypes.WinDLL('kernel32',use_last_error=True)
    api.GetComputerNameW.argtypes=[wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)];api.GetComputerNameW.restype=wintypes.BOOL
    buffer=ctypes.create_unicode_buffer(256);size=wintypes.DWORD(256)
    if not api.GetComputerNameW(buffer,ctypes.byref(size)):raise ValueError('No se pudo identificar la computadora local.')
    return buffer.value

def local_users():
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\ProductOptions') as key:
        if winreg.QueryValueEx(key,'ProductType')[0]=='LanmanNT':raise ValueError('No se cambian contraseñas de dominio ni de controladores de dominio.')
    class User(ctypes.Structure):_fields_=[('name',wintypes.LPWSTR)]
    api=ctypes.WinDLL('netapi32');buffer=ctypes.c_void_p();read=wintypes.DWORD();total=wintypes.DWORD();resume=wintypes.DWORD()
    api.NetUserEnum.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.POINTER(ctypes.c_void_p),wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD)]
    api.NetApiBufferFree.argtypes=[ctypes.c_void_p]
    result=api.NetUserEnum(None,0,2,ctypes.byref(buffer),65536,ctypes.byref(read),ctypes.byref(total),ctypes.byref(resume))
    if result not in (0,234):raise ValueError('Windows no pudo consultar usuarios locales. Código '+str(result))
    try:return [ctypes.cast(buffer,ctypes.POINTER(User))[n].name for n in range(min(read.value,100))]
    finally:api.NetApiBufferFree(buffer)

def execute(action,payload):
    if action=='users':return 'completed','Usuarios locales consultados.',{'users':local_users()}
    if action in ('restart','shutdown','cancel_shutdown'):
        system=Path(os.environ['SystemRoot'])/'System32'/'shutdown.exe'
        args=[str(system),'/a'] if action=='cancel_shutdown' else [str(system),'/r' if action=='restart' else '/s','/t','60','/c','PRINTER-TAB: operación solicitada por el administrador.']
        outcome=subprocess.run(args,capture_output=True,timeout=12,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if outcome.returncode:raise ValueError('Windows rechazó la operación. Verifica permisos de administrador o si hay un apagado programado.')
        return 'submitted','Windows recibió la cancelación.' if action=='cancel_shutdown' else 'Windows recibió la operación, programada en 60 segundos.',{}
    if action=='password':
        name=payload['username']
        if name.casefold() not in {n.casefold() for n in local_users()}:raise ValueError('La cuenta seleccionada no es una cuenta local disponible.')
        api=ctypes.WinDLL('netapi32');api.NetUserChangePassword.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.LPCWSTR]
        result=api.NetUserChangePassword('\\\\'+computer_name(),name,payload['currentPassword'],payload['newPassword'])
        if result:raise ValueError('Windows rechazó el cambio: comprueba la contraseña actual y la política de contraseñas. Código '+str(result))
        return 'completed','Contraseña de la cuenta local de Windows actualizada.',{}
    raise ValueError('Operación no permitida.')
