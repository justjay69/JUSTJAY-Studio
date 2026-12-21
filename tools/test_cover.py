"""Exercise the Trim cover menu with an actual decoded portrait video."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s,continuation as st
from PySide6.QtTest import QTest

def stream(path,which):
    return st.execute(['-i',str(path),'-map',which,'-c','copy','-f','data','pipe:1'])

if __name__=='__main__':
    app=s.QApplication([])
    with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s,'load',return_value={}),patch.object(s,'save'),patch.object(s.keyring,'get_password',return_value=''):
        root=Path(tmp)
        w=s.Window()
        src=root/'clip.mp4'
        st.execute(['-f','lavfi','-i','testsrc2=s=360x640:d=2:r=25','-f','lavfi','-i','sine=duration=2',
                    '-c:v','libx264','-c:a','aac',str(src)])
        original=src.read_bytes()
        w.show_media(src)
        w.player.pause()
        d=s.workbench.TrimVideo(w,src)
        d.show()
        QTest.qWait(500)
        d.start.setValue(.8)
        QTest.qWait(350)
        frame=d.monitor.image.copy()
        assert frame.size()==s.QSize(360,640)
        png=root/'still.png'
        mp4=root/'copy.mp4'
        for index,target in enumerate([png,mp4]):
            def choose():
                menu=app.activePopupWidget()
                menu.setActiveAction(menu.actions()[index])
                QTest.keyClick(menu,s.Qt.Key_Return)
            s.QTimer.singleShot(50,choose)
            with patch.object(s.QFileDialog,'getSaveFileName',return_value=(str(target),'')),patch.object(s.QMessageBox,'information'),patch.object(s.QMessageBox,'warning') as warn:
                d.cover.click()
                assert target.exists(),warn.call_args
                assert not d.player.isPlaying()
        assert s.workbench.QImage(str(png)).convertToFormat(frame.format())==frame
        assert stream(mp4,'0:v:1')==png.read_bytes()
        for key in ('0:v:0','0:a:0'):assert stream(src,key)==stream(mp4,key)
        assert 'attached pic' in st.run(['-i',str(mp4)],False).stderr
        silent=root/'silent.mp4'
        st.execute(['-i',str(src),'-an','-c:v','copy',str(silent)])
        st.save_cover(silent,st.stamp(silent),frame,root/'silent-cover.mp4')
        try:st.save_cover(src,st.stamp(src),frame,src)
        except FileExistsError:pass
        else:raise AssertionError('Refused overwrite expected')
        assert src.read_bytes()==original
        d.reject()
        w.clear_preview()
        print('PASS')
