"""Exercise preview labels and export suggestions without touching a live library."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s

class PreviewNames(unittest.TestCase):
    def test_names(self):
        app=s.QApplication.instance() or s.QApplication([])
        with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s,'load',return_value={}),patch.object(s,'save'),patch.object(s.keyring,'get_password',return_value=''):
            w=s.Window()
            self.assertEqual(w.library.root,Path(tmp)/'Library')
            items=[]
            for i,title in enumerate(['W1.2_26354_010725','W1.2_004']):
                src=Path(tmp)/(title+'.png')
                pix=s.QPixmap(10+i,10)
                pix.fill(s.Qt.red)
                self.assertTrue(pix.save(str(src)))
                items.append(w.library.add(src,'Image'))
            paths=[w.library.path(a) for a in items]
            w.show_media(paths[0],sequence=paths)
            self.assertEqual(w.filename.text(),'W1.2_26354_010725.png')
            self.assertEqual(w.last,paths[0].resolve())
            w.next_media.click()
            self.assertEqual(w.filename.text(),'W1.2_004.png')
            items[0]['name']='My Clip.png'
            w.previous_media.click()
            self.assertEqual(w.filename.text(),'My Clip.png')
            with patch.object(s.QFileDialog,'getSaveFileName',return_value=('','')) as save:
                w.download_preview()
                self.assertEqual(Path(save.call_args.args[2]).name,'My Clip.png')
            with patch.object(s.QMessageBox,'exec',return_value=s.QMessageBox.Cancel):
                w.trash_preview()
            self.assertTrue(paths[0].exists())
            w.show_media(src)
            self.assertEqual(w.filename.text(),src.name)
            items[0].update(file='Videos/06fe547f8696d8d05c2f.mp4',name='W1.2_26354_010725')
            w.show_media(w.library.path(items[0]))
            self.assertEqual(w.filename.text(),'W1.2_26354_010725.mp4')
            self.assertEqual(w.delete_view.text(),'Remove entry…')
            self.assertEqual(s.export_name(w.last,'X'*100+'_817737'),'X'*100+'_817737.mp4')
            w.close()

if __name__=='__main__':unittest.main()
