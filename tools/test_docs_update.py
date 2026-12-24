"""Offline integration tests for app and independent documentation updates."""
import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio_updates as u

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.repo=u.ROOT
        self.meta=json.loads((self.repo/u.MANIFEST).read_bytes())
        self.fetches=[]
        self.start(patch.object(u,'ROOT',self.root))
        self.start(patch.object(u,'download',self.download))
        self.new={}
        self.old=self.root/'Docs'/'User-Guide.html'
        self.old.parent.mkdir()
        self.old.write_bytes(b'v0.7.3')
    def start(self,mock):
        self.addCleanup(mock.stop)
        return mock.start()
    def download(self,url,limit):
        if url.startswith('https://api.github.com/'):
            return json.dumps({'object':{'sha':'a'*40}}).encode()
        base='https://raw.githubusercontent.com/'+u.REPO+'/'+'a'*40+'/'
        self.assertTrue(url.startswith(base))
        key=url[len(base):]
        if key==u.MANIFEST:data=json.dumps(self.meta).encode()
        else:
            self.fetches.append(key)
            if key in self.new:data=self.new[key]
            else:data=(self.repo/key).read_bytes()
        self.assertLessEqual(len(data),limit)
        return data
    def sync(self):
        updates=u.check()['changes']
        u.install_docs(updates)
        return updates
    def test_refresh_and_incremental(self):
        self.sync()
        self.assertEqual(self.old.read_bytes(),(self.repo/'DOCS/User-Guide.html').read_bytes())
        self.assertEqual(len(self.fetches),len(self.meta['docs']['files']))
        self.assertEqual(next(self.root.glob('UpdateBackups/*/Docs/User-Guide.html')).read_bytes(),b'v0.7.3')
        self.fetches.clear()
        self.assertFalse(self.sync())
        self.assertEqual(self.fetches,[])
        doc=self.meta['docs']
        doc['version']='99.0.0'
        name=next(n for n in doc['files'] if n.endswith('.png'))
        data=b'PNG\r\nnew'
        self.new['DOCS/'+name]=data
        doc['files'][name]={'size':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        self.sync()
        self.assertEqual(self.fetches,['DOCS/'+name])
        self.assertEqual(u.doc_path(name).read_bytes(),data)
        self.fetches.clear()
        self.old.unlink()
        self.sync()
        self.assertEqual(self.fetches,['DOCS/User-Guide.html'])
    def test_offline(self):
        with patch.object(u,'download',side_effect=OSError('offline')):
            with self.assertRaises(OSError):self.sync()
        original=self.download
        def partial(url,limit):
            if url.endswith('User-Guide.html'):raise OSError('disconnected')
            return original(url,limit)
        with patch.object(u,'download',partial):
            with self.assertRaises(OSError):self.sync()
        self.assertEqual(list(self.old.parent.iterdir()),[self.old])
        self.assertEqual(self.old.read_bytes(),b'v0.7.3')
    def test_corrupt(self):
        self.new['DOCS/Quick-Start.pdf']=b'corrupt'
        with self.assertRaisesRegex(ValueError,'Checksum'):self.sync()
        self.assertEqual(self.old.read_bytes(),b'v0.7.3')
    def test_locked(self):
        original=u.os.replace
        def fail(src,dst):
            if dst.name=='User-Manual.pdf':raise PermissionError('locked')
            original(src,dst)
        with patch.object(u.os,'replace',fail):
            with self.assertRaises(PermissionError):
                u.install_docs({'User-Guide.html':b'new','Images/demo.png':b'new','User-Manual.pdf':b'new'})
        self.assertEqual(self.old.read_bytes(),b'v0.7.3')
        self.assertFalse(u.doc_path('Images/demo.png').exists())
    def test_paths(self):
        for name in ['../settings.json','Images/../oops.png','studio.py','Images/evil.exe','Images/abc.png:extra']:
            with self.assertRaises(ValueError):u.doc_path(name)
    def test_app_upgrade(self):
        self.meta['version']='99.0.0'
        self.assertEqual(set(self.meta['files']),u.FILES)
        self.assertLess(len(json.dumps(self.meta)),32768)
        changes=u.prepare(u.check())
        self.assertEqual(set(changes),u.FILES|{u.MANIFEST})
        self.assertEqual(self.old.read_bytes(),b'v0.7.3')

if __name__=='__main__':unittest.main()
