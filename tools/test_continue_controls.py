"""Exercise both continuation modes without contacting a provider."""
import os, sys, tempfile
from pathlib import Path
from unittest.mock import Mock, patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s

class Harness(s.QWidget):
    continue_video=s.Window.continue_video
    provider='mart'
    refs=[]
    library=None
    def output(self):return self.last.parent

if __name__=='__main__':
    app=s.QApplication([])
    w=Harness()
    w.prompt=s.QPlainTextEdit()
    w.cameos=Mock(profiles={},state=Mock(return_value={}))
    def inspect_dialog(d):
        d.show()
        app.processEvents()
        method=d.findChild(s.QComboBox)
        tail=d.findChild(s.QSpinBox)
        editor=d.findChild(s.ReferenceEditor)
        source=next(label for label in d.findChildren(s.QLabel) if 'Workspace fallback' in label.text())
        retain=next(c for c in d.findChildren(s.QCheckBox) if c.text().startswith('Retain'))
        instructions=next(c for c in d.findChildren(s.QCheckBox) if c.text().startswith('Replace prompt'))
        area=next(a for a in d.findChildren(s.QScrollArea) if isinstance(a.widget(),s.QGroupBox))
        assert method.currentData()=='frame' and instructions.isVisible()
        assert all(not x.isVisible() for x in (tail,source,editor,retain,area))
        method.setCurrentIndex(method.findData('video'))
        app.processEvents()
        assert tail.isVisible()
        assert method.currentData()=='video' and tail.value()==1
        assert tail.text()=='1 second from end'
        tail.stepUp()
        assert tail.text()=='2 seconds from end'
        tail.stepDown()
        assert tail.text()=='1 second from end'
        tail.setValue(4)
        editor.setPlainText('C1=Jay')
        for mode in ('frame','video','frame','video'):
            method.setCurrentIndex(method.findData(mode))
            app.processEvents()
            video=mode=='video'
            assert all(x.isVisible()==video for x in (source,tail,editor))
            assert retain.isVisible()==area.isVisible()==(video and bool(choices))
            assert instructions.isVisible() and tail.value()==4 and editor.toPlainText()=='C1=Jay'
            if not video:small=d.height()
            else:assert d.height()>small
        d.reject()
        return 0
    with tempfile.TemporaryDirectory() as folder:
        w.last=Path(folder)/'clip.mp4'
        w.last.touch()
        for choices in ([],[('Audio',1,Path(folder)/'voice.wav','Voice',True)]):
            with patch.object(s,'probe_details',return_value=(5.06,True,False,'9:16')),patch.object(s,'source_project',return_value=None),patch.object(s,'cast_options',return_value=(choices,0,'')),patch.object(s.QDialog,'exec',inspect_dialog):
                w.continue_video()
    print('PASS')
