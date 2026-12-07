"""Read official metadata with Windows WinHTTP; no installers, system or trust-store changes."""
from pathlib import Path
import json
import sys
import ssl
import urllib.error
import hashlib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc'))
from winhttp_native import open_url
from managed_updates import REPO,package
url='https://github.com/'+REPO+'/releases/download/v0.8.3/update-manifest-0.8.3.json'
with open_url(url) as response:raw=response.read(1024*1024+1)
assert len(raw)<=1024*1024;data=json.loads(raw)
for arch in ('x64','x86'):package(data['assets'],'0.8.3',arch)
import update_catalog,update_transport
with patch.object(update_transport.urllib.request,'build_opener',side_effect=urllib.error.URLError(ssl.SSLCertVerificationError('Synthetic Python rejection; Windows still validates'))):
    data=update_catalog.fetch(url)
assert update_transport.backend()=='Windows/WinHTTP' and data['tag_name']=='v0.8.3'
if '--package' in sys.argv:
    item=package(data['assets'],'0.8.3','x86');digest=hashlib.sha256();size=0
    with open_url(item['browser_download_url'],60) as response:
        while True:
            block=response.read(1024*1024)
            if not block:break
            size+=len(block);assert size<=item['size'];digest.update(block)
    assert size==item['size'] and 'sha256:'+digest.hexdigest()==item['digest']
    print('Native HTTPS binary stream: size/SHA256 match official package. Installer was not saved or executed.')
print('Windows WinHTTP real: HTTPS, redirects, metadata and x64/x86 packages verified. No installation or trust-store modification.')
