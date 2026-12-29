import re, unittest, urllib.request, urllib.parse, urllib.error
from unittest.mock import patch
import studio
class StudioTest(unittest.TestCase):
    def test_loopback(self):
        with studio.ThreadingHTTPServer(('127.0.0.1',0),studio.Handler) as srv:
            thread=studio.Thread(target=srv.serve_forever,daemon=True)
            thread.start()
            url=f'http://127.0.0.1:{srv.server_port}'
            def post(token):
                body=urllib.parse.urlencode(dict(token=token,mode='offline',run='1')).encode()
                return urllib.request.urlopen(urllib.request.Request(url+'/start',body,{'Origin':url})).read()
            with self.assertRaises(urllib.error.HTTPError) as error:post('wrong')
            self.assertEqual(error.exception.code,403)
            error.exception.close()
            token=re.search('name="token" value="([^"]+)"',urllib.request.urlopen(url).read().decode())[1]
            with patch.object(type(studio.ROOT),'write_bytes'):
                post(token)
                self.assertTrue(studio.lock.acquire(timeout=5))
                studio.lock.release()
                self.assertIn('Completed',studio.status)
                self.assertIn(b'Exclusive expiry',urllib.request.urlopen(url+'/report').read())
            srv.shutdown()
