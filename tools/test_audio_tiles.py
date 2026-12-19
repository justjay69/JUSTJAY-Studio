import os,sys,unittest,tempfile,subprocess,json
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from thumbnails import AudioThumbnails,VideoThumbnails,ffmpeg

class AudioTiles(unittest.TestCase):
    def test_clips(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            video=VideoThumbnails(root)
            audio=AudioThumbnails(video,video)
            ready=[]
            audio.ready.connect(ready.append)
            bad=root/'bad.mp3'
            bad.write_bytes(b'broken')
            audio.tile(bad)
            for ext in ('wav','mp3'):
                f=root/('voice test.'+ext)
                subprocess.run([ffmpeg(),'-v','error','-f','lavfi','-i','sine=frequency=330:duration=5.51','-af','afade=t=in:d=4',str(f)],check=True)
                audio.tile(f)
                audio.tile(f)
            for _ in range(500):
                QTest.qWait(10)
                if len(ready)>=3:break
            self.assertEqual(len(ready),3)
            self.assertEqual(audio.tile(bad).cacheKey(),audio.placeholder.cacheKey())
            for ext in ('wav','mp3'):
                f=root/('voice test.'+ext)
                peaks,ms=json.loads((root/(video.key(f)+'.audio.json')).read_text())
                self.assertAlmostEqual(ms,5510,delta=60)
                self.assertLess(peaks[0],peaks[-1])
                self.assertNotEqual(audio.tile(f).cacheKey(),audio.placeholder.cacheKey())
                self.assertFalse(audio.queue)
            audio.tile(f,True)
            QTest.qWait(1)
            audio.close()
            video.close()
if __name__=='__main__':unittest.main()
