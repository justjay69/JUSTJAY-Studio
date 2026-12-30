"""Offline Media Library opening and thumbnail checks."""
import os, sys, tempfile
from pathlib import Path
import json
from unittest.mock import patch
from contextlib import ExitStack
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio
from PySide6.QtWidgets import QApplication, QLabel

app=QApplication([])
with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
    mock=stack.enter_context
    mock(patch.object(studio,'ROOT',Path(tmp)))
    mock(patch.object(studio,'load',return_value={'output':tmp}))
    mock(patch.object(studio,'save'))
    mock(patch.object(studio.studio_updates,'attach'))
    mock(patch.object(studio.keyring,'get_password',return_value=''))
    mock(patch.object(studio.requests.sessions.Session,'request',side_effect=AssertionError('Network')))
    mock(patch.object(studio.Window,'refresh'))
    mock(patch.object(studio.Window,'refresh_balance'))
    w=studio.Window()
    import time
    from PySide6.QtWidgets import QListWidget,QLineEdit,QComboBox
    from PySide6.QtGui import QImage
    from PySide6.QtCore import QTimer,Qt
    from PySide6.QtTest import QTest
    w.library=studio.Library(Path(tmp))
    image=QImage(1920,1080,QImage.Format_RGB32)
    image.fill(Qt.red)
    assert image.save(str(w.library.root/'photo.png'))
    w.library.items=[dict(id=str(i),name=f'Photo {i}',kind='Image',file='photo.png',
                          description='',original='',category='Other',favorite=False)
                     for i in range(300)]
    w.cfg.update(library_view=0,library_size=0)
    errors=[]
    def check():
        dialog=app.activeModalWidget()
        try:
            grid=dialog.findChild(QListWidget,'mediaGrid')
            print('Time to dialog (ms):',round((time.perf_counter()-start)*1000),flush=True)
            assert grid.count()==300
            assert grid.item(299).icon().isNull()
            def loaded(row):
                for _ in range(300):
                    if not grid.item(row).icon().isNull():return
                    QTest.qWait(10)
                raise AssertionError(f'Missing thumbnail {row}')
            loaded(0)
            grid.scrollToBottom()
            loaded(299)
            search=dialog.findChild(QLineEdit)
            search.setText('Photo 299')
            assert grid.count()==1 and grid.item(0).data(Qt.UserRole)=='299'
            loaded(0)
            search.clear()
            for combo in dialog.findChildren(QComboBox):
                if combo.itemText(0) in ('Grid','Large thumbnails'):combo.setCurrentIndex(1)
            grid.scrollToTop()
            loaded(0)
            assert any(label.text().startswith('Library media:') for label in dialog.findChildren(QLabel))
            cache=w.library.root/'Thumbnails'
            for kind,file in [('Video','clip.mp4'),('Audio','track.mp3')]:
                path=w.library.root/file
                path.touch()
                w.library.items.append(dict(w.library.items[0],kind=kind,id=file,file=file,name=file))
                if kind=='Video':
                    studio.VideoThumbnails.cache_cover(cache,path,image,2000)
                else:
                    key=studio.VideoThumbnails.key(path)
                    (cache/(key+'.audio.json')).write_text(json.dumps([[0.4]*39,2000]))
                search.setText(file)
                assert grid.count()==1
                loaded(0)
            search.clear()
            grid.scrollToTop()
            QTest.qWait(18)
        except Exception as exc:errors.append(exc)
        finally:dialog.reject()
    QTimer.singleShot(0,check)
    start=time.perf_counter()
    w.library_dialog()
    if errors:raise errors[0]
    print('Library checks passed')
