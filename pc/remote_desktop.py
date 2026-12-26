"""Windows interactive desktop only. Imported lazily; never captures at import."""
import ctypes
from ctypes import wintypes
import io

ULONG_PTR=ctypes.c_size_t
class MouseInput(ctypes.Structure):
    _fields_=[('dx',wintypes.LONG),('dy',wintypes.LONG),('mouseData',wintypes.DWORD),('flags',wintypes.DWORD),('time',wintypes.DWORD),('extra',ULONG_PTR)]
class KeyInput(ctypes.Structure):
    _fields_=[('vk',wintypes.WORD),('scan',wintypes.WORD),('flags',wintypes.DWORD),('time',wintypes.DWORD),('extra',ULONG_PTR)]
class HardwareInput(ctypes.Structure):
    _fields_=[('msg',wintypes.DWORD),('low',wintypes.WORD),('high',wintypes.WORD)]
class InputUnion(ctypes.Union):_fields_=[('mouse',MouseInput),('key',KeyInput),('hardware',HardwareInput)]
class Input(ctypes.Structure):_fields_=[('type',wintypes.DWORD),('value',InputUnion)]

VK={'Enter':13,'Backspace':8,'Tab':9,'Escape':27,'Space':32,'Delete':46,'Insert':45,'Home':36,'End':35,'PageUp':33,'PageDown':34,'ArrowLeft':37,'ArrowUp':38,'ArrowRight':39,'ArrowDown':40,'ShiftLeft':160,'ShiftRight':161,'ControlLeft':162,'ControlRight':163,'AltLeft':164,'AltRight':165,'MetaLeft':91,'MetaRight':92,'CapsLock':20}
VK.update({key:ord(key) for key in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'})
VK.update({'F'+str(n):111+n for n in range(1,13)})
EXTENDED={'Delete','Insert','Home','End','PageUp','PageDown','ArrowLeft','ArrowUp','ArrowRight','ArrowDown','ControlRight','AltRight','MetaLeft','MetaRight'}

class WindowsDesktop:
    def __init__(self):
        self.user=ctypes.WinDLL('user32',use_last_error=True)
        self.user.SendInput.argtypes=[wintypes.UINT,ctypes.POINTER(Input),ctypes.c_int];self.user.SendInput.restype=wintypes.UINT
        self.keys=set();self.buttons=set()
        try:self.user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError,OSError):pass

    def send(self,value):
        if self.user.SendInput(1,ctypes.byref(value),ctypes.sizeof(Input))!=1:raise RuntimeError('Windows no permite controlar esta pantalla o aplicación elevada.')

    def capture(self,profile='fast'):
        from PIL import ImageGrab
        image=ImageGrab.grab(all_screens=True)
        if image.width<1 or image.height<1:raise RuntimeError('No hay un escritorio interactivo disponible.')
        image.thumbnail((1600,1000) if profile=='text' else (1280,800))
        output=io.BytesIO();image.convert('RGB').save(output,'JPEG',quality=70 if profile=='text' else 55)
        return output.getvalue()

    def apply(self,event):
        kind=event['type']
        if kind=='pointer':
            # Absolute virtual-desktop coordinates also handle negative monitor origins.
            flags=0x8000|0x4000|0x0001
            action=event['action'];button=event['button']
            if action!='move':
                flags|=((0x0002,0x0020,0x0008) if action=='down' else (0x0004,0x0040,0x0010))[button]
            self.send(Input(0,InputUnion(mouse=MouseInput(round(event['x']*65535),round(event['y']*65535),0,flags,0,0))))
            if action=='down':self.buttons.add(button)
            elif action=='up':self.buttons.discard(button)
        elif kind=='key':
            key=event['key'];down=event['down'];flags=(1 if key in EXTENDED else 0)|(0 if down else 2)
            self.send(Input(1,InputUnion(key=KeyInput(VK[key],0,flags,0,0))))
            if down:self.keys.add(key)
            else:self.keys.discard(key)
        elif kind=='wheel':self.send(Input(0,InputUnion(mouse=MouseInput(0,0,event['delta']&0xffffffff,0x0800,0,0))))
        elif kind=='text':
            raw=event['text'].encode('utf-16-le')
            for offset in range(0,len(raw),2):
                scan=int.from_bytes(raw[offset:offset+2],'little')
                for flags in (4,6):self.send(Input(1,InputUnion(key=KeyInput(0,scan,flags,0,0))))

    def release(self):
        for key in list(self.keys):
            try:self.apply({'type':'key','key':key,'down':False})
            except Exception:pass
        for button in list(self.buttons):
            # Release without moving the user's cursor.
            try:self.send(Input(0,InputUnion(mouse=MouseInput(0,0,0,(0x0004,0x0040,0x0010)[button],0,0))))
            except Exception:pass
        self.keys.clear();self.buttons.clear()
