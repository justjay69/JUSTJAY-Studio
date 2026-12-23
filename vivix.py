"""Vivix W1.2 direct API adapter; no quote or automatic submission retry."""
import requests, mimetypes, math
from pathlib import Path
from urllib.parse import urlparse, quote
from PIL import Image
BASE='https://api.vivix.ai'
MODELS={'vivix-w1.2':'W1.2','vivix-w1.2-auto':'W1.2 Auto','vivix-w1.2-fast':'W1.2 Fast','vivix-w1.2-ultrafast':'W1.2 Ultra Fast'}
SERVICE='JUSTJAY Studio Vivix'
class Vivix:
    def __init__(self,key): self.key=key
    def call(self,method,path,**kwargs):
        r=requests.request(method,BASE+path,headers={'Authorization':'Bearer '+self.key},timeout=(15,180),allow_redirects=False,**kwargs)
        if not r.ok: raise RuntimeError(f'Vivix HTTP {r.status_code}: {r.text[:1000]}')
        d=r.json()
        if d.get('code')!=0: raise RuntimeError(f"Vivix {d.get('code')}: {d.get('message')}")
        return d['data']
    def video_balance(self):
        data=self.call('GET','/v1/balance',params={'scope':'W'})
        for ledger in data['balances']:
            if ledger.get('scope')=='W':
                amount=ledger.get('available')
                if type(amount) in (int,float) and math.isfinite(amount):
                    return amount
        raise ValueError('Vivix video balance unavailable')

    def upload(self,p,kind='Image'):
        p=Path(p); mime=validate_file(p,kind)
        endpoint={'Image':'images','Video':'videos','Audio':'audios'}[kind]
        with p.open('rb') as f:return self.call('POST','/v1/files/'+endpoint,files={'file':(p.name,f,mime)})['url']
    def submit(self,body):return self.call('POST','/v1/videos/jobs',json=body)['results'][0]
    def poll(self,id):return self.call('GET','/v1/videos/jobs/'+quote(id,safe=''))
    def download(self,url,p):
        if urlparse(url).scheme!='https':raise ValueError('Expected HTTPS video URL')
        with requests.get(url,stream=True,timeout=(15,180)) as r:
            r.raise_for_status()
            with open(p,'wb') as f:
                for chunk in r.iter_content(262144):f.write(chunk)

from continuation import probe
MIMES={'Video':{'.mp4':'video/mp4','.mov':'video/quicktime','.webm':'video/webm'},'Audio':{'.wav':'audio/wav','.mp3':'audio/mpeg','.m4a':'audio/mp4','.ogg':'audio/ogg','.webm':'audio/webm'}}
def validate_file(p,kind,allow_large_image=False):
    p=Path(p)
    if p.stat().st_size>(20 if kind=='Video' else 10)*1_000_000 and not (kind=='Image' and allow_large_image):raise ValueError(p.name+': exceeds Vivix file size limit')
    if kind=='Image':
        with Image.open(p) as im:
            if not .25<=im.width/im.height<=4:raise ValueError('Image ratio must be between 1:4 and 4:1')
            mime={'JPEG':'image/jpeg','PNG':'image/png','WEBP':'image/webp','HEIF':'image/heic','HEIC':'image/heic'}.get(im.format)
    else:
        mime=MIMES.get(kind,{}).get(p.suffix.lower());duration,video,audio=probe(p)
        if not 0<duration<=15:raise ValueError(p.name+': reference duration must be at most 15 seconds; trim first')
        if (kind=='Video' and not video) or (kind=='Audio' and (not audio or video)):raise ValueError('Incorrect media stream type: '+p.name)
    if not mime:raise ValueError('Unsupported Vivix format: '+p.name)
    return mime

def reference_stats(refs,allow_large_image=False):
    counts={'Image':0,'Video':0,'Audio':0}; totals={'Video':0.,'Audio':0.}; keys=set()
    for kind,role,p in refs:
        validate_file(p,kind,allow_large_image)
        if role!='Reference':
            if kind!='Image' or role not in ('First frame','Last frame') or role in keys:raise ValueError('Invalid or duplicate keyframe')
            keys.add(role);continue
        counts[kind]+=1
        if kind in totals:totals[kind]+=probe(p)[0]
    if keys and sum(counts.values()):raise ValueError('Keyframes cannot be combined with OMNI references')
    if any(counts[k]>n for k,n in [('Image',8),('Video',4),('Audio',4)]) or any(t>20 for t in totals.values()):raise ValueError('Vivix reference count or combined duration exceeds limit')
    return counts['Image'],totals['Video'],totals['Audio'],len(keys)

def attach_references(job,refs,upload):
    for kind,role,p in refs:
        url=upload(p,kind)
        if role=='Reference':job.setdefault({'Image':'ref_images','Video':'ref_videos','Audio':'ref_audios'}[kind],[]).append({'url':url})
        else:job[{'First frame':'first_frame_image','Last frame':'last_frame_image'}[role]]=url
