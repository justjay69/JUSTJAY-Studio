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
                         ('Facebook',('facebook.com','fb.watch','fb.com','fb.me'))]:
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
