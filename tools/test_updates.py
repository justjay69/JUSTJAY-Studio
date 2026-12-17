"""Offline checks. No HTTP, provider requests, or actual restarts."""
from pathlib import Path
from unittest.mock import patch
import tempfile,sys,json,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio_updates as u

class Updates(unittest.TestCase):
    def test_update(self):
        meta=json.loads((u.ROOT/u.MANIFEST).read_bytes())
        self.assertEqual(meta['version'],u.VERSION)
        for name in u.FILES:self.assertEqual(u.digest((u.ROOT/name).read_bytes()),meta['files'][name])
        original=(u.ROOT/'studio_updates.py').read_bytes()
        newer=original+b'\n# new version\n'
        def get(url,limit):
            if url.endswith('/heads/main'):return json.dumps({'object':{'sha':'a'*40}}).encode()
            self.assertIn('/'+'a'*40+'/',url)
            if url.endswith(u.MANIFEST):return json.dumps(meta).encode()
            return newer
        with patch.object(u,'download',get):
            self.assertIsNone(u.check())
            meta['version']='99.0.0'
            meta['files']['studio_updates.py']='0'*64
            with self.assertRaisesRegex(ValueError,'Checksum'):u.prepare(u.check())
            meta['files']['studio_updates.py']=u.digest(newer)
            changes=u.prepare(u.check())
            self.assertEqual(set(changes),{'studio_updates.py',u.MANIFEST})
            meta['files']['../settings.json']='0'*64
            with self.assertRaises(ValueError):u.check()
        with tempfile.TemporaryDirectory() as folder,patch.object(u,'ROOT',Path(folder)):
            target=u.ROOT/'studio_updates.py'
            target.write_bytes(original)
            protected=u.ROOT/'settings.json'
            protected.write_bytes(b'keep')
            with patch.object(u.subprocess,'Popen',side_effect=OSError('fail')):
                with self.assertRaises(OSError):u.install(changes)
            self.assertEqual(target.read_bytes(),original)
            self.assertFalse((u.ROOT/u.MANIFEST).exists())
            with patch.object(u.subprocess,'Popen') as restart:
                u.install(changes)
                restart.assert_called_once()
            self.assertEqual(target.read_bytes(),newer)
            self.assertEqual(protected.read_bytes(),b'keep')
            self.assertTrue(any((u.ROOT/'UpdateBackups').glob('*/studio_updates.py')))
if __name__=='__main__':unittest.main()
