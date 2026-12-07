"""Use Windows certificate validation if Python/OpenSSL cannot validate the update host."""
import os
import ssl
import threading
import urllib.error
import urllib.request
state=threading.local()

def backend():return getattr(state,'backend','No especificado')

def open_official(request,timeout=30):
    from managed_updates import SafeRedirect
    from winhttp_native import validate,open_url
    validate(request.full_url)
    try:
        response=urllib.request.build_opener(SafeRedirect()).open(request,timeout=timeout)
        state.backend='Python/OpenSSL';return response
    except urllib.error.URLError as error:
        reason=error.reason
        if os.name!='nt' or not (isinstance(reason,ssl.SSLCertVerificationError) or getattr(reason,'reason','')=='CERTIFICATE_VERIFY_FAILED'):raise
        response=open_url(request.full_url,timeout)
        state.backend='Windows/WinHTTP';return response
