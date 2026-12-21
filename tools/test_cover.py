"""Exercise the Trim cover menu with an actual decoded portrait video."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s,continuation as st,workspace
from thumbnails import VideoThumbnails
from PySide6.QtTest import QTest
from PySide6.QtCore import QPoint, Qt

def stream(path,which):
    return st.execute(['-i',str(path),'-map',which,'-c','copy','-f','data','pipe:1'])

if __name__=='__main__':
    app=s.QApplication([])
    with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s,'load',return_value={}),patch.object(s,'save'),patch.object(s.keyring,'get_password',return_value=''):
        root=Path(tmp)
        workspace.NUMBER_DB=root/'names.db'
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
        assert any(b.text()=='Play / Pause' for b in d.findChildren(s.QPushButton))
        bar=d.seek
        def seek(fraction):
            QTest.mouseClick(bar,Qt.LeftButton,pos=QPoint(int(bar.width()*fraction),bar.height()//2))
        d.player.play()
        QTest.qWait(100)
        seek(.25)
        QTest.qWait(180)
        assert d.player.isPlaying() and 540<d.player.position()<1100
        d.toggle()
        seek(.5)
        QTest.qWait(250)
        paused=d.player.position()
        still=d.monitor.image.copy()
        QTest.qWait(180)
        assert not d.player.isPlaying() and abs(paused-1000)<50
        assert d.player.position()==paused and d.monitor.image==still
        QTest.mousePress(bar,Qt.LeftButton,pos=bar.rect().center())
        dest=QPoint(bar.width()*3//4,bar.height()//2)
        QTest.mouseMove(bar,dest)
        QTest.mouseRelease(bar,Qt.LeftButton,pos=dest)
        QTest.qWait(250)
        assert not d.player.isPlaying() and abs(d.player.position()-1500)<60
        assert d.monitor.image!=still
        d.cover.click()
        assert d.cover_frame==d.monitor.image
        d.clear_cover_btn.click()
        d.start.setValue(.8)
        QTest.qWait(350)
        frame=d.monitor.image.copy()
        assert frame.size()==s.QSize(360,640)
        png=root/'still.png'
        mp4=root/'copy.mp4'
        def save(btn,target):
            with patch.object(s.QFileDialog,'getSaveFileName',return_value=(str(target),'')),patch.object(s.QMessageBox,'information'),patch.object(s.QMessageBox,'warning') as warn:
                btn.click()
                assert target.exists(),warn.call_args
                assert not d.player.isPlaying()
        save(d.png,png)
        assert d.cover_frame is None
        d.cover.click()
        d.clear_cover_btn.click()
        assert d.cover_frame is None
        d.cover.click()
        d.start.setValue(1.2)
        QTest.qWait(300)
        assert d.monitor.image!=frame and d.cover_frame==frame
        save(d.png,root/'selected.png')
        assert (root/'selected.png').read_bytes()==png.read_bytes()
        cut=root/'cut.mp4'
        save(d.export,cut)
        assert stream(cut,'0:v:1')==png.read_bytes()
        assert abs(st.probe(cut)[0]-.8)<.08 and st.probe(cut)[2]
        library_path=w.library.path(w.library.items[-1])
        assert library_path.read_bytes()==cut.read_bytes()
        cached=w.library.root/'Thumbnails'/(VideoThumbnails.key(library_path)+'.jpg')
        assert cached.is_file()
        d.reset()
        assert d.export.isEnabled() and d.cover_frame==frame
        save(d.export,mp4)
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
