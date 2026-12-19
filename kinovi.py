"""Kinovi API-key client, using the documented stateless MCP HTTP endpoint.
Docs: https://kinovi.ai/docs/mcp . No paid request is retried automatically.
"""
import json, math, mimetypes, re, uuid
from pathlib import Path
from urllib.parse import urlparse
import requests
import jsonschema

SERVICE = 'JUSTJAY Studio Kinovi'
MCP = 'https://kinovi.ai/api/mcp'

class Kinovi:
    def __init__(self, key):
        self.key = key
        self.headers = {'Authorization': 'Bearer '+key, 'Accept': 'application/json, text/event-stream', 'Content-Type': 'application/json'}

    def rpc(self, method, params=None, notification=False):
        body = {'jsonrpc':'2.0', 'method':method}
        if params is not None: body['params'] = params
        if not notification: body['id'] = uuid.uuid4().hex
        try:
            with requests.post(MCP, headers=self.headers, json=body, timeout=(15,90), allow_redirects=False) as r:
                if not 200 <= r.status_code < 300:
                    raise RuntimeError(f'Kinovi HTTP {r.status_code}: check credentials or provider status.')
                if notification: return None
                if 'text/event-stream' in r.headers.get('Content-Type',''):
                    messages=[]
                    for event in re.split(r'\r?\n\r?\n',r.text):
                        data='\n'.join(line[5:].lstrip() for line in event.splitlines() if line.startswith('data:'))
                        if data: messages.append(json.loads(data))
                    reply=next((m for m in messages if m.get('id')==body['id']),None)
                else: reply=r.json()
        except requests.RequestException as e:
            raise RuntimeError('Kinovi network request failed: '+type(e).__name__+'. Check dashboard before retrying a submission.') from None
        if not isinstance(reply,dict) or reply.get('id')!=body['id']: raise RuntimeError('Unexpected Kinovi RPC response')
        if reply.get('error'): raise RuntimeError('Kinovi RPC: '+str(reply['error'].get('message','error')).replace(self.key,'[redacted]'))
        return reply.get('result')

    def connect(self):
        result=self.rpc('initialize',{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'JUSTJAY Studio','version':'0.7.0'}})
        if not isinstance(result,dict) or not result.get('protocolVersion'): raise RuntimeError('Invalid Kinovi MCP handshake')
        self.headers['MCP-Protocol-Version']=result['protocolVersion']
        self.rpc('notifications/initialized',notification=True)
        return self

    def call(self, name, **args):
        r=self.rpc('tools/call',{'name':name,'arguments':args})
        if not isinstance(r,dict): raise RuntimeError('Invalid Kinovi tool response')
        payload=r.get('structuredContent')
        if payload is None:
            content=r.get('content',[])
            for item in content:
                if item.get('type')=='text':
                    try: payload=json.loads(item['text']);break
                    except (ValueError,KeyError): pass
        if r.get('isError') or (isinstance(payload,dict) and payload.get('error') and name!='get_task'):
            raise RuntimeError('Kinovi '+name+': '+str(payload or 'Tool rejected request').replace(self.key,'[redacted]'))
        if payload is None: raise RuntimeError('Unrecognized Kinovi '+name+' response')
        return payload

    def catalog(self):
        rows={}; offset=0; limit=50
        for _ in range(200):
            data=self.call('list_models',limit=limit,offset=offset)
            page=data if isinstance(data,list) else data.get('models',data.get('items',data.get('data')))
            if not isinstance(page,list): raise RuntimeError('Unknown Kinovi catalog shape; see Model info / log')
            if not page: break
            before=len(rows)
            for m in page:
                if not isinstance(m,dict): raise RuntimeError('Invalid Kinovi catalog entry')
                mid=m.get('modelId') or m.get('id') or m.get('model_id')
                if not isinstance(mid,str) or not mid: raise RuntimeError('Catalog entry missing model ID')
                media=str(m.get('mediaType') or m.get('type') or m.get('category') or '').lower()
                kind=next((k for k in ('video','image','audio') if k in media),'other')
                rows[mid]={**m,'id':mid,'display_name':m.get('name') or m.get('displayName') or mid,'type':kind}
            if len(rows)==before: raise RuntimeError('Kinovi catalog pagination repeated a page')
            offset+=len(page)
            if isinstance(data,dict):
                pagination=data.get('pagination') or {}
                total=pagination.get('total',data.get('total')) if isinstance(pagination,dict) else data.get('total')
                if isinstance(total,int) and offset>=total:break
                if data.get('hasMore') is False or isinstance(pagination,dict) and pagination.get('hasMore') is False:break
        else: raise RuntimeError('Kinovi catalog pagination safety limit reached')
        return list(rows.values())

    def upload(self,path):
        path=Path(path)
        content_type=mimetypes.guess_type(path.name)[0]
        args={'fileName':path.name[:150] if len(path.name)<150 else 'reference'+path.suffix}
        if content_type: args['contentType']=content_type
        d=self.call('create_upload_url',**args)
        for k in ('uploadUrl','url'):
            if urlparse(d[k]).scheme!='https': raise RuntimeError('Invalid Kinovi upload URL')
        with path.open('rb') as f:
            try:
                r=requests.put(d['uploadUrl'],data=f,headers={'Content-Type':d['contentType']},timeout=(15,300),allow_redirects=False)
                if not 200<=r.status_code<300:raise RuntimeError(f'Kinovi storage HTTP {r.status_code}')
            except requests.RequestException:raise RuntimeError('Kinovi reference upload failed') from None
        return d['url']

    def estimate(self,mid,inputs):
        d=self.call('estimate_cost',modelId=mid,inputs=inputs)
        n=d.get('credits')
        if isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n) or n<0:raise RuntimeError('Kinovi did not return a valid credit estimate')
        return n

    def submit(self,mid,inputs,cap):
        if type(cap) is not int or cap<0:raise ValueError('Credit ceiling must be a nonnegative integer')
        d=self.call('create_task',modelId=mid,inputs=inputs,maxCredits=cap)
        if not d.get('taskId'):raise RuntimeError('No task ID returned. Check Kinovi dashboard before resubmitting.')
        return d

    def poll(self,task_id):return self.call('get_task',taskId=task_id)

    @staticmethod
    def download(url,path):
        if urlparse(url).scheme!='https':raise RuntimeError('Invalid Kinovi result URL')
        try:
            with requests.get(url,stream=True,timeout=(15,180)) as r:
                r.raise_for_status()
                with open(path,'wb') as f:
                    for b in r.iter_content(256*1024):f.write(b)
        except requests.RequestException:raise RuntimeError('Kinovi result download failed; resume job') from None

# Map only fields explicitly published by the selected model. Ambiguous or unsupported
# roles fail closed rather than silently dropping references or sending guessed keys.
def reference_field(schema, kind, role):
    props=schema.get('properties',{})
    if role=='First frame':names=['firstFrameUrl','startFrameUrl','firstImageUrl','startImageUrl','first_frame_url','start_frame_url','firstFrame','startFrame','imageUrl']
    elif role=='Last frame':names=['lastFrameUrl','endFrameUrl','lastImageUrl','endImageUrl','last_frame_url','end_frame_url','lastFrame','endFrame']
    else:
        prefix=kind.lower();names=[prefix+'Urls','reference'+kind+'Urls',prefix+'_urls','reference_'+prefix+'_urls',prefix+'Url',prefix+'_url','uploadedUrls','urls']
    return next((k for k in names if k in props and props[k].get('type') in ('array','string')),None)

# The combined HappyWan MCP route requires a mode even when its projected
# JSON Schema marks it optional (confirmed by create_task invalid_params).
# Dedicated routes and unrelated models are intentionally unchanged.
HAPPYWAN_COMBINED = 'happywan-video-generation'

def apply_model_mode(model_id, schema, inputs, refs):
    if model_id != HAPPYWAN_COMBINED:
        return
    keyframes = [r for r in refs if r[1] in ('First frame', 'Last frame')]
    references = [r for r in refs if r[1] not in ('First frame', 'Last frame')]
    if keyframes and references:
        raise ValueError('HappyWan: choose either first/last frames or ordinary references, not both.')
    if any(kind != 'Image' for kind, _, _ in keyframes):
        raise ValueError('HappyWan: first/last frames must be images.')
    if len({role for _, role, _ in keyframes}) != len(keyframes):
        raise ValueError('HappyWan: choose at most one first frame and one last frame.')
    mode = 'keyframe' if keyframes else 'reference'
    prop = schema.get('properties', {}).get('mode')
    if prop is not None and not jsonschema.Draft7Validator(prop).is_valid(mode):
        raise ValueError(f'HappyWan: the live contract does not support {mode} mode. Choose a dedicated model.')
    if prop is None and schema.get('additionalProperties') is False:
        raise ValueError('HappyWan: the live contract omits its required mode field. Refresh models or choose a dedicated route.')
    inputs['mode'] = mode


def build_inputs(schema,values,prompt,refs,upload,model_id=None):
    if not isinstance(schema,dict) or schema.get('type')!='object':raise ValueError('No usable JSON Schema for this model')
    props=schema.get('properties',{})
    inputs={k:v for k,v in values.items() if v is not None and k in props}
    for k,p in props.items():
        if 'const' in p: inputs[k]=p['const']
    apply_model_mode(model_id,schema,inputs,refs)
    if 'prompt' in props:inputs['prompt']=prompt
    elif prompt.strip():raise ValueError('This model has no prompt field; enter text in its specific model settings instead.')
    mapped={}
    for kind,role,path in refs:
        k=reference_field(schema,kind,role)
        if not k:raise ValueError(f'{kind} / {role} is not mapped by this model schema. Choose a compatible model or remove the reference.')
        if not Path(path).is_file():raise ValueError('Missing reference: '+Path(path).name)
        if k in inputs and inputs[k] not in ([], ''):raise ValueError(f'Reference field {k} already contains manual input; clear it first.')
        mapped.setdefault(k,[]).append(path)
    for k,paths in mapped.items():
        p=props[k]
        if p.get('type')=='string' and len(paths)!=1:raise ValueError(f'{k} accepts one reference')
        if 'maxItems' in p and len(paths)>p['maxItems']:raise ValueError(f'{k} accepts at most {p["maxItems"]} references')
        inputs[k]=['https://example.invalid/ref'+str(i) for i in range(len(paths))] if p.get('type')=='array' else 'https://example.invalid/ref'
    # Check shape before any transfer, then check exact real payload again.
    jsonschema.validate(inputs,schema)
    for k,paths in mapped.items():
        urls=[upload(p) for p in paths];inputs[k]=urls if props[k]['type']=='array' else urls[0]
    jsonschema.validate(inputs,schema)
    return inputs

# Read only the public Model / Maker / Unit / From table. Never send MCP headers.
from html.parser import HTMLParser

class _RateTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells=[]
        self.cell=None
        self.rates={}
        self.conflicts=set()

    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.cells=[]
        if tag=='td':self.cell=[]

    def handle_data(self,data):
        if self.cell is not None and data.strip():self.cell.append(data.strip())

    def handle_endtag(self,tag):
        if tag=='td' and self.cell is not None:
            self.cells.append(self.cell)
            self.cell=None
        if tag!='tr' or len(self.cells)!=4:return
        model,_,units,amount=self.cells
        if len(model)<2:return
        unit=' '.join(units).removeprefix('Unit ').removeprefix('per ').lower()
        if unit not in ('second','image','1k tokens','4 images','run','minute','video'):return
        price=re.fullmatch(r'(?:From)?\$(\d+(?:\.\d+)?)',''.join(amount))
        if not price:return
        mid=model[-1]
        value=float(price[1])
        if not math.isfinite(value) or value<=0:return
        row=(value,unit)
        if mid in self.rates and self.rates[mid]!=row:
            self.conflicts.add(mid)
            self.rates.pop(mid)
        if mid not in self.conflicts:self.rates[mid]=row

def public_rates():
    try:
        with requests.get('https://kinovi.ai/pricing',headers={'Accept-Language':'en'},
                          timeout=(6,12),allow_redirects=False,stream=True) as response:
            if response.status_code!=200:return {}
            page=bytearray()
            for block in response.iter_content(65536):
                page.extend(block)
                if len(page)>4000000:return {}
        table=_RateTable()
        table.feed(page.decode('utf-8'))
        table.close()
        return table.rates
    except (requests.RequestException,ValueError,AssertionError):
        return {}

def attach_public_rates(models,rates):
    for m in models:
        mid=m['id']
        m.pop('_public_rate',None)
        if mid in rates:
            m['_public_rate']=(*rates[mid],mid)
            continue
        # Some combined model IDs have separate public pages for each mode.
        variants=[mid+suffix for suffix in ('-text-to-image','-edit','/text-to-video','/image-to-video','/reference-to-video')
                  if mid+suffix in rates]
        if len(variants)>=2 and len({rates[k][1] for k in variants})==1:
            cheapest=min(variants,key=lambda k:rates[k][0])
            m['_public_rate']=(*rates[cheapest],cheapest)
    return models
