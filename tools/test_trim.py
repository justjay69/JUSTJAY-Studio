"""Exercise trim playback and actual H.264 cuts on both sides of a boundary."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import date
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s,workspace,continuation as st
from PySide6.QtTest import QTest

if __name__=='__main__':
    app=s.QApplication([])
    with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s,'load',return_value={}),patch.object(s,'save'),patch.object(s.keyring,'get_password',return_value=''),patch.object(workspace,'NUMBER_DB',Path(tmp)/'names.db'):
        w=s.Window()
        src=Path(tmp)/'Kling.mp4'
        st.execute(['-f','lavfi','-i','color=red:s=320x180:d=2:r=25,drawbox=color=blue:t=fill:enable=between(t\\,0.4\\,1.6)',
                    '-f','lavfi','-i','sine=duration=2','-c:v','libx264','-sc_threshold','0','-c:a','aac',str(src)])
        original=src.read_bytes()
        w.show_media(src)
        assert not w.trim_view.isHidden()
        w.player.pause()
        w.date_folders.setChecked(True)
        d=s.workbench.TrimVideo(w,src)
        d.show()
        QTest.qWait(450)
        assert not d.monitor.image.isNull(),'no initial frame'
        assert not d.export.isEnabled()
        d.start.setValue(1.5)
        d.end.setValue(1)
        assert not d.preview.isEnabled() and not d.export.isEnabled()
        d.reset()
        d.player.setPosition(480)
        d.mark(d.start)
        d.end.setValue(1.48)
        assert d.start.value()==.48 and d.export.isEnabled()
        d.preview_range()
        QTest.qWait(1400)
        assert not d.player.isPlaying() and 1480<=d.player.position()<1700,d.player.position()
        with patch.object(s.QFileDialog,'getSaveFileName',return_value=('','')):
            d.save_copy()
        assert d.result_path is None and d.isVisible()
        def pick(parent,title,path,*a,**kw):
            assert Path(path).parent==w.output()/date.today().isoformat()
            return str(Path(path).parent/'My cut'),''
        with patch.object(s.QFileDialog,'getSaveFileName',pick):d.save_copy()
        out=d.result_path
        assert out.name=='My cut.mp4'
        assert any(a['category']=='Generated Media' and w.library.path(a).read_bytes()==out.read_bytes() for a in w.library.items)
        count=len(w.library.items)
        d.add_trim.setChecked(False)
        d.end.setValue(1.2)
        with patch.object(s.QFileDialog,'getSaveFileName',return_value=(str(Path(tmp)/'outside.mp4'),'')):
            d.save_copy()
        assert (Path(tmp)/'outside.mp4').is_file() and len(w.library.items)==count
        assert out.parent==w.output()/date.today().isoformat()
        length,video,sound=st.probe(out)
        assert video and sound and abs(length-1)<.06
        frames=st.execute(['-i',str(out),'-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'])
        assert len(frames)==25*3 and min(frames[2::3])>200
        silent=Path(tmp)/'silent.mp4'
        st.execute(['-i',str(src),'-an','-c:v','copy',str(silent)])
        other=st.trim_copy(silent,out.parent,'Kling',.48,1.48,st.stamp(silent))
        assert other!=out and not st.probe(other)[2]
        assert src.read_bytes()==original and not list(out.parent.glob('*.part.mp4'))
        w.clear_preview()
        assert w.trim_view.isHidden()
        print('PASS')
