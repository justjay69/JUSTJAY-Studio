"""Local media inspection and non-destructive continuation extraction."""
import re, subprocess, os, uuid, shutil
from pathlib import Path
from functools import lru_cache

def ffmpeg():
    exe=shutil.which('ffmpeg')
    if exe:return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:raise RuntimeError('FFmpeg unavailable. Run Install.bat to install the media helper.')

def run(args,check=True):
    return subprocess.run([ffmpeg(),'-hide_banner','-nostdin',*args],capture_output=True,text=True,errors='replace',timeout=180,check=check,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

@lru_cache(maxsize=256)
def _probe(path,size,mtime):
    s=run(['-i',path],False).stderr
    m=re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)',s)
    if not m:raise ValueError('Cannot determine media duration: '+Path(path).name)
    h,mi,sec=map(float,m.groups());return h*3600+mi*60+sec, bool(re.search(r'Stream .*Video:',s)),bool(re.search(r'Stream .*Audio:',s))

def probe(p):
    p=Path(p);s=p.stat();return _probe(str(p.resolve()),s.st_size,s.st_mtime_ns)

def extract(source,folder,method,seconds=3):
    source=Path(source); duration,video,_=probe(source)
    if not video or duration<=0:raise ValueError('Select a valid video')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    target=folder/(source.stem+'-'+uuid.uuid4().hex[:8]+('-final.png' if method=='frame' else '-tail.mp4'))
    try:
        if method=='frame':
            # Decode the final second and overwrite a single image with each decoded frame.
            run(['-sseof',str(-min(1,duration)),'-i',str(source),'-map','0:v:0','-an','-update','1','-y',str(target)])
        else:
            seconds=min(float(seconds),duration)
            run(['-ss',str(max(0,duration-seconds)),'-i',str(source),'-t',str(seconds),'-map','0:v:0','-map','0:a:0?','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-y',str(target)])
        if not target.is_file() or not target.stat().st_size:raise ValueError('No extracted media produced')
        return target
    except Exception:
        target.unlink(missing_ok=True);raise
