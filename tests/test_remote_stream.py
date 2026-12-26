"""Loopback desktop transport; synthetic JPEG and inputs, never a real desktop."""
import io
import json
import sys
import time
import unittest
import os
import urllib.request
import urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_remote_support as fixtures
from remote_stream_client import connect
from simple_websocket import Client,ConnectionClosed


@unittest.skipUnless(os.name=='nt','Bóveda DPAPI de Windows')
class StreamTest(unittest.TestCase):
    request=fixtures.RemoteSupportTest.request
    def setUp(self):
        fixtures.RemoteSupportTest.setUp(self);self.peers=[]

    def tearDown(self):
        for peer in self.peers:
            try:peer.sock.shutdown(2)
            except OSError:pass
            try:peer.close()
            except Exception:pass
        fixtures.RemoteSupportTest.tearDown(self)

    def window(self,mode='control'):
        status,result=self.request('admin/remote/open',{'device':self.pc['id'],'mode':mode,'viewer':'window'})
        self.assertEqual(status,200,result);ident=result['id']
        status,code=self.request('admin/remote/viewer-ticket',{'id':ident});self.assertEqual(status,200,code)
        status,access=self.request('remote/activate',code,token='');self.assertEqual(status,200,access)
        return ident,code,access

    def viewer(self,ident,key):
        peer=Client(self.base.replace('http:','ws:')+'/api/remote/ws?role=viewer&id='+ident,subprotocols=['printer-tab-v1','auth.'+key],max_message_size=1024*1024)
        self.peers.append(peer);self.assertEqual(json.loads(peer.receive(timeout=3))['type'],'ready');return peer

    def pc_stream(self,ident):
        config={'url':self.base,'server_id':self.service.server_id(),'token':self.pc['token']}
        peer=connect(config,{'id':ident},'fixture-instance-1234');self.peers.append(peer);return peer

    def receive(self,peer,kind):
        until=time.monotonic()+4
        while time.monotonic()<until:
            value=peer.receive(timeout=.25)
            if isinstance(value,bytes) and kind=='binary':return value
            if isinstance(value,str):
                message=json.loads(value)
                if message.get('type')==kind:return message
        self.fail('No llegó mensaje '+kind)

    def test_binary_frame_immediate_input_quality_and_close(self):
        ident,_,access=self.window();viewer=self.viewer(ident,access['key']);pc=self.pc_stream(ident)
        self.assertTrue(self.receive(pc,'viewer')['active'])
        from PIL import Image
        image=io.BytesIO();Image.new('RGB',(100,80),'white').save(image,'JPEG');jpeg=image.getvalue()
        pc.send(jpeg);self.receive(pc,'frame_ack');self.assertEqual(self.receive(viewer,'binary'),jpeg)
        # Input arrives independently without another screen image or HTTP poll.
        viewer.send(json.dumps({'type':'input','events':[{'type':'text','text':'x'}]}))
        events=self.receive(pc,'events')['events'];self.assertEqual(events[0]['text'],'x')
        pc.send(json.dumps({'type':'ack','ack':events[-1]['seq']}))
        viewer.send(json.dumps({'type':'quality','profile':'text'}));self.assertEqual(self.receive(pc,'profile')['profile'],'text')
        viewer.send(json.dumps({'type':'pause','paused':True}));self.assertFalse(self.receive(pc,'viewer')['active'])
        viewer.send(json.dumps({'type':'stop'}));self.receive(pc,'closed')
        self.assertEqual(self.support.sessions[ident]['state'],'closed')

    def test_scope_single_use_and_wrong_device(self):
        ident,code,access=self.window()
        self.assertEqual(self.request('remote/activate',code,token='')[0],403)
        self.assertEqual(self.request('admin/remote/fleet',token=access['key'])[0],403)
        self.assertEqual(self.request('pc/remote/poll',{'id':ident,'instance':'fixture-instance-1234'},self.other['token'])[0],403)
        from remote_stream import scoped
        with self.support.lock:
            with self.assertRaises(PermissionError):scoped(self.support,ident,'wrong')
        request=urllib.request.Request(self.base+'/api/remote/ws?role=viewer&id='+ident,headers={'Upgrade':'websocket','Origin':'http://untrusted.example'})
        with self.assertRaises(urllib.error.HTTPError) as rejected:urllib.request.urlopen(request,timeout=3)
        self.assertEqual(rejected.exception.code,403);rejected.exception.close()

    def test_readonly_and_revocation_close_live_sockets(self):
        ident,_,access=self.window('view');viewer=self.viewer(ident,access['key']);pc=self.pc_stream(ident)
        self.receive(pc,'viewer')
        with self.service.db() as db:db.execute('UPDATE devices SET enabled=0 WHERE id=?',(self.pc['id'],))
        self.receive(viewer,'closed');self.assertEqual(self.support.sessions[ident]['state'],'closed')

    def test_ticket_expiry_and_continuous_session_survives_old_limit(self):
        ident,code,_=self.window()
        session=self.support.sessions[ident]
        viewer=self.viewer(ident,self.request('remote/activate',self.request('admin/remote/viewer-ticket',{'id':ident})[1],token='')[1]['key'])
        pc=self.pc_stream(ident);self.receive(pc,'viewer');session['created']=time.time()-3600
        with self.support.lock:self.support.expire()
        self.assertNotEqual(session['state'],'closed')
        self.assertGreater(session['expires'],time.time()+3600)
        self.support.stop(self.user,ident)
        status,result=self.request('admin/remote/open',{'device':self.pc['id'],'mode':'view','viewer':'window'})
        self.assertEqual(status,200);ident=result['id']
        status,code=self.request('admin/remote/viewer-ticket',{'id':ident});self.assertEqual(status,200)
        self.support.sessions[ident]['code_expires']=time.time()-1
        self.assertEqual(self.request('remote/activate',code,token='')[0],403)


if __name__=='__main__':__import__('unittest').main()
