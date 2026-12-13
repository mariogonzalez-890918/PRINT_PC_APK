"""Drain old HTTP operations before changing server data or authentication."""
from contextlib import contextmanager
import threading,time
class Busy(Exception):pass
class Gate:
    def __init__(self):self.condition=threading.Condition();self.readers=0;self.writer=False
    @contextmanager
    def enter(self,write=False):
        with self.condition:
            if self.writer:raise Busy('Servidor en mantenimiento. Intenta de nuevo en unos segundos.')
            if write:
                self.writer=True;deadline=time.monotonic()+10
                while self.readers:
                    remaining=deadline-time.monotonic()
                    if remaining<=0:self.writer=False;self.condition.notify_all();raise Busy('Hay operaciones en curso. Espera a que terminen y vuelve a restaurar.')
                    self.condition.wait(remaining)
            else:self.readers+=1
        try:yield
        finally:
            with self.condition:
                if write:self.writer=False
                else:self.readers-=1
                self.condition.notify_all()
