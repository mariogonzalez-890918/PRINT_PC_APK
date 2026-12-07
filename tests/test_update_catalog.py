import io
import json
import socket
import ssl
import unittest
import urllib.error
from unittest.mock import patch
import test_ti_inventory as fixtures
import managed_updates as updates
import update_catalog as catalog

def release():
    v='1.0.0';assets=[]
    for suffix in ('','-x86'):
        name='PRINTER-TAB-Instalador-'+v+suffix+'.exe';assets.append(dict(name=name,state='uploaded',browser_download_url='https://github.com/'+updates.REPO+'/releases/download/v'+v+'/'+name,size=100,digest='sha256:'+'a'*64))
    return dict(repository=updates.REPO,tag_name='v'+v,draft=False,prerelease=False,assets=assets)

class CatalogTest(unittest.TestCase):
    def test_direct_catalog_does_not_use_api(self):
        with patch.object(catalog,'fetch',return_value=release()) as fetch:
            self.assertEqual(catalog.read('1.0.0'),release()['assets']);self.assertEqual(fetch.call_count,1);self.assertIn('/releases/download/',fetch.call_args.args[0])
    def test_older_release_uses_api_when_direct_catalog_missing(self):
        missing=urllib.error.HTTPError('https://github.com',404,'Missing',{},io.BytesIO())
        with patch.object(catalog,'fetch',side_effect=[missing,release()]) as fetch:
            self.assertEqual(len(catalog.read('1.0.0')),2);self.assertIn('api.github.com',fetch.call_args.args[0])
    def test_detailed_rate_limit_not_found_certificate_dns_and_timeout(self):
        cases=[(urllib.error.HTTPError('url',403,'Limit',{'X-RateLimit-Remaining':'0'},io.BytesIO()),'limitó'),(urllib.error.HTTPError('url',404,'Missing',{},io.BytesIO()),'no existe'),(urllib.error.URLError(ssl.SSLCertVerificationError('untrusted')),'certificado'),(urllib.error.URLError(socket.gaierror('dns')),'DNS'),(TimeoutError(),'tiempo')]
        for error,expected in cases:
            with self.subTest(expected=expected),patch.object(catalog,'fetch',side_effect=[urllib.error.URLError('offline'),error]):
                with self.assertRaisesRegex(ValueError,expected):catalog.read('1.0.0')
    def test_wrong_repository_hash_prerelease_and_external_url_rejected(self):
        for data in [dict(release(),repository='other/repo'),dict(release(),prerelease=True),dict(release(),tag_name='v0.9.1')]:
            with patch.object(catalog,'fetch',return_value=data),self.assertRaises(ValueError):catalog.read('1.0.0')
        for key,value in [('digest','sha256:bad'),('browser_download_url','https://example.test/evil.exe')]:
            data=release();data['assets'][0][key]=value
            with patch.object(catalog,'fetch',return_value=data),self.assertRaises(ValueError):catalog.read('1.0.0')
    def test_fetch_rejects_large_and_invalid_json_without_disabling_tls(self):
        for raw in (b'x'*(catalog.LIMIT+1),b'<html>proxy login</html>'):
            opener=type('Opener',(),{'open':lambda self,*a,**k:io.BytesIO(raw)})()
            with patch.object(catalog.urllib.request,'build_opener',return_value=opener),self.assertRaises(ValueError):catalog.fetch('https://github.com/test')

class SchedulePreflightTest(unittest.TestCase):
    setUp=fixtures.TIInventoryTest.setUp
    def test_no_network_when_already_current_or_manual_only(self):
        old=self.service.register_pc('Anterior',[]);current=self.service.register_pc('Actual',[])
        updates.report_version(self.service,current['id'],dict(app_version='1.0.0',architecture='x86',update_capable=True))
        with patch.object(updates,'release_assets',side_effect=AssertionError('must not use network')):
            result=updates.schedule(self.service,dict(devices=[old['id'],current['id']],version='1.0.0'))
        self.assertEqual(result['scheduled'],0);self.assertEqual(len(result['skipped']),2)

class CatalogHttpTest(unittest.TestCase):
    setUp=fixtures.TIHttpTest.setUp
    tearDown=fixtures.TIHttpTest.tearDown
    request=fixtures.TIHttpTest.request
    def test_admin_can_check_and_staff_cannot(self):
        from access_control import save_user,login
        with patch.object(updates,'release_assets',return_value=release()['assets']):
            status,body,_=self.request('/api/admin/updates/check','admin-fixture',{'version':'1.0.0'});self.assertEqual(status,200);self.assertEqual(len(json.loads(body)['packages']),2)
        for role in ('sistemas','auditor'):
            email=role+'@example.test';save_user(self.service,dict(email=email,name=role,role=role,password='1234'));token=login(self.service,email,'1234')['token']
            self.assertEqual(self.request('/api/admin/updates/check',token,{'version':'1.0.0'})[0],403)
