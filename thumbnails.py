"""Asynchronous local video thumbnails using the existing Qt multimedia backend."""
import hashlib, json
from pathlib import Path
from PySide6.QtCore import QObject, Signal, QTimer, QUrl, Qt
from PySide6.QtMultimedia import QMediaPlayer, QVideoSink
from PySide6.QtGui import QImage

class VideoThumbnails(QObject):
    ready = Signal(str)
    def __init__(self, root, parent=None):
        super().__init__(parent)
        self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True)
        self.queue={}; self.failed=set(); self.active=None; self.target=None; self.closed=False
        self.player=QMediaPlayer(self); self.sink=QVideoSink(self)
        self.player.setVideoSink(self.sink)
        self.player.durationChanged.connect(self.seek)
        self.sink.videoFrameChanged.connect(self.frame)
        self.player.errorOccurred.connect(lambda *_: self.finish(False) if self.active else None)
        self.timeout=QTimer(self); self.timeout.setSingleShot(True); self.timeout.timeout.connect(lambda:self.finish(False))
    def key(self, path):
        p=Path(path); s=p.stat()
        return hashlib.sha256(f'{p.resolve()}|{s.st_size}|{s.st_mtime_ns}'.encode()).hexdigest()
    def cached(self,path):
        try:
            k=self.key(path); p=self.root/(k+'.jpg'); m=self.root/(k+'.json')
            if p.is_file() and m.is_file():return p,json.loads(m.read_text())['duration']
        except (OSError,ValueError,KeyError):pass
        return None
    def request(self,path,force=False):
        try:k=self.key(path)
        except OSError:return
        if force:
            self.failed.discard(k)
            for ext in ('.jpg','.json'):(self.root/(k+ext)).unlink(missing_ok=True)
        if self.cached(path) or k in self.failed or (self.active and self.active[0]==k):return
        self.queue[k]=(str(path),force)
        QTimer.singleShot(0,self.next)
    def next(self):
        if self.closed or self.active or not self.queue:return
        k,(path,force)=next(iter(self.queue.items())); del self.queue[k]
        self.active=(k,path,force);self.target=None
        self.timeout.start(12000);self.player.setSource(QUrl.fromLocalFile(str(Path(path).resolve())));self.player.play()
    def seek(self,duration):
        if self.active and duration>0 and self.target is None:
            self.target=int(duration*(.35 if self.active[2] else .10));self.player.setPosition(self.target)
    def frame(self,frame):
        if not self.active or self.target is None or not frame.isValid():return
        if frame.startTime()>=0 and frame.startTime()/1000 < max(0,self.target-100):return
        img=frame.toImage()
        if img.isNull():return
        k,path,_=self.active
        try:
            img=img.scaled(520,400,Qt.KeepAspectRatio,Qt.SmoothTransformation)
            if not img.save(str(self.root/(k+'.jpg')),'JPG',88):raise OSError('thumbnail save failed')
            (self.root/(k+'.json')).write_text(json.dumps({'duration':self.player.duration()}))
        except OSError:self.finish(False);return
        self.finish(True)
    def finish(self,ok):
        if not self.active:return
        k,path,_=self.active;self.active=None;self.target=None;self.timeout.stop();self.player.stop();self.player.setSource(QUrl())
        if not ok:self.failed.add(k)
        self.ready.emit(path);QTimer.singleShot(0,self.next)
    def close(self):
        self.closed=True;self.queue.clear();self.active=None;self.timeout.stop();self.player.stop();self.player.setSource(QUrl())
