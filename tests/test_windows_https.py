import ctypes as C
from email.message import Message
import io
import ssl
import types
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch
import test_ti_inventory
import winhttp_native as native
import update_transport as transport

class FakeWindows:
    def __init__(self,certificate_error=False):self.options=[];self.closed=[];self.certificate_error=certificate_error;self.data=b'checked HTTPS'
    def WinHttpOpen(self,*args):return 1
    def WinHttpConnect(self,*args):return 2
    def WinHttpOpenRequest(self,*args):self.request_flags=args[-1];return 3
    def WinHttpSetTimeouts(self,*args):return True
    def WinHttpSetOption(self,handle,key,data,size):self.options.append((key,data._obj.value));return True
    def WinHttpSendRequest(self,*args):
        if self.certificate_error:C.set_last_error(12175);return False
        return True
    def WinHttpReceiveResponse(self,*args):return True
    def WinHttpCloseHandle(self,handle):self.closed.append(handle);return True
    def WinHttpReadData(self,handle,buffer,size,got):
        block=self.data[:size];self.data=self.data[size:];C.memmove(buffer,block,len(block));got._obj.value=len(block);return True

@unittest.skipUnless(hasattr(C,'set_last_error'),'WinHTTP last-error APIs require Windows')
class WindowsHttpsTest(unittest.TestCase):
    def test_native_uses_secure_request_no_ignore_flags_and_closes_handles(self):
        dll=FakeWindows();payload=b'checked HTTPS'*10000;dll.data=payload
        with patch.object(native,'library',return_value=dll),patch.object(native,'headers',return_value=(200,Message())):
            with native.open_url('https://github.com/test') as response:
                self.assertEqual(response.read(len(payload)+1),payload)
                with self.assertRaises(ValueError):response.read(3*1024*1024)
        self.assertEqual(dll.closed,[3,2,1]);self.assertEqual(dll.request_flags,0x00800000);self.assertIn((88,0),dll.options);self.assertNotIn(31,[key for key,value in dll.options]);self.assertTrue(next(value for key,value in dll.options if key==84)&0x800)
    def test_native_certificate_rejection_stays_rejected(self):
        dll=FakeWindows(True)
        with patch.object(native,'library',return_value=dll),self.assertRaises(urllib.error.URLError) as error:native.open_url('https://github.com/test')
        self.assertIsInstance(error.exception.reason,ssl.SSLCertVerificationError);self.assertEqual(dll.closed,[3,2,1])
        from update_catalog import describe
        self.assertEqual(error.exception.reason.winhttp_code,12175);self.assertIn('WinHTTP',describe(error.exception,'github.com','0.9.0'))
    def test_native_rejects_http_external_hosts_and_redirects(self):
        for url in ['http://github.com/test','https://example.test/file','https://u:p@github.com/a','https://github.com:444/a']:
            with self.assertRaises(ValueError):native.validate(url)
        info=Message();info['Location']='https://example.test/file';dll=FakeWindows()
        with patch.object(native,'library',return_value=dll),patch.object(native,'headers',return_value=(302,info)),self.assertRaises(ValueError):native.open_url('https://github.com/test')
        self.assertEqual(dll.closed,[3,2,1])
    def test_python_certificate_error_uses_windows_verification(self):
        opener=types.SimpleNamespace(open=unittest.mock.Mock(side_effect=urllib.error.URLError(ssl.SSLCertVerificationError('untrusted by Python'))));request=urllib.request.Request('https://github.com/test')
        with patch.object(transport.urllib.request,'build_opener',return_value=opener),patch.object(transport,'os',types.SimpleNamespace(name='nt')),patch.object(native,'open_url',return_value=io.BytesIO(b'native')) as windows:
            with transport.open_official(request) as response:self.assertEqual(response.read(10),b'native')
        windows.assert_called_once();self.assertEqual(transport.backend(),'Windows/WinHTTP')
    def test_network_errors_do_not_disable_tls_or_trigger_certificate_fallback(self):
        opener=types.SimpleNamespace(open=unittest.mock.Mock(side_effect=urllib.error.URLError('network unavailable')))
        with patch.object(transport.urllib.request,'build_opener',return_value=opener),patch.object(native,'open_url') as windows,self.assertRaises(urllib.error.URLError):transport.open_official(urllib.request.Request('https://github.com/test'))
        windows.assert_not_called()
