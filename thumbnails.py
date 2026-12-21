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
    @staticmethod
    def key(path):
        p=Path(path); s=p.stat()
        return hashlib.sha256(f'{p.resolve()}|{s.st_size}|{s.st_mtime_ns}'.encode()).hexdigest()
    @classmethod
    def cache_cover(cls,root,path,image,duration):
        root.mkdir(parents=True,exist_ok=True)
        key=cls.key(path)
        tile=image.scaled(520,400,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        if not tile.save(str(root/(key+'.jpg')),'JPG',90):raise OSError('Cover thumbnail save failed')
        (root/(key+'.json')).write_text(json.dumps({'duration':duration}))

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

from PySide6.QtCore import QProcess, QRectF, QPointF
from PySide6.QtGui import QPainter, QPixmap, QColor, QLinearGradient, QPolygonF, QPen, QFont
from continuation import ffmpeg

def audio_tile(peaks=(),ms=0):
    """High resolution tile, including a speaker fallback during decoding."""
    pix=QPixmap(520,300)
    pix.fill(Qt.transparent)
    p=QPainter(pix)
    try:
        p.setRenderHint(QPainter.Antialiasing)
        bg=QLinearGradient(0,0,520,300)
        bg.setColorAt(0,QColor('#332454'))
        bg.setColorAt(1,QColor('#101931'))
        p.setPen(Qt.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(0,0,520,300),22,22)
        if peaks:
            ink=QLinearGradient(26,0,494,0)
            ink.setColorAt(0,QColor('#b88aff'))
            ink.setColorAt(.52,QColor('#988cff'))
            ink.setColorAt(1,QColor('#59e4da'))
            p.setBrush(ink)
            for i,v in enumerate(peaks):
                h=max(6,164*v)
                p.drawRoundedRect(QRectF(27+i*12,114-h/2,8,h),4,4)
            p.fillRect(0,229,520,47,QColor('#101325'))
            p.setBrush(QColor('#101325'))
            p.drawRoundedRect(QRectF(0,236,520,64),22,22)
            p.setPen(QColor('#f0efff'))
            f=QFont('Segoe UI')
            f.setPixelSize(50)
            f.setWeight(QFont.DemiBold)
            p.setFont(f)
            label=f'{ms/1000:.2f}s' if ms<10000 else f'{ms//60000}:{ms//1000%60:02d}'
            p.drawText(QRectF(92,229,402,70),Qt.AlignVCenter|Qt.AlignLeft,label)
            p.translate(55,264)
        else:
            p.translate(260,150)
            p.scale(2.7,2.7)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#d2baff'))
        p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in
            [(-28,-9),(-17,-9),(-3,-21),(-3,21),(-17,9),(-28,9)]]))
        p.setPen(QPen(QColor('#b7a2ff'),5,Qt.SolidLine,Qt.RoundCap))
        for r in (14,25):p.drawArc(QRectF(-r,-r,r*2,r*2),-45*16,90*16)
    finally:p.end()
    return pix

class AudioThumbnails(QObject):
    ready=Signal(str)
    def __init__(self,thumbs,parent):
        super().__init__(parent)
        self.thumbs=thumbs
        self.queue={}
        self.active=None
        self.failed=set()
        self.closed=False
        self.placeholder=audio_tile()
        self.decoder=QProcess(self)
        self.decoder.finished.connect(self.finish)
        self.decoder.errorOccurred.connect(self.error)
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.decoder.kill)

    def tile(self,path,force=False):
        try:key=self.thumbs.key(path)
        except OSError:return self.placeholder
        cache=self.thumbs.root/(key+'.audio.json')
        if force:self.failed.discard(key)
        elif cache.is_file():
            try:
                peaks,ms=json.loads(cache.read_text())
                if (isinstance(ms,int) and ms>0 and isinstance(peaks,list) and len(peaks)==39
                    and all(isinstance(v,(int,float)) and 0<=v<=1 for v in peaks)):
                    return audio_tile(peaks,ms)
            except (OSError,ValueError,TypeError):pass
        if not self.closed and key not in self.failed and (not self.active or self.active[0]!=key):
            self.queue[key]=(key,str(path),cache)
            if not self.active and len(self.queue)==1:QTimer.singleShot(0,self,self.next)
        return self.placeholder

    def next(self):
        if self.closed or self.active or not self.queue:return
        self.active=self.queue.pop(next(iter(self.queue)))
        try:exe=ffmpeg()
        except (OSError,RuntimeError):
            self.finish(1)
            return
        self.timer.start(20000)
        # At most 16 MiB of mono samples per clip. Never play or upload audio.
        self.decoder.start(exe,['-nostdin','-v','error','-protocol_whitelist','file,pipe',
            '-i',str(Path(self.active[1]).resolve()),'-map','0:a:0','-ac','1','-ar','4000',
            '-fs','16777216','-f','u8','pipe:1'])

    def error(self,reason):
        if reason==QProcess.FailedToStart:self.finish(1)

    def finish(self,code,*_):
        if not self.active:return
        self.timer.stop()
        key,path,cache=self.active
        self.active=None
        data=bytes(self.decoder.readAllStandardOutput())
        self.decoder.readAllStandardError()
        n=len(data)
        try:
            if code or not 4<=n<16777216 or key!=self.thumbs.key(path):raise ValueError()
            values=data.translate(bytes(abs(i-128) for i in range(256)))
            peaks=[max(values[i*n//39:(i+1)*n//39],default=0) for i in range(39)]
            scale=max(1,max(peaks))
            cache.write_text(json.dumps([[round((v/scale)**.65,4) for v in peaks],round(n/4)]))
        except (OSError,ValueError):self.failed.add(key)
        self.ready.emit(path)
        QTimer.singleShot(0,self,self.next)

    def close(self):
        self.closed=True
        self.queue.clear()
        self.timer.stop()
        self.active=None
        if self.decoder.state()!=QProcess.NotRunning:
            self.decoder.kill()
            self.decoder.waitForFinished(1000)
