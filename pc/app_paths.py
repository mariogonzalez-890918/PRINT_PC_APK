"""Current-user data paths, with conservative recovery of double-encoded accents."""
import os
from pathlib import Path

def _environment():
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        get=ctypes.WinDLL('kernel32',use_last_error=True).GetEnvironmentVariableW
        get.argtypes=[wintypes.LPCWSTR,wintypes.LPWSTR,wintypes.DWORD];get.restype=wintypes.DWORD
        length=get('LOCALAPPDATA',None,0)
        if length:
            buffer=ctypes.create_unicode_buffer(length)
            result=get('LOCALAPPDATA',buffer,length)
            if 0<result<length:return buffer.value
    return os.environ.get('LOCALAPPDATA','')

def _known_folder():
    if os.name!='nt':return None
    import ctypes
    from ctypes import wintypes
    get=ctypes.WinDLL('shell32').SHGetFolderPathW
    get.argtypes=[wintypes.HWND,ctypes.c_int,wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR];get.restype=ctypes.c_long
    buffer=ctypes.create_unicode_buffer(32768)
    if get(None,0x1c,None,0,buffer)==0 and buffer.value:return Path(buffer.value)
    return None

def local_app_data():
    raw=_environment()
    if not raw:
        known=_known_folder()
        if known:return known
        if os.name=='nt':raise ValueError('Windows no informó la carpeta de datos de este usuario.')
        return Path('.')
    candidate=Path(raw)
    if os.name=='nt' and not candidate.is_absolute():
        raise ValueError('LOCALAPPDATA debe indicar una carpeta absoluta de este usuario.')
    # Never reinterpret an existing folder or switch to another profile/temporary DB.
    if candidate.exists():return candidate
    if any(ord(c)>127 for c in raw):
        for encoding in ('latin1','cp1252'):
            try:repaired=Path(raw.encode(encoding).decode('utf-8'))
            except (UnicodeError,ValueError):continue
            if repaired==candidate:continue
            known=_known_folder()
            if known and os.path.normcase(str(repaired))==os.path.normcase(str(known)) and known.exists():return known
    return candidate

def data_home():return local_app_data()/'JADPrint'
