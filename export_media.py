"""Local media export and Video Download API transfers."""
import os, shutil, tempfile
from pathlib import Path
from workspace import safe_name

def export_name(source, name=None):
    p=Path(source)
    name=name or p.stem
    if name.lower().endswith(p.suffix.lower()) and p.suffix and name!=p.stem:
        name=name[:-len(p.suffix)]
    stem=safe_name(name,limit=140)
    if stem.upper().split('.')[0] in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:stem='_'+stem
    return stem+p.suffix

def copy_media(source, target, overwrite=False):
    source,target=Path(source),Path(target)
    if not source.is_file():raise FileNotFoundError(source)
    if source.resolve()==target.resolve() or (target.exists() and os.path.samefile(source,target)):raise ValueError('Source and destination are the same file.')
    if target.exists() and not overwrite:raise FileExistsError(target)
    fd,tmp=tempfile.mkstemp(dir=target.parent,prefix='.studio-export-');os.close(fd)
    try:
        shutil.copy2(source,tmp)
        if overwrite:os.replace(tmp,target)
        else:
            with target.open('xb') as out:
                try:
                    with open(tmp,'rb') as inp:shutil.copyfileobj(inp,out)
                except Exception:
                    out.close();target.unlink(missing_ok=True);raise
    finally:Path(tmp).unlink(missing_ok=True)


# Video Download API. Keep this in an existing module for older Studio updaters.
from urllib.parse import urlsplit, urlencode, urljoin
import ipaddress, socket, time, uuid
import requests

DOWNLOAD_API = 'https://p.savenow.to/api/v2/download'
VIDEO_FORMATS = {f'MP4 · {n}p':str(n) for n in (144,240,360,480,720,1080,1440)}
VIDEO_FORMATS.update({'MP4 · 4K':'mp44k','MP4 · 8K':'mp48k'})
VIDEO_FORMATS.update({f'MOV · {n}p':f'MOV{n}' for n in (360,480,720,1080,1440)})
VIDEO_FORMATS.update({'4K · Auto':'4k','WebM · 8K':'8k'})
AUDIO_FORMATS = {'MP3':'mp3','M4A':'m4a','WebM audio':'webm','AAC':'aac','FLAC':'flac',
                 'Opus':'opus','OGG':'ogg','Vorbis':'vorbis','WAV':'wav'}


CLASSIC_API = 'https://p.savenow.to/ajax/download.php'
SOCIAL = ('TikTok','Instagram','Facebook')


def source_platform(source):
    try:host=(urlsplit(source.strip()).hostname or '').lower().rstrip('.')
    except ValueError:return ''
    for name,domains in [('YouTube',('youtube.com','youtu.be','youtube-nocookie.com')),
                         ('TikTok',('tiktok.com',)),('Instagram',('instagram.com','instagr.am')),
                         ('Facebook',('facebook.com','fb.watch','fb.com','fb.me')),
                         ('Reddit',('reddit.com','redd.it')),('Vimeo',('vimeo.com',)),
                         ('X',('x.com','twitter.com')),('SoundCloud',('soundcloud.com',)),
                         ('Dailymotion',('dailymotion.com','dai.ly'))]:
        if any(host==domain or host.endswith('.'+domain) for domain in domains):
            return name
    return ''


def format_choices(platform,audio):
    if platform in SOCIAL:
        return {'MP3':'mp3'} if audio else {'MP4 · 720p':'720'}
    return AUDIO_FORMATS if audio else VIDEO_FORMATS


def download_extension(fmt):
    if fmt in AUDIO_FORMATS.values():return 'ogg' if fmt=='vorbis' else fmt
    if fmt.startswith('MOV'):return 'mov'
    return 'webm' if fmt=='8k' else 'mp4'


class DownloadError(Exception):
    """Only safe, local messages may be shown. Request exceptions contain secrets."""


def check_link(url, remote=False):
    try:
        parts = urlsplit(url)
        host = parts.hostname
        if (not host or parts.username is not None or '\\' in url or
                any(c.isspace() or ord(c)<32 for c in url) or
                parts.scheme not in (['https'] if remote else ['http','https']) or
                host.rstrip('.').lower() == 'localhost' or '.' not in host):
            raise ValueError
        port = parts.port
        if remote:
            addresses = socket.getaddrinfo(host,port or 443,type=socket.SOCK_STREAM)
            if not addresses or any(not ipaddress.ip_address(x[4][0]).is_global for x in addresses):
                raise ValueError
        else:
            if len(url)>2000:raise ValueError
            try:address = ipaddress.ip_address(host)
            except ValueError:address = None
            if address and not address.is_global:raise ValueError
    except (ValueError,TypeError,AttributeError,OSError,UnicodeError):
        raise DownloadError('Invalid service link.' if remote else 'Paste one public video URL (up to 2,000 characters).') from None
    return url


def service_error(data,status):
    code = data.get('error_code')
    if status==401 or code=='invalid_api_key':return 'Invalid API key. Replace it in Downloads.'
    if code=='insufficient_balance' or 'not enough balance' in str(data.get('message','')).lower():
        return 'Insufficient balance. Check your Video Download API account.'
    if status==429:return 'Provider rate limit reached. Wait before trying again.'
    if 'duration' in str(code).lower():return 'Video exceeds the duration limit for this quality.'
    return 'Provider could not prepare this video. Check availability, duration and format.'


def read_job(session,url,params=None):
    with session.get(url,params=params,headers={'Accept':'application/json'},
                     allow_redirects=False,timeout=(10,30)) as response:
        try:data=response.json()
        except ValueError:data={}
        if not isinstance(data,dict):data={}
        if response.status_code!=200:
            raise DownloadError(service_error(data,response.status_code))
        if not data:raise DownloadError('Invalid provider reply. Check your dashboard before submitting again.')
        return data


def save_download(session,url,folder,name,fmt,stop,report):
    import continuation
    folder.mkdir(parents=True,exist_ok=True)
    ext=download_extension(fmt)
    target=folder/('DL_'+safe_name(name,72)+'_'+uuid.uuid4().hex[:12]+'.'+ext)
    temp=target.with_suffix('.part')
    try:
        for _ in range(6):
            if stop.is_set():raise DownloadError('Stopped locally.')
            with session.get(check_link(url,True),stream=True,allow_redirects=False,timeout=(10,30)) as response:
                if response.is_redirect:
                    url=urljoin(url,response.headers['Location'])
                    continue
                if response.status_code!=200:raise DownloadError('File unavailable. The download link may have expired.')
                size=int(response.headers.get('Content-Length') or 0)
                received=0
                with temp.open('xb') as out:
                    for chunk in response.iter_content(512*1024):
                        if stop.is_set():raise DownloadError('Stopped locally.')
                        out.write(chunk)
                        received+=len(chunk)
                        report(min(99,int(100*received/size)) if size else -1,f'Saving · {received/1048576:.1f} MB')
                if not received or (size and received!=size):raise DownloadError('Incomplete file. Retry the same job.')
                break
        else:raise DownloadError('Too many redirects from the download server.')
        report(-1,'Checking file…')
        # Restrict FFmpeg to local media containers. Never follow a playlist.
        formats={'mp4':'mov','mov':'mov','m4a':'mov','webm':'matroska','opus':'ogg'}
        info=continuation.run(['-protocol_whitelist','file','-f',formats.get(ext,ext),'-i',str(temp)],False).stderr
        streams=[l for l in info.splitlines() if l.strip().startswith('Stream #') and 'attached pic' not in l]
        audio=fmt in AUDIO_FORMATS.values()
        if audio and (not any('Audio:' in l for l in streams) or any('Video:' in l for l in streams)):
            raise DownloadError('The service did not return an audio-only file.')
        if not audio and not any('Video:' in l for l in streams):
            raise DownloadError('No video stream found in the requested format.')
        if stop.is_set():raise DownloadError('Stopped locally.')
        temp.replace(target)
        return target
    finally:
        temp.unlink(missing_ok=True)


def extract_mp3(video,folder,stop,report):
    import continuation,subprocess
    report(-1,'Extracting MP3 locally…')
    target=folder/video.with_suffix('.mp3').name
    try:
        continuation.run(['-protocol_whitelist','file','-f','mov','-i',str(video),
                          '-map','0:a:0','-vn','-map_metadata','-1','-c:a','libmp3lame',
                          '-q:a','2','-f','mp3',str(video.with_suffix('.mp3'))])
    except (subprocess.SubprocessError,OSError,RuntimeError):
        raise DownloadError('MP3 extraction failed. The clip may have no audio or FFmpeg may be unavailable.') from None
    if stop.is_set():raise DownloadError('Stopped locally.')
    video.with_suffix('.mp3').replace(target)
    return target


def download_media(source,fmt,key,folder,resume,stop,report):
    """Return (local path, progress URL for retry, safe status). No automatic resubmission."""
    try:
        platform=source_platform(source)
        if fmt not in format_choices(platform,fmt in AUDIO_FORMATS.values()).values():
            raise DownloadError('Choose a supported format.')
        if stop.is_set():raise DownloadError('Stopped locally.')
        local_audio=platform=='Instagram' and fmt=='mp3'
        request_fmt='720' if local_audio else fmt
        endpoint=CLASSIC_API if platform in ('TikTok','Instagram') else DOWNLOAD_API
        with requests.Session() as session:
            session.trust_env=False
            if not resume:
                check_link(source)
                if not key:raise DownloadError('Choose a quality and enter your API key.')
                report(-1,'Requesting download…')
                data=read_job(session,endpoint,dict(url=source,format=request_fmt,apikey=key))
                if data.get('success') in (False,0) or not (data.get('progress_url') or data.get('id')):
                    raise DownloadError(service_error(data,200))
                resume=data.get('progress_url') or 'https://p.savenow.to/ajax/progress.php?'+urlencode({'id':data['id']})
            if not isinstance(resume,str) or (key and len(key)>5 and key in resume):
                resume=None
                raise DownloadError('Unexpected progress link. Check your dashboard before submitting again.')
            check_link(resume,True)
            deadline=time.monotonic()+1800
            while not stop.is_set():
                data=read_job(session,resume)
                progress=int(data.get('progress',-1))
                if stop.is_set():break
                if not 0<=progress<=1000:raise DownloadError('Missing or invalid job progress.')
                if progress==1000:
                    if data.get('success') not in (1,True) or not data.get('download_url'):
                        resume=None
                        raise DownloadError(service_error(data,200))
                    name=data.get('title') or 'Download'
                    if local_audio:
                        folder.mkdir(parents=True,exist_ok=True)
                        with tempfile.TemporaryDirectory(dir=folder,prefix='.reel-') as tmp:
                            clip=save_download(session,data['download_url'],Path(tmp),name,request_fmt,stop,report)
                            path=extract_mp3(clip,folder,stop,report)
                    else:
                        path=save_download(session,data['download_url'],folder,name,fmt,stop,report)
                    return path,None,'Saved · '+path.name
                report(progress//10,f'Preparing file · {progress/10:g}%')
                if time.monotonic()>deadline:raise DownloadError('Still preparing. Resume this job later.')
                stop.wait(3)
            raise DownloadError('Stopped locally. The provider may still finish and charge for this job.')
    except DownloadError as exc:message=str(exc)
    except requests.RequestException:
        message='Connection interrupted.' if resume else 'Request status unknown. Check your dashboard before submitting again.'
    except OSError:message='Could not save the file. Check disk space and folder permissions.'
    except Exception:message='Unexpected provider response or media error. Check your dashboard before submitting again.'
    return None,resume,message


# Local engine runs outside Studio's Python process. Never pass provider keys to it.
import json, subprocess, sys, threading
LOCAL_ROOT = Path(__file__).resolve().parent/'.download-tools'/sys.implementation.cache_tag
LOCAL_AUDIO = {'MP3':'mp3','M4A':'m4a','WAV':'wav','FLAC':'flac'}
LOCAL_HEIGHTS = (360,480,720,1080,1440,2160,4320)


def local_choices(audio,available=None):
    if audio:return LOCAL_AUDIO
    heights=LOCAL_HEIGHTS if available is None else available
    return {'MP4 · Best':'best',**{f'MP4 · Up to {n}p':str(n) for n in heights}}


def local_command(folder=None):
    folder=folder or LOCAL_ROOT/'current'
    if (folder/'yt_dlp'/'__main__.py').is_file():
        # -I excludes the working directory and user PYTHONPATH.
        return [sys.executable,'-I','-c',
                "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module('yt_dlp',run_name='__main__')",
                str(folder)]
    return []


def local_process(args,stop,timeout,cwd=None,report=None):
    env={k:v for k,v in os.environ.items() if not k.upper().endswith(('_KEY','_TOKEN','_SECRET','_PASSWORD'))}
    if stop.is_set():raise DownloadError('Stopped locally.')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          cwd=cwd,env=env,creationflags=flags,start_new_session=os.name!='nt')
    lines=[]
    def read():
        for raw in proc.stdout:
            text=raw.decode('utf-8','replace').strip()
            if text.startswith('PCT=') and report:
                try:pct=int(float(text[4:].strip(' %')))
                except (ValueError,OverflowError):continue
                report(max(0,min(99,pct)),f'Local download · {pct}%')
            elif len(lines)<100 and len(text)<65536:lines.append(text)
    reader=threading.Thread(target=read,daemon=True)
    reader.start()
    deadline=time.monotonic()+timeout
    try:
        while proc.poll() is None:
            if stop.wait(.15):raise DownloadError('Stopped locally.')
            if time.monotonic()>deadline:raise DownloadError('Local operation timed out.')
    finally:
        if proc.poll() is None:
            if os.name=='nt':
                subprocess.run(['taskkill','/T','/F','/PID',str(proc.pid)],capture_output=True,creationflags=flags)
            else:
                import signal
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
            if proc.poll() is None:proc.kill()
        proc.wait()
        reader.join()
        proc.stdout.close()
    if stop.is_set():raise DownloadError('Stopped locally.')
    if proc.returncode:raise DownloadError('Local processing failed.')
    return lines


def install_local(stop,report):
    report(-1,'Installing the latest stable yt-dlp…')
    root=LOCAL_ROOT
    root.mkdir(parents=True,exist_ok=True)
    current=root/'current'
    with tempfile.TemporaryDirectory(dir=root) as temp:
        stage=Path(temp)/'packages'
        local_process([sys.executable,'-I','-m','pip','--isolated','install','--disable-pip-version-check',
                       '--no-input','--only-binary=:all:','--target',str(stage),'yt-dlp[default]'],stop,300)
        cmd=local_command(stage)
        if not cmd:raise DownloadError('yt-dlp installation incomplete.')
        version=local_process(cmd+['--ignore-config','--no-plugin-dirs','--version'],stop,30)[-1]
        previous=Path(temp)/'previous'
        if current.exists():current.rename(previous)
        try:stage.rename(current)
        except OSError:
            if previous.exists():previous.rename(current)
            raise
    return version


def local_args(source):
    import continuation
    check_link(source)
    host=urlsplit(source).hostname
    if any(not ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(host,None,type=socket.SOCK_STREAM)):
        raise DownloadError('Only public links are supported.')
    cmd=local_command()
    if not cmd:raise DownloadError('Install yt-dlp first.')
    args=cmd+['--ignore-config','--no-plugin-dirs','--no-remote-components',
        '--no-playlist','--playlist-end','1','--no-cache-dir','--no-warnings','--no-color',
        '--socket-timeout','20','--retries','2','--encoding','utf-8','--ffmpeg-location',continuation.ffmpeg()]
    if shutil.which('node'):args+=['--js-runtimes','node']
    return args


def local_options(source,stop,report):
    report(-1,'Checking available formats…')
    args=local_args(source)+['--simulate','--print','%(formats.:.{height,vcodec,acodec,has_drm})j','--',source]
    lines=local_process(args,stop,90)
    formats=json.loads(lines[-1])
    usable=[f for f in formats if not f.get('has_drm')]
    heights=sorted({f['height'] for f in usable if f.get('vcodec')!='none' and type(f.get('height')) is int and f['height']>0})
    return heights,any(f.get('acodec') not in (None,'none') for f in usable)


def local_download(source,fmt,folder,stop,report):
    import continuation
    audio=fmt in LOCAL_AUDIO.values()
    if not audio and fmt!='best' and not (fmt.isdecimal() and 0<int(fmt)<=100000):
        raise DownloadError('Choose a local format.')
    report(-1,'Finding media locally…')
    args=local_args(source)
    bound='' if fmt=='best' else f'[height<={fmt}]'
    selector='ba/b' if audio else f'bv*{bound}+ba/b{bound}/bv{bound}'
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder,prefix='.local-') as tmp:
        args+=['--no-simulate','--newline','--progress','--progress-template','download:PCT=%(progress._percent_str)s',
               '--print','before_dl:NAME=%(title)j','--print','after_move:FILE=%(filepath)j',
               '-f',selector,'-o','input.%(ext)s','--',source]
        lines=local_process(args,stop,7200,tmp,report)
        files=[Path(json.loads(x[5:])) for x in lines if x.startswith('FILE=')]
        if len(files)!=1:raise DownloadError('Choose a single public post.')
        path=(Path(tmp)/files[0]).resolve()
        if path.parent!=Path(tmp).resolve() or not path.is_file():raise DownloadError('Local file unavailable.')
        name=next((json.loads(x[5:]) for x in lines if x.startswith('NAME=')),'Download')
        ext=fmt if audio else 'mp4'
        output=Path(tmp)/('result.'+ext)
        report(-1,'Preparing '+ext.upper()+'…')
        common=[continuation.ffmpeg(),'-nostdin','-v','error','-protocol_whitelist','file','-i',str(path),'-map_metadata','-1']
        if audio:
            opts={'mp3':['libmp3lame','-q:a','2'],'wav':['pcm_s16le'],'flac':['flac'],'m4a':['aac','-b:a','192k']}
            local_process(common+['-map','0:a:0','-vn','-c:a',*opts[fmt],str(output)],stop,3600)
        else:
            streams=['-map','0:V:0','-map','0:a:0?']
            try:local_process(common+streams+['-c','copy','-movflags','+faststart',str(output)],stop,3600)
            except DownloadError:
                if stop.is_set():raise
                report(-1,'Converting to MP4…')
                local_process(common+streams+['-y','-c:v','libx264','-preset','veryfast','-c:a','aac',str(output)],stop,7200)
        if stop.is_set() or not output.stat().st_size:raise DownloadError('No file saved.')
        target=folder/('DL_'+safe_name(name,72)+'_'+uuid.uuid4().hex[:12]+'.'+ext)
        output.replace(target)
        return target


def run_local(action,source,fmt,folder,stop,report):
    try:
        if action=='install':
            version=install_local(stop,report)
            return version,'yt-dlp '+version+' ready.'
        if action=='check':return local_options(source,stop,report),'Available formats checked.'
        path=local_download(source,fmt,folder,stop,report)
        return path,'Saved locally · '+path.name
    except Exception:
        if stop.is_set():return None,'Stopped locally.'
        if action=='install':return None,'Setup failed. Check your internet connection and Studio folder permissions.'
        hint='Check that the post is public or update yt-dlp.'
        if source_platform(source)=='YouTube' and not (shutil.which('deno') or shutil.which('node')):
            hint='YouTube may need Deno or a recent Node.js on PATH. Restart Studio after installation.'
        return None,'Local request failed. '+hint
