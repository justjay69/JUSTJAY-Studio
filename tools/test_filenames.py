"""Offline naming and collision tests. Uses a temporary number database."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,tempfile,unittest,uuid
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workspace as ws

class Naming(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        db=patch.object(ws,'NUMBER_DB',self.root/'numbers.sqlite3')
        db.start()
        self.addCleanup(db.stop)

    def test_collisions(self):
        old=self.root/'W1.2_100001_1.mp4'
        old.write_bytes(b'keep')
        record={'filename_model':'W1.2'}
        with patch.object(ws.secrets,'randbelow',side_effect=[1,2,2,3]):
            self.assertEqual(ws.creation_stem(self.root,'W1.2',record),'W1.2_100002')
            self.assertEqual(ws.creation_stem(self.root/'date','Custom',record),'Custom_W1.2_100003')
        tmp=self.root/'tmp'
        tmp.write_bytes(b'new')
        with self.assertRaises(FileExistsError):ws.publish_new(tmp,old)
        self.assertEqual(old.read_bytes(),b'keep')

    def test_concurrent(self):
        with ThreadPoolExecutor(8) as pool:
            stems=list(pool.map(lambda i:ws.creation_stem(self.root,'W1.2',{}),range(100)))
        self.assertEqual(len(set(stems)),100)

    def test_providers(self):
        from studio import Window
        from kinovi_ui import KinoviUI
        class Client:
            def download(self,url,path):path.write_bytes(b'test')
        for provider in ('vivix','mart','kinovi'):
            manifest=self.root/'pending.json'
            manifest.write_text('{}')
            rec=dict(output_folder=str(self.root),filename_model='W1.2',filename_base='Demo',endpoint='video')
            args=(None,Client())
            if provider=='vivix':
                rec['response']=dict(job_id='1',status='succeeded',video_url='url')
                files=Window.finish_vivix(*args,rec,manifest,print)[0]
            elif provider=='mart':
                files=Window.finish_job(*args,dict(results=[{'url':'a'},{'url':'b'}]),rec,manifest,print)[0]
            else:
                rec['response']=dict(taskId='1',status='success',output=[dict(url='https://example.org/a.mp4')])
                files=KinoviUI.kinovi_finish(*args,rec,manifest,print)[0]
            stem='Demo_W1.2_'+str(rec['filename_number'])
            sidecar=self.root/(stem+'.json')
            data=ws.read_json(sidecar)
            uuid.UUID(data['creation_id'])
            self.assertEqual(data['outputs'],files)
            for f in files:
                self.assertTrue(Path(f).stem.startswith(stem))
                self.assertEqual(Path(f).read_bytes(),b'test')
            copy=ws.copy_creation(sidecar,self.root,'Another')
            self.assertEqual(ws.read_json(copy)['creation_id'],data['creation_id'])
            self.assertNotEqual(ws.read_json(copy)['filename_number'],data['filename_number'])

if __name__=='__main__':unittest.main()
