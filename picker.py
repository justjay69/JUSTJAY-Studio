"""Presentation helpers. Never request a quote or create a task."""
import json, sqlite3, time
from contextlib import closing, contextmanager
import math
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QSizePolicy
from vivix_pricing import DEFAULT

def number(v):
    if isinstance(v,bool):return None
    try:n=float(v)
    except (ValueError,TypeError):return None
    return n if math.isfinite(n) and n>=0 else None

def prices(o,p,m,rate):
    return price_info(o,p,m,rate)[:2]

def rate_key(amount,unit,currency='USD'):
    value=number(amount)
    unit=str(unit or '').strip().casefold()
    if value is None or not unit:return None
    if unit in ('s','sec','seconds'):unit='second'
    return currency,unit,value

def price_info(o,p,m,rate):
    mid=m['id']
    if p=='dreamina':return 'Live quote',[m['canonical'],'Modes: '+', '.join(m['modes']),'Approve the maximum in Dreamina credits before generating.'],None
    if p=='mart':
        data={**m,**o.model_cache.get(mid,{})}
        if 'pricing' in m:data['pricing']=m['pricing']
        v,u=rate(data)
        prefix=f'${v:g}/{u}' if v is not None else 'Live quote'
        detail=[]
        pricing=data.get('pricing') or {}
        for row in pricing.get('resolutions') or []:
            if not isinstance(row,dict):continue
            n=number(row.get('usd'))
            if n is not None:
                unit=row.get('unit') or u
                detail.append(f"{row.get('resolution','')}    ${n:g}"+(f'/{unit}' if unit else ''))
        if pricing.get('routes'):detail.append(str(pricing['routes'])+' routes')
        return prefix,detail,rate_key(v,u)
    if p=='vivix':
        rates=o.cfg.get('vivix_pricing',DEFAULT).get('rates',{}).get(mid,{})
        values=[(k,number(v)) for k,v in rates.items() if number(v) is not None]
        if not values:return 'See rates',[],None
        base=min(v for k,v in values)
        return f'From ${base:g}/s', ['Configured base estimates']+[f'{k}    ${v:g}/s' for k,v in values]+['Reference charges may apply.'],rate_key(base,'s')
    if m.get('_public_rate'):
        value,unit,source=m['_public_rate']
        short='s' if unit=='second' else unit
        detail=['Kinovi public starting rate · USD']
        if source!=mid:detail.append('Lowest listed mode: '+source)
        detail.append('Settings and references may change the cost. Validate live credits before generating.')
        return f'From ${value:g}/{short}',detail,rate_key(value,unit)
    data=m.get('pricing')
    if not isinstance(data,dict):data={}
    for record in (data,m):
        n=number(record.get('creditsPerSecond'))
        if n is not None:return f'{n:g} cr/s',['Catalog credits per second'],rate_key(n,'s','credits')
        n=number(record.get('credits'))
        unit=record.get('unit')
        if n is not None and isinstance(unit,str) and unit.strip():
            return f'{n:g} cr/{unit}', ['Catalog rate in Kinovi credits'],rate_key(n,unit,'credits')
    return 'Live quote',['Select this model and validate the live price for your settings.'],None

def setup(o,l,mr):
    o.shell.top.removeWidget(o.browse_button)
    o.model.hide()
    o.filter_toggle.hide()
    o.filter_panel.hide()
    o.browse_button.setObjectName('changeModel')
    o.browse_button.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
    o.browse_button.setMinimumHeight(42)
    o.browse_button.setCursor(Qt.PointingHandCursor)
    o.browse_button.setStyleSheet('QPushButton#changeModel {text-align:left;background:#27213f;border:1px solid #695397;color:#f0eaff;font-size:14px;font-weight:600;padding:9px 12px;} QPushButton#changeModel:hover {background:#33285a;border-color:#af92ff;}')
    mr.insertWidget(0,o.browse_button,1)
    o.browse_button.show()
    # Favorites are local to Studio and available even on Vivix.
    if o.star in o.provider_widgets:
        o.provider_widgets.remove(o.star)
    o.star.show()
    o.star.setCursor(Qt.PointingHandCursor)
    o.star.setCheckable(True)
    o.star.setFixedSize(42,42)
    o.star.setStyleSheet('QPushButton {font-size:20px;padding:0;} QPushButton:checked {color:#ffd477;background:#352d42;border-color:#90714a;}')
    o.info.setStyleSheet('color:#aca9c4;padding:0;font-size:12px;')
    def sync():
        m=o.model.currentData() or {}
        mid=m.get('id')
        starred=mid in o.cfg.get('favorites',[])
        o.star.setEnabled(bool(mid))
        o.star.setChecked(starred)
        o.star.setText('★' if starred else '☆')
        action=('Remove from favorites' if starred else 'Add to favorites') if mid else 'Choose a model first'
        o.star.setToolTip(action)
        o.star.setAccessibleName(action)
        title=str(m.get('display_name') or m.get('id') or 'Choose a model')
        if o.provider=='mart' and m:
            title=str(o.model_cache.get(m['id'],{}).get('display_name') or title)
        btn=o.browse_button
        full=btn.fontMetrics().elidedText(title,Qt.ElideMiddle,max(70,btn.width()-65))
        text='⌕    '+full.replace('&','&&')+'    ▾'
        if btn.text()!=text:
            btn.setText(text)
            btn.setToolTip(title+'\nClick to search models and compare rates')
    timer=QTimer(o)
    timer.setSingleShot(True)
    timer.timeout.connect(sync)
    o.picker_sync=lambda *_:timer.start(0)
    o.star.clicked.connect(sync)
    # The modal picker may change favorites even when dismissed without selection.
    o.browse_button.clicked.connect(sync)
    o.model.currentIndexChanged.connect(o.picker_sync)
    o.provider_select.currentIndexChanged.connect(o.picker_sync)
    for sig in (o.model.model().rowsInserted,o.model.model().rowsRemoved,o.model.model().modelReset):
        sig.connect(o.picker_sync)
    from PySide6.QtCore import QObject,QEvent
    class Watch(QObject):
        def eventFilter(self,obj,event):
            if event.type() in (QEvent.Resize,QEvent.Show,QEvent.LayoutRequest):timer.start(0)
            return False
    o.button_watch=Watch(o)
    o.browse_button.installEventFilter(o.button_watch)
    o.picker_sync()


class ModelStore:
    """Catalogs expire weekly. Checked model settings stay scoped to the account."""
    week = 7 * 86400

    def __init__(self, root, provider, key):
        import hashlib
        self.provider=provider
        self.limits={}
        self.path = root / 'model-cache.sqlite3'
        self.scope = provider + ':' + hashlib.sha256(key.encode()).hexdigest()
        self.stamp, self.rows, self.details = 0, [], {}
        if not key:return
        try:
            with self.connection() as db:
                self.limits=dict(db.execute('SELECT mid,seconds FROM durations WHERE scope=? AND (seconds IS NOT NULL OR checked>?)',(self.scope,time.time()-self.week)))
                record = db.execute('SELECT stamp,rows FROM catalogs WHERE scope=?',(self.scope,)).fetchone()
                if record:
                    stamp,raw = record
                    rows = json.loads(raw)
                    details = {mid:json.loads(data) for mid,data in db.execute(
                        'SELECT mid,data FROM details WHERE scope=?',(self.scope,))}
                    if isinstance(rows,list) and all(isinstance(m,dict) and m.get('id') for m in rows):
                        self.stamp,self.rows,self.details = stamp,rows,details
                        # Upgrade existing account-scoped catalogs before a refresh can evict their schemas.
                        if provider in ('mart','kinovi'):
                            found=self.read_limits(rows,details)
                            changes={k:v for k,v in found.items() if k not in self.limits or self.limits[k]!=v}
                            self.write_limits(db,changes)
                            self.limits.update(changes)
        except (sqlite3.Error,ValueError,TypeError):
            pass

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path,timeout=.25)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS catalogs(scope TEXT PRIMARY KEY,stamp REAL,rows TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS details(scope TEXT,mid TEXT,data TEXT,PRIMARY KEY(scope,mid))')
            db.execute('CREATE TABLE IF NOT EXISTS durations(scope TEXT,mid TEXT,seconds NUMERIC,checked REAL,PRIMARY KEY(scope,mid))')
            yield db

    def read_limits(self,rows,details):
        from duration_settings import max_duration
        found={}
        for row in rows:
            mid=row['id']
            try:value=max_duration(self.provider,row,details.get(mid))
            except (ValueError,TypeError,KeyError,AttributeError,OverflowError):continue
            if value is not None:found[mid]=value
        return found

    def write_limits(self,db,values):
        db.executemany('''INSERT INTO durations VALUES(?,?,?,?)
            ON CONFLICT(scope,mid) DO UPDATE SET seconds=excluded.seconds,checked=excluded.checked
            WHERE excluded.seconds IS NOT NULL OR durations.seconds IS NULL''',
            [(self.scope,mid,value,time.time()) for mid,value in values.items()])


    def fresh(self):
        return bool(self.rows and 0 <= time.time()-self.stamp < self.week)

    def save(self,rows,full,stamp):
        try:
            with self.connection() as db:
                if full:
                    if self.provider in ('mart','kinovi'):
                        self.write_limits(db,self.read_limits(rows,{}))
                    # A catalog refresh only lists models and rates. Keep per-model
                    # details even if a model temporarily disappears from the list.
                    db.execute('INSERT OR REPLACE INTO catalogs VALUES(?,?,?)',(self.scope,stamp,json.dumps(rows)))
                else:
                    db.execute('UPDATE catalogs SET rows=? WHERE scope=? AND stamp=?',(json.dumps(rows),self.scope,stamp))
        except (sqlite3.Error,ValueError,TypeError):
            return False
        return True

    def save_detail(self,mid,detail,stamp,model=None):
        if not isinstance(detail,dict):return
        try:
            with self.connection() as db:
                saved=db.execute('INSERT OR REPLACE INTO details SELECT scope,?,? FROM catalogs WHERE scope=? AND stamp=?',
                           (mid,json.dumps(detail),self.scope,stamp))
                if saved.rowcount:
                    value=self.read_limits([model or {'id':mid}],{mid:detail}).get(mid)
                    self.write_limits(db,{mid:value})
                    if value is not None or mid not in self.limits:self.limits[mid]=value
            # A lookup can finish after the picker closes and stops polling.
            if saved.rowcount and self.stamp==stamp:
                self.details[mid]=detail
        except (sqlite3.Error,ValueError,TypeError):
            pass


def model_page(provider, model):
    """Build public links locally. Never open a URL supplied by a catalog."""
    import re
    mid=model['id']
    valid=all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9._-]*',part) for part in mid.split('/'))
    if provider=='mart':
        if valid and '/' in mid:
            return 'Open model page','https://martllm.com/models/'+mid
        return 'Open MartLLM catalog','https://martllm.com/models'
    if provider=='kinovi':
        if not valid:return 'Open Kinovi catalog','https://kinovi.ai/models'
        if '/' in mid or mid.startswith('kling-'):
            slug=re.sub(r'[./]+','-',mid.lower())
            return 'Open model page','https://kinovi.ai/models/'+slug
        return 'Open model docs','https://kinovi.ai/docs/models/'+mid
    if provider=='vivix':
        return 'Open Vivix video guide','https://developers.vivix.ai/video-gen'
    if provider=='dreamina':
        name=(model.get('canonical','')+' '+model.get('display_name','')).lower()
        for family,version,path in [('seedance','2.5','seedance/seedance-2-5'),
                                    ('seedance','2.0','tools/seedance-2-0'),
                                    ('seedream','5.5','seedream/seedream-5-5')]:
            if re.search(family+r'[ _-]*v?'+version.replace('.',r'[._-]')+r'(?!\d)',name):
                return 'Open '+family.capitalize()+' '+version+' guide','https://dreamina.capcut.com/'+path
        return 'Open Dreamina','https://dreamina.capcut.com/'
    raise ValueError('Unknown provider')


def reference_info(provider, model, detail, video):
    """Return a sortable image count, compact label and Studio input details.
    None = unknown, -1 = accepts refs but no published count, 0 = no ordinary refs.
    """
    from kinovi import reference_field
    kinds = ('Image', 'Video', 'Audio') if video else ('Image',)
    counts = dict.fromkeys(kinds)
    notes = []
    frames = []
    required = set()

    def cap(value):
        return value if type(value) is int and value >= 0 else -1

    if provider == 'vivix':
        counts.update(Image=8, Video=4, Audio=4)
        frames = ['First', 'Last']
        notes += ['Use frames or references separately.', 'Video and audio each allow 20 s total, 15 s per file.']
    elif provider == 'dreamina':
        modes = model.get('modes') or {}
        mode = 'm2v' if video else 'i2i'
        if modes and mode not in modes:
            counts = dict.fromkeys(kinds, 0)
        elif mode in modes:
            rules = modes[mode].get('references') or {}
            total = cap(rules.get('max'))
            if total >= 0:
                notes.append(f'Combined limit · {total} files')
            for kind in kinds:
                rule = next((r for r in rules.get('types') or []
                             if str(r.get('mediaType')).lower() == kind.lower()), {})
                if rule or not video:
                    n = cap(rule.get('max'))
                    counts[kind] = min(n,total) if n >= 0 and total >= 0 else n if video else max(n,total)
                    if rule.get('min'):required.add(kind)
                elif total == 0:
                    counts[kind] = 0
        if 'first_last_frame' in modes:
            frames = ['First']
            rules = modes['first_last_frame'].get('references') or {}
            if rules.get('max') != 1:frames.append('Last')
            notes.append('Use frames separately. First frame required in frame mode.')
    else:
        key = 'parameters' if provider == 'mart' else 'jsonSchema'
        schema = (detail or {}).get(key) or model.get(key) or {}
        props = schema.get('properties') if isinstance(schema,dict) else None
        if not isinstance(props,dict) or not props:
            return None, 'Unknown', 'Reference support unknown'
        def field(kind, role='Reference'):
            if provider == 'kinovi':
                return reference_field(schema,kind,role)
            if role != 'Reference':
                name = 'image_url' if role == 'First frame' else 'end_image_url'
                return name if name in props and props[name].get('type') != 'array' else None
            k = kind.lower()
            names = ['input_audio' if k=='audio' else 'input_'+k+'s',
                     'reference_'+k+'s','reference_'+k+'_urls',k+'_urls','input_'+k+'s',k+'_url']
            if kind == 'Image':names.append('image')
            return next((name for name in names if name in props),None)
        for kind in kinds:
            name = field(kind)
            if name in ('uploadedUrls','urls'):
                notes.append('Shared URL input · media types unspecified')
                continue
            if not name:
                if not any(k in schema for k in ('oneOf','anyOf','allOf','$ref')):
                    counts[kind] = 0
                continue
            spec = props[name]
            if spec.get('type') == 'array' or 'items' in spec or 'maxItems' in spec:
                counts[kind] = cap(spec.get('maxItems'))
            elif spec.get('type') == 'string':
                counts[kind] = 1
            if name in (schema.get('required') or []):required.add(kind)
        if video:
            for role in ('First','Last'):
                name = field('Image',role+' frame')
                if name:
                    frames.append(role)
                    if name == field('Image'):
                        notes.append('First frame shares the image input.')
            if any(k in props for k in ('audio','generate_audio','enable_audio','sound','generateAudio')):
                notes.append('Audio output setting available')
            if model['id']=='happywan-video-generation':
                notes.append('Use frames or references separately.')
        for label,names in [('Resolution',('resolution','output_resolution')),('Aspect',('aspect_ratio','aspectRatio','ratio'))]:
            choices = next((props[k]['enum'] for k in names if k in props and props[k].get('enum')),None)
            if choices:notes.append(label+' · '+', '.join(map(str,choices)))
    def show(n):
        if n is None:return 'Unknown'
        if n == -1:return 'Yes, limit unspecified'
        return f'Up to {n}' if n else 'No'
    lines = [kind+' refs · '+show(n)+(' (required)' if kind in required else '') for kind,n in counts.items()]
    if frames:lines.append('Frames · '+' + '.join(frames))
    n = counts['Image']
    short = 'Yes' if n == -1 else 'Frames' if n == 0 and frames else show(n)
    return n,short,'\n'.join(lines+list(dict.fromkeys(notes)))
