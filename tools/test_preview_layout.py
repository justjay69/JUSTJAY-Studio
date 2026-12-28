"""Offline layout regression for native portrait and landscape video sizes."""
import os,sys,tempfile
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio
from PySide6.QtWidgets import QApplication,QScrollArea
from PySide6.QtMultimedia import QVideoFrame
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
app=QApplication([])
with tempfile.TemporaryDirectory() as tmp,ExitStack() as stack:
    mock=stack.enter_context
    for env in ('MARTLLM_API_KEY','VIVIX_API_KEY','KINOVI_API_KEY'):
        mock(patch.dict(os.environ,{env:''}))
    mock(patch.object(studio,'ROOT',Path(tmp)))
    mock(patch.object(studio,'load',return_value={'output':tmp}))
    mock(patch.object(studio,'save'))
    mock(patch.object(studio.studio_updates,'attach'))
    mock(patch.object(studio.keyring,'get_password',return_value=''))
    mock(patch.object(studio.Window,'refresh'))
    mock(patch.object(studio.Window,'refresh_balance'))
    w=studio.Window()
    w.resize(1450,900)
    w.show()
    w.stack.setCurrentWidget(w.video)
    w.trim_view.show()
    pane=next(s for s in w.findChildren(QScrollArea) if s.widget() is w.stack.parentWidget())
    def exercise(window,view,frames,seek):
        frames.setCurrentWidget(view)
        QTest.qWait(100)
        baseline=(window.size(),frames.geometry(),seek.y(),frames.sizeHint())
        for width,height in [(1080,1920),(1920,1080),(2160,3840),(1080,1080),(720,1280)]:
            image=QImage(width,height,QImage.Format_RGB32)
            image.fill(Qt.blue)
            view.videoSink().setVideoFrame(QVideoFrame(image))
            QTest.qWait(80)
            assert view.sizeHint()==image.size()
            assert view.aspectRatioMode()==Qt.KeepAspectRatio
            assert (window.size(),frames.geometry(),seek.y(),frames.sizeHint())==baseline
            assert view.size()==frames.contentsRect().size()
            if window is w:
                assert pane.verticalScrollBar().maximum()==0
                assert pane.horizontalScrollBar().maximum()==0
                assert w.preview_buttons['Play / pause'].geometry().bottom()<pane.viewport().height()
        view.videoSink().setVideoFrame(QVideoFrame())

    exercise(w,w.video,w.stack,w.seek)
    w.resize(1320,840)
    exercise(w,w.video,w.stack,w.seek)
    studio.workbench.open_downloads(w)
    d=w.downloads
    exercise(d,d.monitor,d.stack,d.seek)
    d.hide()
    w.close()
print('Preview sizing checks passed')
