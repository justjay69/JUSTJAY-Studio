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

def display_ratio(info):
    """Read FFmpeg's first video stream, including pixel aspect and phone rotation."""
    from fractions import Fraction
    stream=re.search(r'(?m)^\s*Stream #[^\n]*?Video: ([^\n]+)',info)
    if not stream:return None
    line=stream.group(1)
    dims=re.search(r'\b(\d{1,6})x(\d{1,6})\b',line)
    if not dims:return None
    width,height=map(int,dims.groups())
    if not width or not height:return None
    ratio=Fraction(width,height)
    for label in ('DAR','SAR'):
        match=re.search(label+r' (\d+):(\d+)',line)
        if match:
            a,b=map(int,match.groups())
            if a and b:
                ratio=Fraction(a,b) if label=='DAR' else ratio*Fraction(a,b)
                break
    metadata=re.split(r'(?m)^\s*Stream #',info[stream.end():],maxsplit=1)[0]
    rotation=re.search(r'(?:rotation of\s+|rotate\s*:\s*)([+-]?\d+(?:\.\d+)?)',metadata,re.I)
    if rotation and round(float(rotation.group(1)))%180==90:ratio=1/ratio
    return f'{ratio.numerator}:{ratio.denominator}'

def match_aspect(source,options):
    """Allow a small rounding difference for encoders that align frame sizes."""
    def parse(value):
        m=re.fullmatch(r'\s*(\d+)\s*[:x×/]\s*(\d+)\s*',str(value),re.I)
        if m and int(m[1]) and int(m[2]):return int(m[1])/int(m[2])
    target=parse(source)
    if not target:return None
    error,index=min(((abs(value/target-1),i) for i,item in enumerate(options)
                     if (value:=parse(item))),default=(1,None))
    return index if error<=0.015 else None

@lru_cache(maxsize=256)
def _probe(path,size,mtime):
    s=run(['-i',path],False).stderr
    m=re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)',s)
    if not m:raise ValueError('Cannot determine media duration: '+Path(path).name)
    h,mi,sec=map(float,m.groups());return h*3600+mi*60+sec, bool(re.search(r'Stream .*Video:',s)),bool(re.search(r'Stream .*Audio:',s)),display_ratio(s)

def probe(p):
    return probe_details(p)[:3]

def probe_details(p):
    p=Path(p);s=p.stat();return _probe(str(p.resolve()),s.st_size,s.st_mtime_ns)

DEFAULT_TAIL_SECONDS = 1

def extract(source,folder,method,seconds=DEFAULT_TAIL_SECONDS,*,end=None):
    source=Path(source); duration,video,_=probe(source)
    if not video or duration<=0:raise ValueError('Select a valid video')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    target=folder/(source.stem+'-'+uuid.uuid4().hex[:8]+('-final.png' if method=='frame' else '-tail.mp4'))
    try:
        if method=='frame':
            # Decode the final second and overwrite a single image with each decoded frame.
            run(['-sseof',str(-min(1,duration)),'-i',str(source),'-map','0:v:0','-an','-update','1','-y',str(target)])
        else:
            end=duration if end is None else float(end)
            seconds=min(float(seconds),end)
            if not 0<end<=duration+.001 or not 0<seconds<=15:
                raise ValueError('Select up to 15 seconds within the video.')
            run(['-ss',str(max(0,end-seconds)),'-i',str(source),'-t',str(seconds),'-map','0:v:0','-map','0:a:0?','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-y',str(target)])
        if not target.is_file() or not target.stat().st_size:raise ValueError('No extracted media produced')
        return target
    except Exception:
        target.unlink(missing_ok=True);raise

def cast_notes(prompt):
    """Keep prompt-defined cast lines verbatim, including handles and voice bindings."""
    lines=[]
    in_cast=False
    for raw in prompt.splitlines():
        line=raw.strip()
        inline=re.match(r'^(?:characters?|cast|cameos?|character lock|voice references?)\s*:\s*(.+)',line,re.I)
        if inline:
            lines.append(inline[1])
            continue
        title=line.strip('#*[]: ').upper()
        if re.fullmatch(r'(?:PRIOR |MAIN )?(?:CHARACTERS?|CAST|CAMEOS?|CHARACTER CONTINUITY|CHARACTER LOCK|REFERENCE LOCK|VOICE REFERENCES?)(?:\s*/\s*CAMEOS?)?',title):
            in_cast=True
            continue
        if title in ('NEW SCENE ACTION','SCENE CONTINUITY'):break
        if re.match(r'^(?:SCENE|TIMELINE|ACTION|DIALOGUE|CAMERA|AUDIO|NEGATIVES?|SCENE CONTINUITY|STYLE|SHOT\s*\d+|\d+\s*[-–]\s*\d+\s*s)\b',title):
            in_cast=False
            continue
        if not line:
            in_cast=False
            continue
        if in_cast or re.match(r'^(?:[-*]\s*)?(?:C\d+|Character\s*\d+|@(?:Image|Audio)\d+)\s*(?:[:=]|[-–—])',line,re.I) or re.match(r'^[\w@ .-]{1,60}\s*[:=]\s*@(Image|Audio)\d+\b',line,re.I):
            lines.append(line)
    return '\n'.join(lines)

def cast_header(text, mapping):
    """Remap explicit tags only. A character ID is independent of reference order."""
    lines=[]
    for line in text.splitlines():
        if not re.search(r'@(Image|Audio|Video)\d+\b',line,re.I):
            lines.append(line)
            continue
        parts=re.split(r'\s*(?:,|;|\band\b)\s*(?=C\d+\s*[:=])',line,flags=re.I)
        for part in parts:
            def replace(m):
                return mapping.get((m[1].title(),int(m[2])),'')
            updated=re.sub(r'@(Image|Audio|Video)(\d+)\b',replace,part,flags=re.I)
            if re.search(r'@Image\d+\b',part,re.I) and not re.search(r'@Image\d+\b',updated,re.I):continue
            updated=updated.strip(' \t,;:=–—-')
            if updated and not re.fullmatch(r'C\d+',updated,re.I):lines.append(updated)
    return ('PRIOR CAST\n'+'\n'.join(lines)+'\n\n') if lines else ''

def source_project(source,library,output):
    """Match a sidecar by output path, or verify a library copy against its original."""
    from workspace import read_json,output_paths
    import hashlib
    source=Path(source).resolve()
    asset=next((a for a in library.items if a.get('kind')=='Video' and library.path(a).resolve()==source),None)
    try:
        if asset:
            original=Path(asset['original']).name
            candidates=[p for p in Path(output).rglob('*.json') if p.stem==Path(original).stem]
        else:candidates=[source.with_suffix('.json')]
        matches=[]
        for path in candidates:
            if not path.is_file():continue
            record=read_json(path)
            project=record.get('project')
            if not isinstance(project,dict) or not isinstance(project.get('references'),list):continue
            for video in output_paths(path,record):
                if asset:
                    if video.name!=original or video.stat().st_size!=source.stat().st_size:continue
                    with video.open('rb') as f:
                        if hashlib.file_digest(f,'sha256').hexdigest()!=asset['id']:continue
                elif video.resolve()!=source:continue
                matches.append(project)
                break
        if len(matches)==1:return matches[0]
    except (OSError,ValueError,KeyError,TypeError,AttributeError):pass
    return None

def cast_options(project,library,refs,prompt):
    assets={library.path(a).resolve():a for a in library.items if a.get('kind') in ('Image','Audio') and not a.get('trashed')}
    if project is not None:
        prompt=project.get('prompt','')
        entries=project['references']
    else:
        entries=[dict(kind=k,role=r,path=str(p)) for k,r,p in refs]
    notes=cast_notes(prompt if isinstance(prompt,str) else '')
    choices=[]
    missing=0
    counts={'Image':0,'Audio':0}
    for entry in entries:
        if not isinstance(entry,dict) or entry.get('kind') not in counts:continue
        kind=entry['kind']
        counts[kind]+=1
        number=counts[kind]
        linked=bool(re.search(fr'@{kind}{number}\b',notes,re.I))
        if entry.get('role','Reference')!='Reference' or (kind=='Audio' and not linked):continue
        try:
            path=library.resolve(entry).resolve()
            asset=assets.get(path)
            if not path.is_file() or (project is not None and not asset):
                missing+=1
                continue
        except (OSError,KeyError,TypeError,ValueError):
            missing+=1
            continue
        name=asset.get('name','') if asset else path.name
        category=asset.get('category','') if asset else ''
        selected=linked or category not in ('Locations','Vehicles','Props')
        choices.append((kind,number,path,name,selected))
    return choices,missing,notes


# Story Studio editing and rendering
"""Local, non-destructive continuation edits. All trim positions use 24 fps."""
from dataclasses import dataclass
from PIL import Image, ImageChops, ImageStat
from workspace import publish_new, creation_stem

FPS = 24
WINDOW = 15

def execute(args, timeout=120):
    result = subprocess.run([ffmpeg(), '-nostdin', '-hide_banner', '-loglevel','error', *args],
        capture_output=True, timeout=timeout, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors='replace')[:900] or 'FFmpeg failed')
    return result.stdout

@dataclass
class Clip:
    path: Path
    stamp: tuple
    sound: bool
    size: tuple
    count: int
    frames: list
    poster: bytes
    color: tuple = (0,0,0)
    check_audio: bool = False

def checked_color(values):
    if not isinstance(values,(list,tuple)) or len(values)!=3 or not all(type(n) is int and abs(n)<=24 for n in values):
        raise ValueError('Invalid scene color adjustment.')
    return tuple(values)

def match_color(left,right,previous=(0,0,0)):
    """Median of regional differences limits the influence of moving subjects."""
    from statistics import median
    l,r=[im.resize((12,12),Image.Resampling.BOX) for im in (left,right)]
    samples=[(a,b) for a,b in zip(l.getdata(),r.getdata())
             if 30<sum(a)<735 and 30<sum(b)<735 and max(abs(x-y) for x,y in zip(a,b))<55]
    if len(samples)<36:return (0,0,0)
    return tuple(max(-24,min(24,round(median(a[i]-b[i] for a,b in samples)+previous[i]))) for i in range(3))

def corrected(img,color):
    if not any(color):return img
    return img.point([max(0,min(255,v+n)) for n in checked_color(color) for v in range(256)])

def stamp(p):
    s=p.stat()
    return s.st_size,s.st_mtime_ns

def inspect(path, tail,window=WINDOW):
    path=Path(path).resolve()
    signature=stamp(path)
    duration,video,sound=probe(path)
    if not video or duration<0.25:
        raise ValueError('Choose a video at least a quarter second long.')
    import io
    png=execute(['-i',str(path),'-map','0:v:0','-frames:v','1','-c:v','png','-f','image2pipe','-'])
    width,height=Image.open(io.BytesIO(png)).size
    start=max(0,int(duration)-window)
    # Decode the end for an accurate frame count, even with padded AAC audio.
    def sample(offset):
        raw=execute(['-ss',str(offset),'-i',str(path),'-map','0:v:0','-an',
            '-vf','fps=24,scale=144:144:flags=area','-frames:v',str((window+2)*FPS),
            '-pix_fmt','rgb24','-f','rawvideo','-'])
        block=144*144*3
        return [Image.frombytes('RGB',(144,144),raw[i:i+block]) for i in range(0,len(raw),block)]
    end=sample(start)
    if not end or len(end)>=(window+2)*FPS:
        raise ValueError('Unable to determine the last frame. Check the video duration.')
    count=start*FPS+len(end)
    frames=end[-window*FPS:] if tail else (sample(0) if start else end)[:window*FPS]
    return Clip(path,signature,sound,(width,height),count,frames,png)

@lru_cache(maxsize=64)
def _quiet_edge(path, signature, count, tail):
    """Count quiet frames from the edit edge, with stereo channels kept separate."""
    from array import array
    import sys
    n=min(count,FPS*WINDOW+2)
    start=count-n if tail else 0
    try:
        if stamp(path)!=signature:return 0
        raw=execute(['-i',str(path),'-map','0:a:0','-vn','-af',
            f'aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,atrim=start_sample={start*2000}:end_sample={(start+n)*2000}',
            '-f','s16le','-'],timeout=15)
    except (RuntimeError,OSError,subprocess.TimeoutExpired):
        return 0
    if len(raw)!=n*8000:return 0
    samples=array('h',raw)
    if sys.byteorder=='big':samples.byteswap()
    for k in range(n):
        i=n-1-k if tail else k
        block=samples[i*4000:(i+1)*4000]
        if max(block)>180 or min(block)<-180 or sum(v*v for v in block)>65**2*4000:
            return k
    return n

def _budget(clip,tail):
    if not clip.sound:return clip.count-1
    # Reserve two frames of quiet next to any detected audio.
    return max(0,_quiet_edge(clip.path,clip.stamp,clip.count,tail)-2)

def _distance(x,y):
    delta=ImageChops.difference(x,y)
    return (max(ImageStat.Stat(delta).mean),
            max(high for low,high in delta.resize((12,12),Image.Resampling.BOX).getextrema()))

def quiet_limits(first,second):
    return _budget(first,True),_budget(second,False)

def audio_risk(edit,limits):
    return any(trim+overlap(edit)>limit for trim,limit in zip(edit[:2],limits))

def _nearby(first,second,threshold):
    # Each discarded frame must resemble the retained edge, including local
    # detail. Reject a gesture even if it returns to the starting position.
    def still(frames):
        out=[]
        for i,f in enumerate(frames):
            if any(avg>1.25 or local>9 for avg,local in
                   (_distance(f,prev) for prev in frames[:i])):break
            out.append(f)
        return out
    a=still(first.frames[-12:][::-1])
    b=still(second.frames[:12])
    # A sustained still shot may be a deliberate pause. Keep its timing.
    if len(a)==len(b)==12:return None
    best=None
    for i,x in enumerate(a):
        if ImageStat.Stat(x.convert('L')).stddev[0]<8:continue
        for j,y in enumerate(b):
            error,local=_distance(x,y)
            if error>3 or local>12 or 100*(1-error/255)<threshold:continue
            # Prefer removing a brief motionless hold, but keep long pauses.
            trim=j+1 if j+1<len(b) else j
            if i+trim>8:continue
            score=error+.05*local-.10*(i+trim)
            candidate=(score,i+trim,i,trim)
            if best is None or candidate<best:best=candidate
    return best[2:] if best else None

def match(first,second,threshold=96.5,strategy='Auto'):
    # Keep visual alignment independent of audio, including unreadable tracks.
    if strategy in ('Auto','Motion'):
        cut=_motion(first,second,threshold)
        if cut:return cut
    if strategy in ('Auto','Nearby'):
        cut=_nearby(first,second,threshold)
        if cut and any(cut):return cut
    if strategy in ('Auto','Shared frame'):
        if _shared(first,second,threshold):
            return (0,1)
    fade=min(4,first.count//3,second.count//3)
    # Without a visual match, avoid overlapping active audio.
    if strategy=='Auto' and fade and min(quiet_limits(first,second))>=fade:
        return (0,0,fade)
    return (0,0)

def _motion(first,second,threshold):
    """Find a sustained alignment, then cut in a locally stable part of it."""
    def small(c):
        return [f.convert('L').resize((40,40)) for f in c.frames]
    a,b=small(first),small(second)
    a_full,b_full=[[f.convert('L') for f in clip.frames] for clip in (first,second)]
    def diff(x,y):
        return ImageStat.Stat(ImageChops.difference(x,y)).mean[0]
    # Longer replays need agreement throughout, not just a similar pose.
    # Sample before scoring a whole alignment to bound work on long clips.
    for n in range(min(len(a),len(b)),5*FPS,-1):
        if any(diff(a[-n+j],b[j])>6 for j in (0,n//4,n//2,3*n//4,n-1)):continue
        if max(diff(a[-n],a[-n+j]) for j in (n//4,n//2,3*n//4,n-1))<10:continue
        if sum(diff(a[-n+j],a[-n+j+5])>3 for j in range(0,n-5,6))<4:continue
        if all(diff(a_full[-n+j],b_full[j])<=min(5,255*(100-threshold)/100)
               for j in range(n)):
            return (n//2,n-n//2)
    best=None
    for overlap in range(10,min(len(a),len(b),5*FPS)+1):
        scores=[diff(x,y) for x,y in zip(a[-overlap:],b[:8])]
        # A continuation can branch away before the source ends.
        if sum(scores[:8])/8>13:continue
        scores.extend(diff(x,y) for x,y in zip(a[-overlap+8:],b[8:overlap]))
        for j in range(5,overlap-2):
            i=len(a)-overlap+j
            window=scores[j-5:j+2]
            if max(window)>15:continue
            score=.85*diff(a_full[i],b_full[j])+.15*sum(window)/len(window)
            if 100*(1-score/255)<threshold:continue
            # Prefer a shorter overlap when the scores are nearly indistinguishable.
            if best and score>=best[0]-(.15 if overlap>sum(best[1:]) else 0):continue
            if min(diff(a[i-5],a[i]),diff(b[j-5],b[j]))<4:continue
            best=score,overlap-j-1,j+1
    if best:return best[1],best[2]

def _shared(first,second,threshold):
    # Economy can share a single frame, with no overlapping motion to align.
    # Require detail and a close RGB match globally and in local regions.
    if first.frames and len(second.frames)>1 and ImageStat.Stat(first.frames[-1].convert("L")).stddev[0]>=8:
        delta=ImageChops.difference(first.frames[-1],second.frames[0])
        error=max(ImageStat.Stat(delta).mean)
        if error<=3 and 100*(1-error/255)>=threshold:
            regions=delta.resize((12,12),Image.Resampling.BOX)
            if max(high for low,high in regions.getextrema())<=12:
                return True
    return False

# Four frames of picture blend centered on the cut. No audio overlap.
PICTURE_FADE=(0,0,0,4)

def continuation_join(first,second,threshold=96.5,strategy='Auto'):
    edit=match(first,second,threshold,strategy)
    if strategy=='Auto' and edit==(0,0) and min(first.count,second.count)>=6:
        return PICTURE_FADE
    return edit

def analysis_frames(clip):
    """Match displayed pixels without changing the originals used by render."""
    from dataclasses import replace
    if not any(clip.color):return clip
    return replace(clip,frames=[corrected(f,clip.color) for f in clip.frames])

def suggest_join(first,second,threshold=96.5,strategy='Auto',*,auto_color=True,continuation=True):
    """Return the edit and incoming RGB adjustment together."""
    from dataclasses import replace
    search=continuation_join if continuation else match
    left=analysis_frames(first)
    if auto_color and strategy in ('Auto','Nearby','Shared frame'):
        x,y=left.frames[-1],second.frames[0]
        shift=match_color(x,y)
        # Only compensate a substantial global shift. Test fine detail too,
        # so recropped shots and changed poses cannot pass on brightness alone.
        if max(map(abs,shift))>=3:
            trial=corrected(y,shift)
            error,local=_distance(x,trial)
            if error<=3 and local<=12 and error<=.6*_distance(x,y)[0]:
                aligned=analysis_frames(replace(second,color=shift))
                if _shared(left,aligned,threshold):
                    edit=search(left,aligned,threshold,strategy)
                    if mode(edit)=='Seamless':
                        # The RGB filter round trip typically loses one level
                        # on darkening. Verify the compensated offset still fits.
                        output=shift
                        if max(shift)<0 and not any(first.color):
                            adjusted=tuple(v+1 for v in shift)
                            avg,peak=_distance(x,corrected(y,adjusted))
                            if avg<=3 and peak<=12:output=adjusted
                        return edit,output
    return search(left,analysis_frames(second),threshold,strategy),second.color

def analyze(x,y,previous=(0,0,0)):
    if os.path.samefile(x,y):raise ValueError('Choose two different videos.')
    a,b=inspect(x,True),inspect(y,False)
    if abs((a.size[0]*b.size[1])/(a.size[1]*b.size[0])-1)>.02:
        raise ValueError('Choose two videos with matching aspect ratios.')
    a.color=checked_color(previous)
    edit,b.color=suggest_join(a,b)
    return a,b,edit

def sequence(paths, cuts=None, colors=None):
    clips=[]
    edits=[]
    for i,path in enumerate(paths):
        key=(str(paths[i-1]),str(path)) if i else None
        cut=(cuts or {}).get(key)
        clip=inspect(path,False,window=WINDOW if i and cut is None else 1)
        if i:
            if abs(clip.size[0]*clips[0].size[1]/(clip.size[1]*clips[0].size[0])-1)>.02:
                raise ValueError('Use clips with the same aspect ratio.')
            if cut is None:
                tail=inspect(paths[i-1],True)
                tail.color=clips[-1].color
                cut,clip.color=suggest_join(tail,clip,continuation=False)
                if cut[0]+overlap(cut)+(edits[-1][1]+overlap(edits[-1]) if edits else 0)>=tail.count:cut=(0,0)
            elif colors and key in colors:
                clip.color=checked_color(colors[key])
            if any(cut[:2]):clip.check_audio=audio_risk(cut,quiet_limits(clips[-1],clip))
            edits.append(tuple(cut))
        clip.frames=[clip.frames[min(8,len(clip.frames)-1)]]
        clips.append(clip)
    spans(clips,edits)
    return clips,edits

def overlap(edit):
    return edit[2] if len(edit)==3 else 0

def loss(edit):
    return edit[0]+edit[1]+overlap(edit)

def picture_pad(edit):
    return 2 if tuple(edit)==PICTURE_FADE else 0

def mode(edit):
    if picture_pad(edit):return 'Picture Fade'
    if len(edit)==7:return 'Cinematic Cut'
    if overlap(edit):return 'Soft Fade'
    return 'Seamless' if any(edit) else 'Hard Cut'

def valid(edit):
    if len(edit) not in (2,3,4,7) or any(type(n)!=int for n in edit):return False
    if len(edit)==4:return tuple(edit)==PICTURE_FADE
    if not all(0<=n<WINDOW*FPS for n in edit[:2]):return False
    if len(edit)==7:
        _,_,fade,hold,zoom,x,y=edit
        return fade==0 and 1<=hold<=72 and 110<=zoom<=250 and 0<=x<=100 and 0<=y<=100
    return 0<=overlap(edit)<=24

def crop_rect(size,edit):
    w,h=size
    _,_,_,_,zoom,x,y=edit
    cw,ch=[max(2,2*round(n*50/zoom)) for n in size]
    return cw,ch,2*round((w-cw)*x/200),2*round((h-ch)*y/200)

def spans(clips,edits):
    if len(edits)!=max(0,len(clips)-1):raise ValueError('Missing transition.')
    if not all(valid(e) for e in edits):raise ValueError('Invalid transition settings.')
    result=[]
    for i,c in enumerate(clips):
        start=edits[i-1][1] if i else 0
        end=c.count-(edits[i][0] if i<len(edits) else 0)
        if not 0<=start<end<=c.count:raise ValueError(f'These cuts remove all of scene {i+1}. Shorten a trim.')
        incoming=overlap(edits[i-1])+picture_pad(edits[i-1]) if i else 0
        outgoing=overlap(edits[i])+picture_pad(edits[i]) if i<len(edits) else 0
        if incoming+outgoing>=end-start:raise ValueError('Reduce fades or trims for scene '+str(i+1))
        if i and len(edits[i-1])==7 and edits[i-1][3]+outgoing>=end-start:
            raise ValueError('Shorten the close-up so there is room to return wide.')
        result.append((start,end))
    return result

def render(clips,edits,folder,preview=False,join=None):
    ranges=spans(clips,edits)
    w,h=clips[0].size
    if join is not None:
        # Render just the two adjacent shots with their actual in/out points.
        (a,b),(c,d)=ranges[join:join+2]
        e=edits[join]
        post=max(48,e[3]+16 if len(e)==7 else 48)
        ranges=[(max(a,b-48-overlap(e)),b),(c,min(d,c+post+overlap(e)))]
        clips=clips[join:join+2]
        edits=[e]
    scale=min(1,720/max(w,h)) if preview else 1
    w,h=[max(2,int(n*scale/2)*2) for n in (w,h)]
    args=[]
    graph=[]
    samples=[(end-start)*2000 for start,end in ranges]
    dissolve=[0]+[overlap(e) for e in edits]
    fade=[0]+[0 if overlap(e) else min(1920,e[0]*2000,e[1]*2000,samples[i]//2,samples[i+1]//2)
              for i,e in enumerate(edits)]+[0]
    audio=any(c.sound for c in clips)
    for i,(c,(start,end)) in enumerate(zip(clips,ranges)):
        if stamp(c.path)!=c.stamp:raise ValueError('Source changed. Reopen the story.')
        args+=['-threads','2','-i',str(c.path)]
        base=f'[{i}:v:0]fps=24,trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS'
        if any(c.color):
            offsets=checked_color(c.color)
            lut=':'.join(f'{channel}=val{delta:+d}' for channel,delta in zip('rgb',offsets))
            base+=f',format=gbrp,lutrgb={lut},format=yuv420p'
        normal=f'scale={w}:{h},setsar=1,format=yuv420p'
        if i and len(edits[i-1])==7:
            edit=edits[i-1]
            hold=edit[3]
            cw,ch,x,y=crop_rect(c.size,edit)
            graph.append(f'{base},split=2[close{i}][wide{i}]')
            graph.append(f'[close{i}]trim=end_frame={hold},crop={cw}:{ch}:{x}:{y},scale={w}:{h}:flags=lanczos,setsar=1,format=yuv420p[detail{i}]')
            graph.append(f'[wide{i}]trim=start_frame={hold},setpts=PTS-STARTPTS,{normal}[rest{i}]')
            graph.append(f'[detail{i}][rest{i}]concat=n=2:v=1:a=0,fps=24[v{i}]')
        else:graph.append(f'{base},{normal}[v{i}]')
        if audio:
            src=f'[{i}:a:0]aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,apad' if c.sound else 'anullsrc=r=48000:cl=stereo'
            graph.append(f'{src},atrim=start_sample={start*2000-fade[i]}:end_sample={end*2000+fade[i+1]},asetpts=PTS-STARTPTS[a{i}]')
            if i:
                length=dissolve[i]*2000 or fade[i]*2
                op=f'acrossfade=ns={length}:c1=qsin:c2=qsin' if length else 'concat=n=2:v=0:a=1'
                graph.append(f'[mix{i-1}][a{i}]{op}[mix{i}]')
            else:graph.append('[a0]anull[mix0]')
    frames=samples[0]//2000
    last='v0'
    for i in range(1,len(clips)):
        n=dissolve[i]
        # Hold the two edges only under the dissolve. The extra frames cancel
        # the video overlap, so both scenes retain their original audio timing.
        pad=picture_pad(edits[i-1])
        if n or pad:
            op=f'xfade=transition=fade:duration={(n+2*pad)/24:.9f}:offset={(frames-n-pad)/24:.9f}'
        else:op='concat=n=2:v=1:a=0'
        left_pad=f',tpad=stop_mode=clone:stop={pad}' if pad else ''
        right_pad=f',tpad=start_mode=clone:start={pad}' if pad else ''
        graph.append(f'[{last}]fps=24{left_pad}[left{i}]')
        graph.append(f'[v{i}]fps=24{right_pad}[right{i}]')
        graph.append(f'[left{i}][right{i}]{op}[join{i}]')
        last=f'join{i}'
        frames+=samples[i]//2000-n
    graph.append(f'[{last}]format=yuv420p[v]')
    maps=['-map','[v]']
    if audio:maps+=['-map',f'[mix{len(clips)-1}]','-c:a','aac','-b:a','256k']
    folder.mkdir(parents=True,exist_ok=True)
    uid=uuid.uuid4().hex[:12]
    tmp=folder/('.'+uid+'.part.mp4')
    stem='Preview_'+uid if preview else creation_stem(folder,'Story',{})
    target=folder/(stem+'.mp4')
    try:
        execute(['-n',*args,'-filter_complex_threads','2','-filter_complex',';'.join(graph),*maps,
                 '-r','24','-c:v','libx264','-preset','veryfast' if preview else 'fast','-crf','23' if preview else '15','-movflags','+faststart',str(tmp)],1800)
        if abs(probe(tmp)[0]-frames/24)>.09:raise ValueError('Unexpected export duration.')
        publish_new(tmp,target)
        return target
    finally:tmp.unlink(missing_ok=True)

@dataclass(frozen=True)
class Take:
    source: Path
    path: Path
    signatures: tuple
    edit: tuple
    similarity: float
    motion: float
    light: float
    check_audio: bool = False
    color: tuple = (0,0,0)

    def current(self):
        try:return self.signatures == (stamp(self.source),stamp(self.path))
        except OSError:return False

    def rank(self):
        # Prefer sustained matches, then favor shorter cuts at similar quality.
        quality=.7*self.similarity+.2*self.motion+.1*self.light
        return (mode(self.edit)=='Seamless',quality-loss(self.edit)/FPS,-loss(self.edit))

def check_take(source,path,previous=(0,0,0)):
    a,b,edit=analyze(source,path,previous)
    a,b=analysis_frames(a),analysis_frames(b)
    # Compare aligned frames just before the cut, or the two edges for a fade.
    i=len(a.frames)-1-edit[0]
    j=max(0,edit[1]-1)
    start=max(-4,-i,-j)
    end=min(3,len(a.frames)-i,len(b.frames)-j)
    if end-start<2:
        n=min(max(2,overlap(edit)),len(a.frames),len(b.frames))
        pairs=[(x.convert('L'),y.convert('L')) for x,y in zip(a.frames[-n:],b.frames[:n])]
    else:
        pairs=[(a.frames[i+k].convert('L'),b.frames[j+k].convert('L')) for k in range(start,end)]
    def mean(img):return ImageStat.Stat(img).mean[0]
    def pct(errors):return 0. if not errors else max(0.,100*(1-sum(errors)/(255*len(errors))))
    # For a single shared frame, compare the actual boundary for appearance.
    # Keep both adjacent frame changes for the independent motion estimate.
    appearance=[(a.frames[-1].convert('L'),b.frames[0].convert('L'))] if edit==(0,1) else pairs
    similarity=pct([mean(ImageChops.difference(x,y)) for x,y in appearance])
    light=pct([abs(mean(x)-mean(y)) for x,y in appearance])
    motion=motion_score(pairs)
    return Take(a.path,b.path,(a.stamp,b.stamp),edit,similarity,motion,light,
                bool(any(edit[:2]) and audio_risk(edit,quiet_limits(a,b))),b.color)

def motion_score(pairs):
    def mean(img):return ImageStat.Stat(img).mean[0]
    # Signed changes distinguish reversed movement from a similar pose.
    # Normalize by actual movement. A static shot versus a moving one
    # should score low even when only a small part of the scene moves.
    error=energy=0.
    for (u,v),(x,y) in zip(pairs,pairs[1:]):
        for a1,a0,b1,b0 in ((x,u,y,v),(u,x,v,y)):
            dx=ImageChops.subtract(a1,a0)
            dy=ImageChops.subtract(b1,b0)
            error+=mean(ImageChops.difference(dx,dy))
            energy+=mean(dx)+mean(dy)
    return 100*max(0.,1-error/energy) if energy else 100.

def join_motion(left,right,cut):
    i=len(left.frames)-1-cut[0]
    j=cut[1]
    if i<1 or j+1>=len(right.frames):return None
    frames=[im.convert('L').resize((48,48)) for im in
            (left.frames[i-1],left.frames[i],right.frames[j],right.frames[j+1])]
    if all(ImageStat.Stat(ImageChops.difference(x,y)).mean[0]<1 for x,y in
           ((frames[0],frames[1]),(frames[2],frames[3]))):return None
    return motion_score([(frames[0],frames[2]),(frames[1],frames[3])])

def trim_copy(source,folder,name,start,end,signature,*,target=None,cover=None):
    """Export the requested time range without snapping back to a keyframe."""
    source,folder=Path(source),Path(folder)
    if stamp(source)!=signature:raise ValueError('Video changed. Reopen it before trimming.')
    duration,video,sound=probe(source)
    if not video or not 0<=start<end<=duration+.01:
        raise ValueError('Choose a valid start and end in the video.')
    folder.mkdir(parents=True,exist_ok=True)
    tmp=folder/('.'+uuid.uuid4().hex+'.part.mp4')
    if target is None:target=folder/(creation_stem(folder,'Trim_'+name,{})+'.mp4')
    if target.exists():raise FileExistsError('Choose a different name to keep the existing file.')
    try:
        execute(['-n','-ss',f'{start:.3f}','-i',str(source),'-t',f'{end-start:.3f}',
                 '-map','0:V:0','-map','0:a:0?','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2',
                 '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p',
                 '-c:a','aac','-b:a','192k','-movflags','+faststart',str(tmp)],1800)
        length,has_video,has_audio=probe(tmp)
        if not has_video or (sound and not has_audio) or abs(length-(end-start))>.15:
            raise ValueError('Could not verify the trimmed clip. Check the selected range.')
        if stamp(source)!=signature:raise ValueError('Source changed during export.')
        if cover is not None:return save_cover(tmp,stamp(tmp),cover,target)
        publish_new(tmp,target)
        return target
    finally:tmp.unlink(missing_ok=True)

def save_cover(source,signature,frame,target):
    """Save a decoded frame or attach it to a new full-length MP4."""
    from tempfile import TemporaryDirectory
    source,target=Path(source),Path(target)
    if target.exists():raise FileExistsError('Choose a different name to keep the existing file.')
    if frame.isNull():raise ValueError('Wait for a video frame before exporting.')
    if stamp(source)!=signature:raise ValueError('Source changed. Reopen the video.')
    with TemporaryDirectory(dir=target.parent) as folder:
        png=Path(folder)/'frame.png'
        if not frame.save(str(png),'PNG'):raise OSError('Could not write the cover image.')
        result=png
        if target.suffix.lower()=='.mp4':
            result=Path(folder)/'covered.mp4'
            execute(['-n','-i',str(source),'-i',str(png),'-map','0:V:0','-map','0:a?',
                     '-map','1:v:0','-c','copy','-disposition:v:1','attached_pic',
                     '-movflags','+faststart',str(result)],1800)
            artwork=execute(['-i',str(result),'-map','0:v:1','-frames:v','1',
                             '-c:v','copy','-f','image2pipe','pipe:1'])
            if artwork!=png.read_bytes():raise ValueError('Cover verification failed. Export the PNG instead.')
        elif target.suffix.lower()!='.png':raise ValueError('Choose PNG or MP4.')
        if stamp(source)!=signature:raise ValueError('Source changed during export.')
        publish_new(result,target)
    return target
