"""Offline naming and collision tests. Uses a temporary number database."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,tempfile,unittest,uuid
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workspace as ws
from datetime import datetime

class Naming(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        db=patch.object(ws,'NUMBER_DB',self.root/'numbers.sqlite3')
        db.start()
        self.addCleanup(db.stop)
        clock=patch.object(ws,'datetime')
        self.clock=clock.start()
        self.addCleanup(clock.stop)
        self.clock.now.return_value=datetime(2026,12,20,1,7,25)

    def test_calendar(self):
        self.assertEqual(ws.local_stamp(),'26354_010725')
        self.clock.now.return_value=datetime(2028,12,31,23,59,59)
        self.assertEqual(ws.local_stamp(),'28366_235959')
        self.clock.now.return_value=datetime(2029,1,1)
        self.assertEqual(ws.local_stamp(),'29001_000000')
        self.assertEqual(ws.batch_suffix(9,10),'_item10')

    def test_collisions(self):
        old=self.root/'w1.2_26354_010725.mp4'
        old.write_bytes(b'keep')
        record={'filename_model':'W1.2'}
        self.assertEqual(ws.creation_stem(self.root,'W1.2',record),'W1.2_26354_010725_02')
        self.assertEqual(ws.creation_stem(self.root,'W1.2',record),'W1.2_26354_010725_03')
        self.assertEqual(ws.creation_stem(self.root/'date','Custom',record),'Custom_W1.2_26354_010725')
        tmp=self.root/'tmp'
        tmp.write_bytes(b'new')
        with self.assertRaises(FileExistsError):ws.publish_new(tmp,old)
        self.assertEqual(old.read_bytes(),b'keep')

    def test_concurrent(self):
        with ThreadPoolExecutor(8) as pool:
            stems=list(pool.map(lambda i:ws.creation_stem(self.root,'W1.2',{}),range(100)))
        self.assertEqual(len(set(stems)),100)
        self.assertIn('W1.2_26354_010725_100',stems)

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
            stem='Demo_W1.2_'+str(rec['filename_stamp'])
            sidecar=self.root/(stem+'.json')
            data=ws.read_json(sidecar)
            uuid.UUID(data['creation_id'])
            self.assertEqual(data['outputs'],files)
            for f in files:
                self.assertTrue(Path(f).stem.startswith(stem))
                self.assertEqual(Path(f).read_bytes(),b'test')
            copy=ws.copy_creation(sidecar,self.root,'Another')
            self.assertEqual(ws.read_json(copy)['creation_id'],data['creation_id'])
            self.assertNotEqual(copy.stem,sidecar.stem)
            self.assertEqual(copy.stem,'Another_W1.2_'+ws.read_json(copy)['filename_stamp'])
            self.assertTrue(all(Path(f).is_file() for f in files))

if __name__=='__main__':unittest.main()
