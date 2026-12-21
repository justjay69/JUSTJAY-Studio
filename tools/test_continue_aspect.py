"""Check source framing and the actual continuation completion callback."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch,Mock
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s
from continuation import display_ratio,match_aspect

if __name__=='__main__':
    app=s.QApplication([])
    stream='  Stream #0:0: Video: h264, yuv420p, 1920x1080 [SAR 1:1 DAR 16:9]'
    assert display_ratio(stream)=='16:9'
    assert display_ratio(stream+'\n displaymatrix: rotation of -90.00 degrees')=='9:16'
    assert display_ratio('Stream #0:0: Video: h264, 720x576 [SAR 16:15]')=='4:3'
    assert display_ratio('Stream #0:0: Video: h264, 1080x1080')=='1:1'
    assert display_ratio('no dimensions') is None
    assert match_aspect('85:48',['9:16','16:9'])==1
    assert match_aspect('4:5',['1:1','9:16']) is None
    box=s.QComboBox()
    for v in ('9:16','16:9','1:1'):box.addItem(v,v)
    assert s.apply_continuation_aspect({'ratio':box},'4:5') and box.currentIndex()==0
    assert not s.apply_continuation_aspect({'aspectRatio':box},'1:1') and box.currentIndex()==2
    w=s.QWidget()
    w.provider='vivix'
    w.prompt=s.QPlainTextEdit()
    w.fields={'aspect_ratio':box}
    w.cameos=Mock(profiles={},state=Mock(return_value={}))
    w.library=Mock()
    w.output=Mock()
    w.end_takes=w.invalidate=w.note=w.render_refs=Mock()
    w.takes_button=s.QPushButton()
    w.task=lambda work,done:done(work(lambda msg:None))
    def select(d):
        assert d.findChild(s.QComboBox).currentData()=="frame"
        d.findChild(s.QComboBox).setCurrentIndex(mode)
        return 1
    with tempfile.TemporaryDirectory() as folder:
        w.last=Path(folder)/'source.mp4'
        w.last.touch()
        w.story_page=Mock(clips=[Mock(path=w.last)])
        w.story_page.references.return_value=[]
        for mode in (0,1):
            for story in (None,'Continue walking'):
                box.setCurrentIndex(0)
                w.refs=[]
                with patch.object(s,'probe_details',return_value=(5,True,False,'16:9')),patch.object(s,'source_project',return_value=None),patch.object(s,'cast_options',return_value=([],0,'')),patch.object(s.QDialog,'exec',select),patch.object(s,'extract',return_value=w.last):
                    s.Window.continue_video(w,story_action=story)
                assert box.currentData()=='16:9'
                assert w.refs[0][0]==('Video' if mode else 'Image')
    print('PASS')
