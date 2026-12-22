"""Bounded asynchronous discovery; a local spooler failure never blocks heartbeats."""
from concurrent.futures import ThreadPoolExecutor
import time

class PrinterMonitor:
    def __init__(self,discover):
        self.discover=discover;self.pool=ThreadPoolExecutor(max_workers=1)
        self.future=None;self.next_scan=0;self.names=None;self.scanned_at=None;self.completed_at=None;self.warning='Actualizando impresoras de esta PC.'
    def poll(self):
        if self.future is not None and self.future.done():
            try:self.names=self.future.result();self.scanned_at=self.completed_at;self.warning=''
            except Exception as error:self.names=None;self.scanned_at=None;self.warning=str(error)[:500]
            self.future=None;self.next_scan=time.monotonic()+30
        if self.future is None and time.monotonic()>=self.next_scan:
            self.completed_at=None
            self.future=self.pool.submit(self.discover)
            self.future.add_done_callback(lambda _:setattr(self,'completed_at',time.monotonic()))
        return self.names,self.warning
    def recent(self):
        names,_=self.poll()
        return list(names) if names is not None and self.scanned_at is not None and time.monotonic()-self.scanned_at<=45 else None
    def close(self):self.pool.shutdown(wait=False,cancel_futures=True)
