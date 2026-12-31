# Select the proven Windows multimedia backend before any Qt import.
import os, sys
if sys.platform == 'win32':
    os.environ.setdefault('QT_MEDIA_BACKEND', 'windows')

from modern_ui import Shell
import alpha_ui, workbench, picker, studio_updates
from kinovi_ui import KinoviUI, DreaminaUI
from creative_defaults import preferred_default, kind as creative_kind
from kinovi_options import valid_value, duration_spec, duration_metadata
from duration_settings import DEFAULT_DURATION, is_duration, seconds, match_duration, parse_duration, initial_duration
from kinovi import SERVICE as KINOVI_SERVICE
from continuation import DEFAULT_TAIL_SECONDS, extract, probe, probe_details, match_aspect, source_project, cast_options, cast_header
from vivix import reference_stats, attach_references
from vivix_pricing import DEFAULT as VIVIX_PRICING, estimate as vivix_estimate, label as vivix_cost_label
import json, time, uuid, mimetypes, base64, math, re
from pathlib import Path
from spending import authorized_limit
from vivix import Vivix, MODELS as VIVIX_MODELS, SERVICE as VIVIX_SERVICE
from export_media import export_name, copy_media
from optimization import prepare_image
from thumbnails import VideoThumbnails, AudioThumbnails
from reference_thumbnails import reference_key, duration_label, read_video_reference, read_audio_reference
from concurrent.futures import ThreadPoolExecutor
from workspace import batch_suffix, Library, write_json, publish_new, save_creation, read_json, output_paths, find_manifest, creation_stem, job_folder, move_job, copy_creation, safe_name
from urllib.parse import quote, urlparse, urljoin
import requests, keyring, jsonschema
from PySide6.QtCore import Qt, QSignalBlocker, QEvent, QThread, Signal, QUrl, QTimer, QSize, QStringListModel, qInstallMessageHandler
from PySide6.QtGui import QPixmap, QDesktopServices, QTextCursor, QIcon, QStandardItem, QStandardItemModel, QImageReader, QSyntaxHighlighter, QTextCharFormat, QColor, QFont, QPainter, QShortcut, QKeySequence, QCursor
from PySide6.QtWidgets import *
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QMediaMetaData
from PySide6.QtMultimediaWidgets import QVideoWidget
ROOT=Path(__file__).resolve().parent
BASE='https://api.martllm.com'
SET=ROOT/'settings.json'
SERVICE='JUSTJAY Studio MartLLM'
LOGS=ROOT/'Logs'
LOGS.mkdir(exist_ok=True)
class CompactSettings(QWidget):
    def __init__(self):
        super().__init__(); self.cells=[]; self.grid=QGridLayout(self)
        self.grid.setContentsMargins(0,0,0,0); self.grid.setSpacing(6)
        self.grid.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
    def clear(self):
        for cell in self.cells:
            self.grid.removeWidget(cell); cell.hide(); cell.deleteLater()
        self.cells=[]; self.setFixedHeight(0); self.updateGeometry()
    def addRow(self,label,widget):
        cell=QWidget(); layout=QVBoxLayout(cell); layout.setContentsMargins(0,0,0,0); layout.setSpacing(3)
        layout.addWidget(QLabel(label)); layout.addWidget(widget)
        self.cells.append(cell); self.reflow()
    def resizeEvent(self,event):
        super().resizeEvent(event); self.reflow()
    def reflow(self):
        width=max(1,self.width()); x=0; row=0; col=0
        heights=[]
        for cell in self.cells:
            self.grid.removeWidget(cell)
        for cell in self.cells:
            cell.layout().activate()
            hint=cell.sizeHint().expandedTo(cell.minimumSizeHint())
            need=hint.width()+6
            if col and x+need>width: row+=1; col=0; x=0
            self.grid.addWidget(cell,row,col,Qt.AlignLeft | Qt.AlignTop)
            cell.show()
            while len(heights)<=row: heights.append(0)
            heights[row]=max(heights[row],hint.height(),cell.layout().sizeHint().height(),60)
            x+=need; col+=1
        self.grid.invalidate()
        height=sum(heights)+max(0,len(heights)-1)*self.grid.spacing()
        self.setFixedHeight(height)
        self.updateGeometry()
        parent=self.parentWidget()
        if parent is not None and parent.layout() is not None:
            parent.layout().invalidate()
            parent.layout().activate()
            parent.updateGeometry()


def diagnostic(message):
    try:
        with (LOGS/'studio.log').open('a',encoding='utf-8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S')+' '+str(redact(str(message)))+'\n')
    except OSError:pass

def redact(value):
    if isinstance(value,dict):
        return {k:('[redacted]' if any(t in k.lower() for t in ('token','secret','password','authorization','api_key','apikey','b64','base64')) or k.lower() in ('prompt','url','image','image_url','video_url','audio_url','end_image_url') or k.startswith(('input_','reference_')) or k.endswith('_urls') else redact(v)) for k,v in value.items()}
    if isinstance(value,list):return [redact(v) for v in value]
    if isinstance(value,str):
        value=re.sub(r'(?i)Bearer\s+[^\s"\']+', 'Bearer [redacted]',value)
        value=re.sub(r'https?://[^\s"<>]+','[redacted URL]',value)
        value=re.sub(r'data:[^\s"<>]+','[redacted data]',value)
    return value

def safe_request(body):return redact(body)
def audio_cap(m):
    if audio_fields(m):return 'Sound toggle'
    if 'audio' in (m.get('media_options') or {}).get('features',[]):return 'Audio advertised'
    return 'Unknown'
def audio_match(m,choice):
    return choice=='All audio' or (choice=='Audio supported' and audio_cap(m)!='Unknown') or (choice=='Unknown' and audio_cap(m)=='Unknown')
def resolution_rate(m,res):
    v,u=rate(m)
    if res=='Catalog base':return v,u
    for r in (m.get('pricing') or {}).get('resolutions',[]):
        if r.get('resolution')==res:
            try:return float(r['usd']),u
            except (ValueError,TypeError,KeyError):break
    return None,u
def audio_fields(m):
    return [k for k,p in schema_of(m).get('properties',{}).items() if k in ('audio','generate_audio','enable_audio','sound') and p.get('type')=='boolean']
def pricing_text(m):
    p=m.get('pricing',{});v,u=rate(m);parts=[m.get('display_name') or m['id'], 'Audio: '+('optional' if audio_fields(m) else 'advertised; control unknown' if 'audio' in m.get('media_options',{}).get('features',[]) else 'unknown')]
    if v is not None:parts.append(f'${v:g}/{u}')
    for r in p.get('resolutions',[]):
        if 'usd' in r:parts.append(f"{r.get('resolution')}: ${r['usd']:g}/{u}")
    if 'routes' in p:parts.append(f"{p['routes']} routes")
    return '  |  '.join(parts)
def load():
    try: return json.loads(SET.read_text())
    except (OSError,ValueError): return {}
def save(d): SET.write_text(json.dumps(d,indent=2),encoding='utf-8')
class API:
    def __init__(self,key): self.key=key
    def call(self,method,path,**kw):
        url=urljoin(BASE,path); assert urlparse(url).netloc==urlparse(BASE).netloc
        h={'Authorization':'Bearer '+self.key}; h.update(kw.pop('headers',{}))
        r=requests.request(method,url,headers=h,timeout=(15,180),**kw)
        if not r.ok: raise RuntimeError(f'HTTP {r.status_code}: {r.text[:3000]}')
        return r.json()
    def upload(self,p):
        with open(p,'rb') as f: return self.call('POST','/v1/files',files={'file':(p.name,f,mimetypes.guess_type(p)[0] or 'application/octet-stream')})['id']
    def download(self,url,p):
        url=urljoin(BASE,url)
        if urlparse(url).scheme!='https': raise ValueError('Non-HTTPS output URL')
        h={'Authorization':'Bearer '+self.key} if urlparse(url).netloc==urlparse(BASE).netloc else {}
        with requests.get(url,headers=h,stream=True,timeout=(15,180)) as r:
            r.raise_for_status()
            with open(p,'wb') as f:
                for b in r.iter_content(1024*256): f.write(b)
class Worker(QThread):
    done=Signal(object); error=Signal(str); status=Signal(str)
    def __init__(self,fn): super().__init__(); self.fn=fn
    def run(self):
        try: self.done.emit(self.fn(self.status.emit))
        except Exception as e: self.error.emit(str(e))
def schema_of(m):
    s=m.get('parameters',{})
    return s if isinstance(s,dict) else {}
def mart_reference_schema(api,model,schema,refs,status):
    # Always check the current contract for reference-video quotes. Cached
    # capabilities can become stale even within their normal cache lifetime.
    if not any(kind=='Video' for kind,_,_ in refs):return schema
    status('MartLLM: fetching live reference-video schema for '+model)
    detail=api.call('GET','/v1/models/'+quote(model,safe='/'),headers={'Cache-Control':'no-cache'})
    fresh=schema_of(detail) if isinstance(detail,dict) else {}
    props=fresh.get('properties')
    if not isinstance(props,dict) or not props:
        raise ValueError('MartLLM: live model response has no usable parameters.properties for '+model+'; no references uploaded.')
    status('MartLLM live schema fields: '+', '.join(sorted(props)))
    return fresh
MEDIA_TYPES=[('Image',['.png','.jpg','.jpeg','.webp','.gif','.heic','.avif']),('Video',['.mp4','.mov','.webm']),('Audio',['.mp3','.wav','.m4a','.aac','.ogg','.flac','.opus'])]
MEDIA_FILTER="Media ("+" ".join("*"+suffix for _,extensions in MEDIA_TYPES for suffix in extensions)+")"

def apply_continuation_aspect(fields,ratio):
    if not ratio:return 'Could not read the source aspect ratio. Check the framing before generating.'
    for name,field in fields.items():
        if creative_kind(name)!='aspect':continue
        if isinstance(field,QComboBox):
            choices=[field.itemData(i) for i in range(field.count())]
            index=match_aspect(ratio,choices)
            if index is not None:
                field.setCurrentIndex(index)
                return ''
        elif isinstance(field,QLineEdit) and not field.property('jsonParameter'):
            field.setText(ratio)
            return ''
    return f'Source aspect ratio {ratio} could not be selected for this model. Check the framing before generating.'

def media_kind(p):
    e=p.suffix.lower()
    if e=='.webm':return 'Video' if probe(p)[1] else 'Audio'
    for k,ext in MEDIA_TYPES:
        if e in ext:return k
    raise ValueError('Unsupported file: '+p.name)
def mart_size_pair(schema):
    props=schema.get('properties',{})
    pair=('upscale_factor','resolution')
    if all(k in schema.get('required',[]) for k in pair):return ()
    for k in pair:
        prop=props.get(k)
        if not isinstance(prop,dict) or 'const' in prop:return ()
        if 'enum' not in prop and prop.get('type') not in ('integer','number','string'):return ()
    return pair

def build_payload(model,schema,prompt,values,refs,validate=True):
    pair=mart_size_pair(schema)
    if pair:
        values={k:v for k,v in values.items() if k not in pair or v not in (None,'')}
        if sum(k in values for k in pair)!=1:
            raise ValueError('Choose either an upscale multiplier or an output resolution.')
    props=schema.get('properties',{}); body={'model':model,'prompt':prompt,**{k:v for k,v in values.items() if not (v is None and k in ('audio','generate_audio','enable_audio','sound'))}}
    for kind,field,arr in [('Image','image_url','input_images'),('Video','video_url','input_videos'),('Audio','audio_url','input_audio')]:
        items=[(role,id) for k,role,id in refs if k==kind]
        if not items:continue
        frames = False
        if kind=='Image':
            regular=[]
            for role,id in items:
                if role not in ('First frame','Last frame'):
                    regular.append((role,id));continue
                frames=True
                f={'First frame':'image_url','Last frame':'end_image_url'}[role]
                if f not in props:raise ValueError(f'{role} is not advertised by this model ({f})')
                if f in body:raise ValueError(f'Duplicate {role.lower()} assignment; select only one')
                body[f]=id
            items=regular
            if not items:continue
        candidates=(arr, 'reference_'+kind.lower()+'s', 'reference_'+kind.lower()+'_urls', kind.lower()+'_urls', 'input_'+kind.lower()+'s')
        # MartLLM can declare an array even for a singular field like audio_url.
        if not frames and field not in body and props.get(field,{}).get('type')=='array':
            candidates=(*candidates,field)
        arr=next((name for name in candidates if name in props),None)
        if arr is not None:
            spec=props[arr]; mx=spec.get('maxItems')
            if mx is not None and len(items)>mx:raise ValueError(f'{kind}: maximum {mx}')
            body[arr]=[{'url':id,'role':'reference'} if spec.get('items',{}).get('type')=='object' or (kind=='Image' and spec.get('items',{}).get('type')!='string') else id for _,id in items]
        elif field in props and field not in body and not frames and len(items)==1:body[field]=items[0][1]
        elif kind=='Image' and not frames and 'image' in props and len(items)==1:body['image']=items[0][1]
        elif field in props and not frames and len(items)>1:
            raise ValueError(f'This model accepts one {kind.lower()} reference. You attached {len(items)}.')
        else:raise ValueError(f'This model cannot use the selected {kind.lower()} references with these settings.')
    if validate and schema.get('type')=='object':
        # Provider schema may omit universal envelope fields.
        check={k:v for k,v in body.items() if k in props}
        jsonschema.validate(check,schema)
    return body
def reference_summary(body):
    return {k:len(v) if isinstance(v,list) else 1 for k,v in body.items() if k in ('image_url','end_image_url','video_url','audio_url','image') or k.startswith(('input_','reference_')) or k.endswith('_urls')}
def validation_hints(body,schema):
    hints=[]
    if any(k in body for k in ('audio','generate_audio','enable_audio','sound')):
        hints.append('Try Audio = AUTO (omit the optional audio field), then Validate live price. Your references remain unchanged.')
    count=sum(reference_summary(body).get(k,0) for k in ('image_url','end_image_url','input_images'))
    mx=schema.get('properties',{}).get('input_images',{}).get('maxItems')
    if isinstance(mx,int) and count>mx and 'image_url' in body:
        hints.append(f'This request contains {count} pictures including the first frame. The provider may enforce a combined limit of {mx}. If AUTO still fails, save your project and test with fewer images; adjust prompt tags accordingly.')
    return '\n'.join(hints)
def model_type(m):
    t=str(m.get('type','')).lower()
    if t in ('image','video','audio'):return t.title()
    mid=m['id'].lower()
    for k in ('video','image','audio'):
        if mid.endswith('-to-'+k):return k.title()
    return 'Other'
def model_mode(m):
    mid=m['id'].lower()
    for token,label in [('reference-to-video','Reference / OMNI'),('image-to-video','Image to Video'),('text-to-video','Text to Video'),('transition','Transition'),('edit','Editing'),('text-to-image','Text to Image')]:
        if token in mid:return label
    return 'Other / unspecified'
def model_name(m):
    return m['id'].replace('/',' / ').replace('-',' ')
def rate(m):
    p=m.get('pricing',{});p=p if isinstance(p,dict) else {}
    try:
        v=float(p['usd']);u=str(p['unit']).strip().lower()
        return (v,u) if math.isfinite(v) and v>=0 and u else (None,'')
    except (KeyError,ValueError,TypeError):return None,''

class ReferenceHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.known=set()
        self.styles={}
        for kind,fg,bg in [('image','#d8c4ff','#44345f'),('video','#a5dcff','#233d55'),('audio','#a4efc7','#234638'),('missing','#ffb4b4','#593039')]:
            fmt=QTextCharFormat();fmt.setForeground(QColor(fg));fmt.setBackground(QColor(bg));fmt.setFontWeight(QFont.Weight.DemiBold)
            self.styles[kind]=fmt
    def highlightBlock(self,text):
        for m in workbench.TOKEN.finditer(text):
            if m[1].lower() in getattr(self,'profiles',{}):
                self.setFormat(len(text[:m.start()].encode('utf-16-le','surrogatepass'))//2,len(m[0]),self.styles['audio'])
        for m in re.finditer(r'(?<![\w@])@(Image|Video|Audio)[0-9]+(?!\w)',text,re.IGNORECASE):
            kind=m.group(1).lower() if m.group().lower() in self.known else 'missing'
            start=len(text[:m.start()].encode('utf-16-le','surrogatepass'))//2
            self.setFormat(start,len(m.group()),self.styles[kind])

class ReferenceEditor(QPlainTextEdit):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.entries=[];self.cameos=None
        self.highlighter=ReferenceHighlighter(self.document())
        # Child overlay, not a separate popup window: works inside modal dialogs.
        self.picker=QListWidget(self.viewport())
        self.picker.setFocusPolicy(Qt.NoFocus)
        # The picker is a child of an I-beam text viewport.
        self.picker.setCursor(Qt.ArrowCursor)
        self.picker.viewport().setCursor(Qt.ArrowCursor)
        self.viewport().setCursor(Qt.IBeamCursor)
        self.picker.setStyleSheet('QListWidget { background: #292f46; color: white; border: 1px solid #b5a5fa; } QListWidget::item { padding: 5px; } QListWidget::item:selected { background: #655099; color: white; }')
        self.picker.hide()
        self.picker.itemClicked.connect(lambda item:self.insert_reference(item.data(Qt.UserRole)))
        self.cursorPositionChanged.connect(self.hide_if_outside)
        self.verticalScrollBar().valueChanged.connect(lambda _:self.picker.hide())
        self.horizontalScrollBar().valueChanged.connect(lambda _:self.picker.hide())
    def set_cameos(self,manager):
        self.cameos=manager
        self.highlighter.profiles=manager.profiles
        self.highlighter.rehighlight()
    def choices(self):
        return (list(self.cameos.entries()) if self.cameos else [])+self.entries
    def set_references(self,entries):
        if self.cameos:self.highlighter.profiles=self.cameos.profiles
        self.entries=list(entries)
        self.highlighter.known={tag.lower() for tag,_,_ in entries}
        self.highlighter.rehighlight()
        self.picker.hide()
    def prefix(self):
        c=self.textCursor();c.movePosition(QTextCursor.StartOfBlock,QTextCursor.KeepAnchor)
        m=re.search(r'(?<![\w@])@[A-Za-z0-9_]*$',c.selectedText())
        return m.group() if m else ''
    def hide_if_outside(self):
        if not self.prefix():self.picker.hide()
    def insert_reference(self,tag):
        if tag not in [x[0] for x in self.choices()]:return
        c=self.textCursor();prefix=self.prefix()
        c.beginEditBlock()
        if prefix:c.movePosition(QTextCursor.Left,QTextCursor.KeepAnchor,len(prefix))
        c.insertText(tag+' ');c.endEditBlock();self.setTextCursor(c)
        self.picker.hide();self.setFocus()
    def show_references(self):
        prefix=self.prefix().lower()
        matches=[x for x in self.choices() if prefix and x[0].lower().startswith(prefix)]
        if not matches:self.picker.hide();return
        self.picker.clear()
        for tag,role,path in matches:
            if role=='Cameo':
                slots=self.cameos.slots(tag[1:].lower())
                item=QListWidgetItem(tag+'    ·    '+(' + '.join(workbench.SLOTS[s][0] for s in slots) or 'Description'))
                if path:item.setIcon(workbench.icon(path))
            else:item=QListWidgetItem(f'{tag}  |  {path.name}  |  {role}')
            item.setData(Qt.UserRole,tag)
            if role!='Cameo' and tag.startswith('@Image'):
                reader=QImageReader(str(path));size=reader.size()
                if size.isValid():
                    size.scale(48,48,Qt.KeepAspectRatio);reader.setScaledSize(size)
                    img=reader.read()
                    if not img.isNull():item.setIcon(QIcon(QPixmap.fromImage(img)))
            self.picker.addItem(item)
        self.picker.setCurrentRow(0)
        rect=self.cursorRect(); vp=self.viewport().rect()
        width=min(vp.width(),max(320,min(650,self.picker.sizeHintForColumn(0)+35)))
        height=min(vp.height(),max(36,min(6,len(matches))*max(30,self.picker.sizeHintForRow(0))+6))
        x=max(0,min(rect.left(),vp.width()-width))
        y=rect.bottom()+2
        if y+height>vp.height():y=max(0,rect.top()-height)
        self.picker.setGeometry(x,y,width,height);self.picker.show();self.picker.raise_()
    def event(self,event):
        if event.type()==QEvent.KeyPress and hasattr(self,'picker') and self.picker.isVisible() and event.key()==Qt.Key_Tab:
            self.keyPressEvent(event);return True
        return super().event(event)
    def keyPressEvent(self,event):
        key=event.key()
        if self.picker.isVisible():
            if key in (Qt.Key_Enter,Qt.Key_Return,Qt.Key_Tab):
                item=self.picker.currentItem()
                if item:self.insert_reference(item.data(Qt.UserRole))
                event.accept();return
            if key==Qt.Key_Escape:self.picker.hide();event.accept();return
            if key in (Qt.Key_Up,Qt.Key_Down):
                self.picker.setCurrentRow((self.picker.currentRow()+(1 if key==Qt.Key_Down else -1))%self.picker.count());event.accept();return
        super().keyPressEvent(event)
        if key!=Qt.Key_Escape:self.show_references()
    def mousePressEvent(self,event):
        self.picker.hide();super().mousePressEvent(event)
    def focusOutEvent(self,event):
        self.picker.hide();super().focusOutEvent(event)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'picker'):self.picker.hide()

def section_label(text):
    label=QLabel(text);label.setObjectName('sectionHeading');return label

class FullscreenPlayer(QDialog):
    def __init__(self, owner):
        super().__init__(owner, Qt.Window | Qt.FramelessWindowHint)
        self.owner=owner;self.player=owner.player;self.cleaned=False
        owner.fullscreen_dialog=self
        self.is_image=owner.stack.currentWidget() is owner.picture
        self.setStyleSheet('QDialog {background:black;border:none;} QLabel {color:white;}')
        self.setMouseTracking(True)
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        if self.is_image:
            self.surface=QLabel();self.surface.setAlignment(Qt.AlignCenter)
            self.surface.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
            self.pixmap=QPixmap(owner.original)
        else:
            self.surface=QVideoWidget();self.surface.setAspectRatioMode(Qt.KeepAspectRatio)
            self.surface.setStyleSheet('background:black;')
            self.surface.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        layout.addWidget(self.surface,1)
        self.surface.setCursor(Qt.ArrowCursor);self.surface.setMouseTracking(True);self.surface.installEventFilter(self)
        self.controls=QWidget();row=QHBoxLayout(self.controls);layout.addWidget(self.controls)
        self.controls.setStyleSheet('background:#191922;')
        if not self.is_image:
            play=QPushButton('Play / pause');play.clicked.connect(owner.play);row.addWidget(play)
            self.slider=workbench.PlaybackSlider(self.player);row.addWidget(self.slider,1)
            self.clock=QLabel();row.addWidget(self.clock)
            self.loop=QCheckBox('Loop');self.loop.setChecked(owner.loop.isChecked());self.loop.toggled.connect(owner.loop.setChecked);row.addWidget(self.loop)
            row.addWidget(QLabel('Vol'));vol=QSlider(Qt.Horizontal);vol.setRange(0,100);vol.setValue(owner.volume.value());vol.setMaximumWidth(120);vol.valueChanged.connect(owner.volume.setValue);row.addWidget(vol)
            self.player.positionChanged.connect(self.position);self.player.durationChanged.connect(self.duration)
            self.position(self.player.position())
            self.player.setVideoOutput(self.surface)
            if self.player.mediaStatus()==QMediaPlayer.MediaStatus.EndOfMedia or (self.player.duration()>0 and self.player.position()>=self.player.duration()):
                self.player.setPosition(0);self.player.play()
        row.addStretch(0);exit_button=QPushButton('Exit fullscreen (Esc)');exit_button.clicked.connect(self.reject);row.addWidget(exit_button)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.hide_controls)
        for key,callback in [('Escape',self.reject),('F11',self.reject),('Space',owner.play if not self.is_image else self.reject)]:
            shortcut=QShortcut(QKeySequence(key),self);shortcut.activated.connect(callback)
        self.timer.start(3000)
    def duration(self,d):self.slider.setRange(0,d);self.position(self.player.position())
    def position(self,p):
        if not self.slider.isSliderDown():self.slider.setValue(p)
        fmt=lambda ms:f'{ms//60000}:{ms//1000%60:02d}'
        self.clock.setText(fmt(p)+' / '+fmt(self.player.duration()))
    def hide_controls(self):
        if self.controls.underMouse():self.timer.start(1500);return
        self.controls.hide();self.surface.setCursor(Qt.BlankCursor)
    def reveal(self):
        self.controls.show();self.surface.setCursor(Qt.ArrowCursor);self.timer.start(3000)
    def mouseMoveEvent(self,event):self.reveal();super().mouseMoveEvent(event)
    def eventFilter(self,obj,event):
        if obj is self.surface:
            if event.type()==QEvent.Resize and self.is_image and not self.pixmap.isNull():self.surface.setPixmap(self.pixmap.scaled(self.surface.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
            if event.type() in (QEvent.MouseMove,QEvent.MouseButtonPress):self.reveal()
            if event.type()==QEvent.MouseButtonDblClick:self.reject();return True
        return super().eventFilter(obj,event)
    def cleanup(self):
        if self.cleaned:return
        self.cleaned=True;self.timer.stop();self.owner.fullscreen_dialog=None
        if not self.is_image:
            self.player.positionChanged.disconnect(self.position);self.player.durationChanged.disconnect(self.duration)
            self.player.setVideoOutput(self.owner.video)

class Window(QMainWindow, KinoviUI, DreaminaUI):
    def kinovi_save(self):save(self.cfg)
    def open_user_guide(self):
        path=ROOT/'Docs'/'User-Guide.html'
        if not path.is_file():
            QMessageBox.warning(self,'User guide','Documentation is missing. Extract the Docs folder from the installer into your Studio folder.')
        elif not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            QMessageBox.warning(self,'User guide','Could not open the guide. Open the HTML file in the Docs folder manually.')
    def __init__(self):
        super().__init__(); self.cfg=load(); self.key=os.getenv('MARTLLM_API_KEY','') or keyring.get_password(SERVICE,'api') or ''; self.models=[]; self.schema={}; self.fields={}; self.refs=[]; self.cache={}; self.worker=None; self.jobs={}; self.active_job=None; self.revision=0; self.started=0; self.quoted=None; self.current=None; self.available=None; self.library=Library(ROOT/'Library'); self.pending_restore=None; self.creative_session={}; self.model_cache={}; self.last_request=None; self.expected_audio=False; self.inspected_source=None
        self.dm_state='Setup'
        self.dm_models=[];self.dm_offer=None;self.dm_balance=None;self.dm_error="";self.dm_restore=None;self.dm_supported=False
        self.kinovi_models=[];self.kinovi_contracts={};self.kinovi_account={};self.kinovi_quote=None;self.kkey=os.getenv('KINOVI_API_KEY','') or keyring.get_password(KINOVI_SERVICE,'api') or '';self.provider='mart';self.vkey=os.getenv('VIVIX_API_KEY','') or keyring.get_password(VIVIX_SERVICE,'api') or '';self.vivix_ready=False;self.mart_models=[];self.provider_widgets=[]
        self.dm_store=picker.ModelStore(ROOT,'dreamina','cli')
        self.duration_scans={}
        self.catalogs={}
        self.catalog_status={}
        self.duration_limits={}
        for code in ('mart','kinovi'):
            self.reset_catalog(code)
        self.setCursor(Qt.ArrowCursor); self.setWindowTitle('JUSTJAY STUDIO v0.10.28 Alpha'); self.resize(1450,900); self.setAcceptDrops(True)
        main=QWidget(); self.setCentralWidget(main); outer=QVBoxLayout(main)
        top=QHBoxLayout(); outer.addLayout(top); brand=QLabel('JUSTJAY STUDIO'); brand.setStyleSheet('font-size:22px;font-weight:800;color:#e6dcff'); top.addWidget(brand); self.provider_select=QComboBox();self.provider_select.addItem("MartLLM","mart");self.provider_select.addItem("Vivix AI","vivix");self.provider_select.addItem("Kinovi AI","kinovi");self.provider_select.addItem("Dreamina Direct","dreamina");top.addWidget(self.provider_select)
        self.provider_names={self.provider_select.itemData(i):self.provider_select.itemText(i) for i in range(self.provider_select.count())}
        self.browse_button=QPushButton('Browse models')
        self.browse_button.setObjectName('action')
        self.browse_button.clicked.connect(lambda:alpha_ui.browse(self,VIVIX_MODELS,model_type,rate,model_mode,audio_match))
        top.addWidget(self.browse_button)
        top.addStretch();self.balance=QLabel('Not connected');top.addWidget(self.balance)
        for label,fn in [('Refresh balance',self.refresh_balance),('API key',self.settings),('Refresh models',self.refresh),('Compare prices',self.compare_prices),('Output folder',self.folder)]:
            b=QPushButton(label);b.clicked.connect(fn);top.addWidget(b)
            if label in ("Refresh models","Compare prices"):self.provider_widgets.append(b)
        tools=QHBoxLayout();outer.addLayout(tools)
        for label,fn in [('Media library',self.add_from_library),('History',self.history_dialog),('Save Project',self.save_project),('Load Project',self.load_project),('Open creation',self.open_creation),('Model info',self.model_info),('Open logs',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOGS))))]:
            b=QPushButton(label);b.clicked.connect(fn);tools.addWidget(b)
        guide=QPushButton('User guide');guide.clicked.connect(self.open_user_guide);tools.addWidget(guide)
        self.optimize_images=QCheckBox("Auto-optimize images");self.optimize_images.setChecked(self.cfg.get("optimize_images",True));self.optimize_images.setToolTip("Preserve originals; compress oversized upload copies");self.optimize_images.toggled.connect(self.optimization_changed);tools.addWidget(self.optimize_images);tools.addStretch()
        split=QSplitter(Qt.Horizontal);split.setHandleWidth(12);split.setChildrenCollapsible(False);outer.addWidget(split,1); left=QWidget(); right=QWidget(); left_column=QWidget();left_column_layout=QVBoxLayout(left_column);left_column_layout.setContentsMargins(0,0,0,0);left_column_layout.setSpacing(4);left_scroll=QScrollArea();left_scroll.setWidgetResizable(True);left_scroll.setFrameShape(QFrame.NoFrame);left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded);left_scroll.setWidget(left);left_scroll.setMinimumHeight(0);left_scroll.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored);left_column_layout.addWidget(left_scroll,1);split.addWidget(left_column);right_scroll=QScrollArea();right_scroll.setWidgetResizable(True);right_scroll.setFrameShape(QFrame.NoFrame);right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded);right_scroll.setWidget(right);right_scroll.setMinimumHeight(0);right_scroll.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored);split.addWidget(right_scroll);split.setStretchFactor(0,1);split.setStretchFactor(1,1);split.setSizes([650,550]);split.handle(1).setToolTip("Drag left or right to resize workspace and preview"); l=QVBoxLayout(left);l.setContentsMargins(8,4,8,4);l.setSpacing(3);r=QVBoxLayout(right)
        l.addWidget(section_label('Model'))
        self.filter_panel=QWidget(); filter_layout=QVBoxLayout(self.filter_panel);filter_layout.setContentsMargins(0,0,0,0);filter_layout.setSpacing(3);l.addWidget(self.filter_panel)
        filters=QHBoxLayout();filter_layout.addLayout(filters);self.kind=QComboBox();self.kind.addItems(['All','Image','Video','Audio','Other']);filters.addWidget(self.kind);self.mode=QComboBox();self.mode.addItems(['All modes','Text to Video','Image to Video','Reference / OMNI','Transition','Text to Image','Editing','Other / unspecified']);filters.addWidget(self.mode);self.sort=QComboBox();self.sort.addItems(['Name','Price (by unit)','Favorites','Recent']);filters.addWidget(self.sort)
        self.audio_filter=QComboBox();self.audio_filter.addItems(['All audio','Audio supported','Unknown']);filters.addWidget(self.audio_filter);self.audio_filter.currentIndexChanged.connect(self.filter_models)
        self.search=QLineEdit();self.search.setPlaceholderText('Search models or providers…');filter_layout.addWidget(self.search)
        mr=QHBoxLayout();l.addLayout(mr);self.model=QComboBox();self.model.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);self.model.setMinimumContentsLength(20);self.model.setMaxVisibleItems(12);mr.addWidget(self.model,1);self.star=QPushButton('☆');self.star.setToolTip('Toggle favorite');self.star.clicked.connect(self.favorite);mr.addWidget(self.star);self.filter_toggle=QPushButton("Filters");self.filter_toggle.setCheckable(True);self.filter_toggle.toggled.connect(self.filter_panel.setVisible);mr.addWidget(self.filter_toggle)
        visibility=QHBoxLayout();filter_layout.addLayout(visibility)
        self.hide_model_button=QPushButton('Hide selected model');self.hide_model_button.clicked.connect(self.hide_selected_model);visibility.addWidget(self.hide_model_button)
        manage=QPushButton('Manage models');manage.clicked.connect(self.manage_models);visibility.addWidget(manage)
        self.show_hidden=QCheckBox('Show hidden');self.show_hidden.toggled.connect(self.filter_models);visibility.addWidget(self.show_hidden)
        self.model_count=QLabel();filter_layout.addWidget(self.model_count);self.provider_widgets.extend([self.kind,self.mode,self.sort,self.audio_filter,self.search,self.star,self.hide_model_button,manage,self.show_hidden,self.model_count])
        self.model.currentIndexChanged.connect(self.detail)
        for w in (self.kind,self.mode,self.sort):w.currentIndexChanged.connect(self.filter_models)
        self.search.textChanged.connect(self.filter_models)
        self.info=QLabel('Connect your API key to discover models');self.info.setWordWrap(True);l.addWidget(self.info)
        heading=QHBoxLayout()
        heading.addWidget(section_label('References'))
        heading.addStretch()
        l.addLayout(heading)
        self.list=QListWidget();self.list.setMinimumHeight(75);self.list.setMaximumHeight(115);l.addWidget(self.list);self.list.itemDoubleClicked.connect(lambda _:self.tag())
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection);self.list.setToolTip("Select references and press Delete to remove them from this generation. Ctrl/Shift selects multiple references.")
        self.reference_delete_shortcut=QShortcut(QKeySequence("Delete"),self.list);self.reference_delete_shortcut.setContext(Qt.WidgetWithChildrenShortcut);self.reference_delete_shortcut.activated.connect(self.remove)
        self.ref_actions=QWidget()
        row=QHBoxLayout(self.ref_actions)
        row.setContentsMargins(0,0,0,0)
        row.setSpacing(4)
        heading.addWidget(self.ref_actions)
        self.ref_buttons={}
        for label,fn in [('Preview',self.preview_ref),('Insert tag',self.tag),('Role',self.role),
                         ('Relink',self.relink),('Remove',self.remove),('Cameos',lambda:self.cameos.manage())]:
            button=QPushButton(label)
            button.setStyleSheet('padding:4px 6px;'+('color:#ffb3bd;' if label=='Remove' else ''))
            button.clicked.connect(fn)
            row.addWidget(button)
            self.ref_buttons[label]=button
        self.ref_buttons['Remove'].setToolTip('Detach from this generation. The library file stays saved.')
        self.ref_buttons['Relink'].setToolTip('Replace this reference and keep its tag and role')
        self.ref_buttons['Role'].setToolTip('Use as a reference, first frame or last frame')
        self.ref_hint=QLabel('Select a thumbnail for actions')
        self.ref_hint.setStyleSheet('color:#b6bdd8')
        heading.addWidget(self.ref_hint)
        self.expand_refs_button=QPushButton('Expand')
        self.expand_refs_button.setToolTip('Manage references in a larger grid')
        self.expand_refs_button.clicked.connect(self.expand_references)
        heading.addWidget(self.expand_refs_button)
        self.list.itemSelectionChanged.connect(self.sync_reference_actions)
        self.compact_actions=QWidget(); ca=QHBoxLayout(self.compact_actions);ca.setContentsMargins(0,0,0,0);ca.setSpacing(4);l.addWidget(self.compact_actions)
        for label,fn in [('Image',lambda:self.add(QFileDialog.getOpenFileNames(self,'Images',filter='Images (*.png *.jpg *.jpeg *.webp *.heic)')[0])),('Video',lambda:self.add(QFileDialog.getOpenFileNames(self,'Videos',filter='Videos (*.mp4 *.mov *.webm *.mkv)')[0])),('Audio',lambda:self.add(QFileDialog.getOpenFileNames(self,'Audio',filter='Audio (*.wav *.mp3 *.m4a *.ogg *.webm)')[0])),('Library',self.add_from_library)]:
            b=QPushButton('+ '+label);b.clicked.connect(fn);ca.addWidget(b)
        files=QPushButton('+ Files')
        files.setToolTip('Add multiple files of different types')
        files.clicked.connect(self.add_files)
        ca.addWidget(files)
        ca.addStretch()
        self.naming_panel=QWidget();nl=QVBoxLayout(self.naming_panel);nl.setContentsMargins(0,0,0,0);nl.setSpacing(3);l.addWidget(self.naming_panel)
        self.creation_name=QLineEdit();self.creation_name.setPlaceholderText('Creation name (optional — automatic if blank)');nl.addWidget(self.creation_name)
        naming=QHBoxLayout();nl.addLayout(naming);self.date_folders=QCheckBox('Date folders');self.date_folders.setChecked(self.cfg.get('date_folders',True));naming.addWidget(self.date_folders);self.name_template=QLineEdit(self.cfg.get('name_template','{name}'));self.name_template.setToolTip('Use {name}, {model}, {date}. Studio includes the model and adds local YYDDD_HHMMSS and a suffix if needed.');naming.addWidget(self.name_template);naming.addWidget(QLabel('Filename template'))
        prompt_header=QHBoxLayout();l.addLayout(prompt_header);prompt_header.addWidget(section_label('Prompt'));prompt_header.addStretch();self.naming_toggle=QPushButton("Filename");self.naming_toggle.setCheckable(True);self.naming_toggle.toggled.connect(self.naming_panel.setVisible);prompt_header.addWidget(self.naming_toggle);expand=QPushButton('Expand');expand.setToolTip('Open a larger prompt editor');expand.clicked.connect(self.expand_prompt);prompt_header.addWidget(expand);clear=QPushButton("Clear");clear.setToolTip("Clear prompt text only (Ctrl+Z to undo)");clear.clicked.connect(self.clear_prompt);prompt_header.addWidget(clear);self.prompt=ReferenceEditor();self.prompt.setPlaceholderText('Describe your scene… Type @ to insert a reference.');self.prompt.setMinimumHeight(110);self.prompt.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding);l.addWidget(self.prompt,1);self.counter=QLabel('0 characters');self.prompt.textChanged.connect(lambda:self.counter.setText(f'{len(self.prompt.toPlainText())} characters'));prompt_header.insertWidget(1,self.counter)
        self.settings_panel=QWidget();settings_layout=QVBoxLayout(self.settings_panel);settings_layout.setContentsMargins(8,0,8,4);settings_layout.setSpacing(3);settings_layout.addWidget(section_label("Model settings"));self.options=CompactSettings();self.form=self.options;settings_layout.addWidget(self.options);left_column_layout.addWidget(self.settings_panel,0)
        self.budget=QLineEdit(str(self.cfg.get('budget',1)));self.budget.setPlaceholderText('Fixed USD limit');self.budget.setToolTip('Maximum authorized charge in USD')
        self.spend_mode=QComboBox();self.spend_mode.addItem('Automatic (%)','auto');self.spend_mode.addItem('Fixed ($)','fixed');self.spend_mode.setCurrentIndex(1 if self.cfg.get('spend_mode')=='fixed' else 0)
        self.tolerance=QSpinBox();self.tolerance.setRange(0,100);self.tolerance.setSuffix('%');self.tolerance.setValue(int(self.cfg.get('spend_tolerance',5)))
        self.ceiling=QLineEdit(str(self.cfg.get('spend_ceiling','')));self.ceiling.setPlaceholderText('Optional USD ceiling');self.ceiling.setFixedWidth(180);self.ceiling.setToolTip('Absolute maximum per generation; blank means no additional ceiling')
        self.budget_panel=QWidget();outer.addWidget(self.budget_panel);budgetrow=QHBoxLayout(self.budget_panel);budgetrow.setContentsMargins(0,0,0,0);budgetrow.addWidget(QLabel('Spending protection'));budgetrow.addWidget(self.spend_mode);budgetrow.addWidget(self.tolerance);budgetrow.addWidget(self.budget);budgetrow.addWidget(self.ceiling);self.use_budget=QPushButton('Use validated maximum');self.use_budget.clicked.connect(self.use_quote);budgetrow.addWidget(self.use_budget);budgetrow.addStretch(1)

        self.vivix_rates=QPushButton('Vivix rates');self.vivix_rates.clicked.connect(self.edit_vivix_pricing);self.vivix_rates.hide();tools.addWidget(self.vivix_rates);self.price=QLabel('Quote required before generation');self.price.setStyleSheet('font-size:18px;color:#a9e5b9');self.price.setWordWrap(True);outer.addWidget(self.price)
        row=QHBoxLayout();outer.addLayout(row);self.qbtn=QPushButton('Validate live price');self.qbtn.clicked.connect(self.get_quote);row.addWidget(self.qbtn);self.gen=QPushButton('GENERATE');self.gen.setObjectName('generate');self.gen.clicked.connect(self.generate);row.addWidget(self.gen);self.gen.setEnabled(False)
        nav=QHBoxLayout()
        r.addLayout(nav)
        nav.addWidget(section_label('Output preview'),1)
        from workbench import open_story
        send=QPushButton('Send to Story')
        send.clicked.connect(lambda:open_story(self,True))
        self.takes_button=QPushButton('Takes')
        self.end_takes()
        self.takes_button.clicked.connect(lambda:workbench.review_takes(self))
        nav.addWidget(self.takes_button)
        nav.addWidget(send)
        self.previous_media=QPushButton('‹  Previous')
        self.next_media=QPushButton('Next  ›')
        self.media_count=QLabel()
        self.media_count.setStyleSheet('color:#c2b9dc;padding:0 6px')
        for control in (self.previous_media,self.media_count,self.next_media):
            nav.addWidget(control)
        self.previous_media.clicked.connect(lambda:self.step_media(-1))
        self.next_media.clicked.connect(lambda:self.step_media(1))
        self.set_review([], -1)
        preview_header=QHBoxLayout();r.addLayout(preview_header)
        self.filename=QLabel('No output yet');self.filename.setWordWrap(True);preview_header.addWidget(self.filename,1)
        self.preview_status=QLabel('');self.preview_status.setStyleSheet('color:#b8a4ff;');self.preview_status.setCursor(Qt.ArrowCursor);preview_header.addWidget(self.preview_status)
        self.trim_view=QPushButton('Trim')
        self.trim_view.setToolTip('Cut the start or end and save a new MP4')
        self.trim_view.clicked.connect(self.trim_video)
        self.trim_view.hide()
        preview_header.addWidget(self.trim_view)
        self.clear_view=QPushButton('Clear preview')
        self.clear_view.setToolTip('Unload this preview and keep the file')
        self.clear_view.clicked.connect(self.clear_preview)
        self.delete_view=QPushButton('Delete…')
        self.delete_view.clicked.connect(self.trash_preview)
        self.delete_view.setStyleSheet('color:#ffacb5')
        for button in (self.clear_view,self.delete_view):
            button.setEnabled(False)
            preview_header.addWidget(button)
        self.preview_starting=False
        self.activity=QPushButton()
        self.activity.setFixedHeight(55)
        self.activity.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
        self.activity.setStyleSheet('background:#332957;color:#e2fff9;border:1px solid #a48de2;border-radius:8px;font-weight:bold')
        self.activity.setToolTip('Switch between the running job and your preview')
        self.activity.clicked.connect(self.toggle_activity)
        self.activity.hide()
        r.addWidget(self.activity)
        self.stack=QStackedWidget();self.stack.setMinimumHeight(180);r.addWidget(self.stack,1)
        self.picture=workbench.Screen('Your creations appear here');self.picture.setAlignment(Qt.AlignCenter);self.picture.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored);self.stack.addWidget(self.picture)
        # The scroll area must size the preview, even when Qt reports a 4K portrait frame.
        self.stack.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.video=QVideoWidget()
        self.video.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.video.setAspectRatioMode(Qt.KeepAspectRatio)
        self.stack.addWidget(self.video)
        self.comet=workbench.Comet();self.stack.addWidget(self.comet)
        self.original=QPixmap();self.picture.installEventFilter(self);self.video.installEventFilter(self)
        self.player=QMediaPlayer(self);self.audio=QAudioOutput(self);self.player.setAudioOutput(self.audio);self.player.setVideoOutput(self.video)
        self.player.tracksChanged.connect(self.inspect_tracks)
        self.player.mediaStatusChanged.connect(self.preview_media_status)
        self.player.playbackStateChanged.connect(self.preview_playback_state)
        self.player.errorOccurred.connect(self.preview_playback_error)
        controls=QHBoxLayout();r.addLayout(controls);self.seek=workbench.PlaybackSlider(self.player);controls.addWidget(self.seek,1);self.clock=QLabel('0:00 / 0:00');controls.addWidget(self.clock)
        self.player.durationChanged.connect(lambda d:self.seek.setRange(0,d));self.player.positionChanged.connect(self.media_position)
        self.loop=QCheckBox('Loop');controls.addWidget(self.loop);self.loop.toggled.connect(lambda on:self.player.setLoops(-1 if on else 1))
        volume=QSlider(Qt.Horizontal);self.volume=volume;volume.setRange(0,100);volume.setValue(70);volume.setMaximumWidth(90);self.audio.setVolume(.7);volume.valueChanged.connect(lambda v:self.audio.setVolume(v/100));controls.addWidget(QLabel('Vol'));controls.addWidget(volume)
        row=QGridLayout();r.addLayout(row)
        self.preview_buttons={}
        for i,(label,fn) in enumerate([('Play / pause',self.play),('Full screen',self.fullscreen),('Open output',self.open_output),('Download / Save As',self.download_preview),('Open folder',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output())))),('Resume job',self.resume),('Continue Video',self.continue_video)]):
            b=QPushButton(label);b.clicked.connect(fn);row.addWidget(b,i//3,i%3)
        for b in [row.itemAt(i).widget() for i in range(row.count())]:
            if b.text() in ('Play / pause','Full screen','Open output','Download / Save As'):
                self.preview_buttons[b.text()]=b;b.setEnabled(False)
        toggle=QPushButton('Technical log');toggle.setCheckable(True);toggle.setChecked(False);r.addWidget(toggle)
        self.log=QPlainTextEdit();self.log.setReadOnly(True);self.log.setMaximumHeight(190);r.addWidget(self.log);self.log.hide();toggle.toggled.connect(self.log.setVisible);self.statusBar().showMessage('Ready');self.prompt.textChanged.connect(self.invalidate);self.budget.textChanged.connect(self.spending_changed);self.spend_mode.currentIndexChanged.connect(self.spending_changed);self.tolerance.valueChanged.connect(self.spending_changed);self.ceiling.textChanged.connect(self.spending_changed);self.spending_changed()
        self.job_label=QLabel('Ready');outer.addWidget(self.job_label);self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(1000)
        self.stop_wait=QPushButton('Stop waiting');self.stop_wait.clicked.connect(self.stop_polling);self.stop_wait.setEnabled(False);row.addWidget(self.stop_wait,3,0,1,3)
        self.reference_preview_pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='reference-preview')
        self.reference_preview_pending={};self.reference_preview_cache={}
        self.reference_preview_timer=QTimer(self);self.reference_preview_timer.setInterval(100);self.reference_preview_timer.timeout.connect(self.poll_reference_previews)
        self.shell=Shell(self,outer,top,tools,split);alpha_ui.install(self);workbench.arrange(self,outer,top,tools,split,left,right,l,r,prompt_header,toggle);picker.setup(self,l,mr);self.render_refs()
        self.cameos=workbench.Cameos(self)
        self.cameos.button=QPushButton('Cameos')
        self.cameos.button.clicked.connect(lambda:self.cameos.manage())
        prompt_header.insertWidget(3,self.cameos.button)
        self.prompt.set_cameos(self.cameos)
        self.prompt.setPlaceholderText('Describe the scene. Type @ to find a Cameo or reference.')
        self.prompt.textChanged.connect(self.cameos.sync)
        stories=QPushButton('Story Studio')
        stories.setStyleSheet('background:#533798;color:white;font-weight:bold')
        stories.clicked.connect(lambda:open_story(self))
        top.insertWidget(1,stories)
        downloads=QPushButton("Downloader")
        downloads.clicked.connect(lambda:workbench.open_downloads(self))
        top.insertWidget(3,downloads)
        # Explicit non-text cursors; keep native splitter and text-edit cursors.
        self.centralWidget().setCursor(Qt.ArrowCursor)
        for widget in (self.picture,self.video,self.stack,self.shell.sidebar,self.shell.nav_scroll.viewport(),self.list,self.list.viewport()):
            widget.setCursor(Qt.ArrowCursor)
        for button in self.findChildren(QAbstractButton):
            button.setCursor(Qt.ArrowCursor)
        if os.getenv('JUSTJAY_CURSOR_DEBUG')=='1':
            self._last_cursor_debug=None
            self._cursor_debug_timer=QTimer(self)
            self._cursor_debug_timer.timeout.connect(self._inspect_cursor)
            self._cursor_debug_timer.start(250)
            diagnostic('Cursor diagnostics enabled')
        self.provider_select.currentIndexChanged.connect(self.switch_provider)
        if self.cfg.get("provider")=="dreamina":self.provider_select.setCurrentIndex(3)
        elif self.cfg.get("provider")=="kinovi":self.provider_select.setCurrentIndex(2)
        elif self.cfg.get("provider")=="vivix":self.provider_select.setCurrentIndex(1)
        elif self.key:
            self.models=self.mart_models
            self.filter_models()
            self.refresh()
        self.update_price()
    def _inspect_cursor(self):
        widget=QApplication.widgetAt(QCursor.pos())
        if widget is None:return
        override=QApplication.overrideCursor()
        state=(widget.metaObject().className(),widget.objectName(),widget.cursor().shape().name,override.shape().name if override is not None else 'None')
        if state!=self._last_cursor_debug:
            self._last_cursor_debug=state
            diagnostic('Cursor: widget=%s name=%s shape=%s override=%s' % state)
    def remember_creative_settings(self):
        if self.current and self.fields:
            for name,widget in self.fields.items():
                if widget.property('durationControl'):self.finish_duration_edit(name,widget)
            current=self.values()
            saved={k:v for k,v in current.items() if creative_kind(k) or hasattr(self.fields[k],"size_mode")}
            if saved:self.creative_session[(self.provider,self.current['id'])]=saved
    def creative_initial(self,mid,name,choices,fallback):
        saved=self.creative_session.get((self.provider,mid),{})
        if name in saved and any(type(v) is type(saved[name]) and v==saved[name] for v in choices):return saved[name]
        return preferred_default(name,choices,fallback)
    def duration_widget(self,name,prop,choices,complete,default,required=False):
        # Only user actions change the shared preference. A model's fallback never does.
        w=QComboBox();w.setFixedWidth(145);w.setProperty('durationControl',True)
        w.duration_schema=prop;w.duration_complete=complete
        choices=[v for v in choices if v is not None and valid_value(prop,v)]
        preferred=self.cfg.get('duration_preference',DEFAULT_DURATION)
        initial=initial_duration(preferred,choices,default,prop,not complete)
        if not complete:
            w.setEditable(True);w.setInsertPolicy(QComboBox.NoInsert)
            if initial is not None and match_duration(initial,choices) is None:choices.append(initial)
        if not required or not choices:w.addItem('Enter seconds…' if required and not complete else 'Select duration…' if required else 'Provider default',None)
        for v in choices:
            n=seconds(v);label='Auto' if n==-1 or str(v).lower()=='auto' else (str(n)+' s' if n is not None else str(v))
            w.addItem(label,v)
        i=w.findData(initial)
        if i>=0:w.setCurrentIndex(i)
        if not complete:
            w.lineEdit().setPlaceholderText('Enter seconds')
            w.setToolTip('Provider did not advertise a complete duration list. Enter seconds; validate live credits before generating.')
            w.duration_dirty=False
            w.lineEdit().textEdited.connect(lambda _text,widget=w:setattr(widget,'duration_dirty',True))
            w.lineEdit().editingFinished.connect(lambda k=name,widget=w:self.finish_duration_edit(k,widget))
            w.editTextChanged.connect(self.invalidate)
        else:w.setToolTip('Model-supported durations. Your selection is remembered across models and providers.')
        if initial is not None and match_duration(preferred,[initial]) is None:
            w.setToolTip(w.toolTip()+'\nPreferred duration: '+str(preferred)+'; this model uses a supported alternative. Your preference is unchanged.')
        w.activated.connect(lambda _i,k=name,widget=w:self.remember_duration(k,widget))
        w.currentIndexChanged.connect(self.invalidate)
        return w
    def duration_widget_value(self,w):
        if not w.duration_complete and (w.currentIndex()<0 or w.currentText()!=w.itemText(w.currentIndex())):
            return parse_duration(w.currentText(),w.duration_schema)
        return w.currentData()
    def finish_duration_edit(self,k,w):
        if getattr(w,'duration_dirty',False):
            w.duration_dirty=False;self.remember_duration(k,w)
    def remember_duration(self,k,w):
        if self.fields.get(k) is not w:return
        v=self.duration_widget_value(w)
        if v is not None and valid_value(w.duration_schema,v):
            self.cfg['duration_preference']=v;save(self.cfg)
    def restore_duration(self,k,w,v):
        if v is None:
            i=w.findData(None)
            if i>=0:w.setCurrentIndex(i);return True
            return False
        choices=[w.itemData(i) for i in range(w.count())]
        match=match_duration(v,choices)
        if match is not None:w.setCurrentIndex(w.findData(match))
        elif not w.duration_complete:
            candidate=parse_duration(v,w.duration_schema)
            if candidate is None or not valid_value(w.duration_schema,candidate):return False
            w.setEditText(str(candidate))
        else:return False
        # Restoring a project changes its local duration, not the shared preference.
        w.duration_dirty=False
        return True
    def switch_provider(self,*args):
        new=self.provider_select.currentData()
        if new==self.provider:return
        self.remember_creative_settings()
        if self.provider=='vivix' and self.fields:self.cfg['vivix_settings']=self.values()
        elif self.provider=='kinovi':self.kinovi_models=self.models;self.cfg['kinovi_settings']=self.values()
        elif self.provider=='mart':
            self.mart_models=self.models
            if self.fields:self.cfg['mart_settings']=self.values()
        self.info.setToolTip('');self.provider=new;self.cfg['provider']=new;save(self.cfg);self.current=None;self.quoted=None;self.fields={};self.form.clear();self.model.blockSignals(True);self.model.clear()
        for w in self.provider_widgets:w.setVisible(new!='vivix')
        for w in (self.mode,self.audio_filter):w.setVisible(new=='mart')
        self.budget_panel.setVisible(new=='mart');self.qbtn.setVisible(new!='vivix');self.balance.setText('Not connected');self.qbtn.setText('Validate live price');self.qbtn.setEnabled(True);self.model.blockSignals(False)
        if hasattr(self,'optimize_images'):self.optimize_images.setVisible(new!='dreamina')
        self.dm_restore=None
        if new=='dreamina':
            self.dm_filter()
            self.dm_refresh()
        elif new=='vivix':
            self.refresh_balance()
            self.models=[{'id':k,'display_name':v,'type':'video'} for k,v in VIVIX_MODELS.items()];self.model.blockSignals(True)
            for m in self.models:self.model.addItem(m['display_name'],m)
            self.model.setCurrentIndex(max(0,list(VIVIX_MODELS).index(self.cfg['vivix_model']) if self.cfg.get('vivix_model') in VIVIX_MODELS else 0));self.model.blockSignals(False);self.detail()
        elif new=='kinovi':
            self.models=self.kinovi_models;self.kinovi_filter()
            if self.kkey:self.refresh()
        else:
            self.models=self.mart_models;self.pending_restore={'model':self.cfg.get('model'),'settings':{k:v for k,v in self.cfg.get('mart_settings',{}).items() if not is_duration(k)}};self.filter_models()
            if self.key:self.refresh()
        self.invalidate()
    def vivix_detail(self):
        m=self.model.currentData()
        if not m:return
        self.remember_creative_settings();old_mid=(self.current or {}).get('id') or self.cfg.get('vivix_model');old=self.values() or self.cfg.get('vivix_settings',{});self.current=m;self.schema={};self.fields={};self.form.clear();self.cfg['vivix_model']=m['id'];save(self.cfg)
        for k,label,vals,default,width in [('aspect_ratio','Aspect Ratio',['16:9','9:16','1:1','4:3','3:4'],'9:16',110),('duration','Duration',list(range(5,16)),10,110),('resolution','Resolution',['720p','1080p','1440p'],'720p',110),('pe_mode','Enhancement',['standard','enhanced'],'standard',130)]:
            if is_duration(k):
                w=self.duration_widget(k,{'type':'integer','enum':vals},vals,True,old.get(k,default),True)
                self.fields[k]=w;self.form.addRow(label,w);w.currentIndexChanged.connect(self.vivix_changed)
                continue
            w=QComboBox()
            for v in vals:w.addItem(str(v),v)
            initial=old.get(k,default) if not creative_kind(k) or old_mid==m['id'] else default
            if creative_kind(k):
                saved=self.creative_session.get(('vivix',m['id']),{})
                if k in saved and saved[k] in vals:initial=saved[k]
                elif old_mid!=m['id'] or k not in old:initial=self.creative_initial(m['id'],k,vals,default)
            i=w.findData(initial);w.setCurrentIndex(i if i>=0 else max(0,w.findData(default)));w.setFixedWidth(width);self.fields[k]=w;self.form.addRow(label,w);w.currentIndexChanged.connect(self.vivix_changed)
        w=QLineEdit();w.setPlaceholderText('Random');w.setText(str(old.get('seed','')));w.setFixedWidth(130);self.fields['seed']=w;self.form.addRow('Seed',w);w.textChanged.connect(self.vivix_changed)
        self.info.setText('Vivix · OMNI: 8 images / 4 videos / 4 audio · or keyframes · Direct billing');self.vivix_changed()
    def vivix_changed(self,*args):
        self.cfg['vivix_settings']=self.values();save(self.cfg);self.invalidate()
    def vivix_cost(self):
        v=self.values()
        images,video,audio,keys=reference_stats(self.refs,self.optimize_images.isChecked())
        return vivix_estimate(self.current['id'],v['resolution'],v['duration'],images,self.cfg.get('vivix_pricing',VIVIX_PRICING),video,audio,keys)
    def edit_vivix_pricing(self):
        raw,ok=QInputDialog.getMultiLineText(self,'Vivix estimated pricing','Editable promotional rates (USD/sec), reference fee and credit purchase price:',json.dumps({**VIVIX_PRICING,**self.cfg.get('vivix_pricing',{})},indent=2))
        if not ok:return
        try:
            config=json.loads(raw)
            for model in VIVIX_MODELS:
                for res in ('720p','1080p','1440p'):vivix_estimate(model,res,10,1,config)
        except Exception as e:return QMessageBox.warning(self,'Invalid pricing',str(e))
        self.cfg['vivix_pricing']=config;save(self.cfg);self.update_price()
    def generate_vivix(self):
        if self.active_job:return
        if not self.vkey:return self.settings()
        try:
            if self.cameos.active() and not self.cameos.review(self,True):return
            prompt=self.cameos.compile().strip();project=self.project_data();v=self.values();refs=list(self.refs)
            if not prompt:raise ValueError('Enter a prompt')
            reference_stats(refs,self.optimize_images.isChecked())
            body={'model':self.current['id'],'pe_mode':v['pe_mode'],'jobs':[{'prompt':prompt,'duration':v['duration'],'aspect_ratio':v['aspect_ratio'],'resolution':v['resolution']}]}
            if v.get('seed','')!='':
                seed=int(v['seed']);assert 0<=seed<=2147483647,'Seed must be 0–2147483647';body['seed']=seed
        except Exception as e:return QMessageBox.warning(self,'Vivix settings',str(e))
        try:pricing=self.vivix_cost()
        except Exception as e:return QMessageBox.warning(self,'Vivix pricing',str(e))
        if QMessageBox.question(self,'Vivix paid generation',vivix_cost_label(pricing)+'\nSubmit directly to Vivix? Provider charges apply; no Studio price limit.')!=QMessageBox.Yes:return
        a=Vivix(self.vkey);out=self.output();date=time.strftime('%Y-%m-%d');name=self.creation_name.text().strip() or VIVIX_MODELS[body['model']];dest=out/date if self.date_folders.isChecked() else out;dest.mkdir(parents=True,exist_ok=True);base=(self.name_template.text() or '{name}').replace('{name}',name).replace('{model}',VIVIX_MODELS[body['model']]).replace('{date}',date);opt=self.optimize_images.isChecked();uid=str(uuid.uuid4());self.active_title=name+' • Vivix';self.active_status='Submitting';self.last_request=safe_request(body)
        def work(status):
            manifest=job_folder(out,'Pending')/(uid+'.json');record={'creation_id':uid,'filename_model':VIVIX_MODELS[body['model']],'provider':'vivix','pricing_estimate':pricing,'creation_name':name,'output_folder':str(dest),'output_root':str(out),'filename_base':base,'request':body,'endpoint':'/v1/videos/jobs','project':project,'references':[str(p) for _,_,p in refs],'started_at':time.time()};write_json(manifest,record)
            try:
                def upload(p,k):
                    status('Uploading Vivix '+k.lower()+' reference')
                    if k=='Image' and opt:p=prepare_image(p,ROOT/'UploadCache')
                    return a.upload(p,k)
                attach_references(body['jobs'][0],refs,upload)
                if QThread.currentThread().isInterruptionRequested():raise RuntimeError('Stopped waiting before submission')
                write_json(manifest,record);record['response']=a.submit(body);write_json(manifest,record)
                return self.finish_vivix(a,record,manifest,status)
            except Exception:
                if manifest.exists():move_job(manifest,record,out,'Interrupted')
                raise
        self.task(work,self.take_callback(project),kind='generation')
    def finish_vivix(self,a,record,manifest,status):
        result=record['response'];id=result['job_id'];previous=None
        while result.get('status') in ('queued','processing'):
            if result['status']!=previous:status('Generation status: '+result['status']);previous=result['status']
            for _ in range(5):
                if QThread.currentThread().isInterruptionRequested():raise RuntimeError('Stopped waiting; remote Vivix job may continue. Resume using manifest.')
                time.sleep(1)
            result=a.poll(id);record['response']=result;write_json(manifest,record)
        if result.get('status')!='succeeded':raise RuntimeError('Vivix job '+str(result.get('status'))+': '+str(result.get('error')))
        dest=Path(record['output_folder']);dest.mkdir(parents=True,exist_ok=True);stem=creation_stem(dest,record['filename_base'],record);p=dest/(stem+'.mp4');tmp=p.with_name(uuid.uuid4().hex+'.part')
        try:a.download(result['video_url'],tmp);publish_new(tmp,p)
        finally:tmp.unlink(missing_ok=True)
        record.update(outputs=[str(p)],completed_at=time.time());save_creation(dest/(stem+'.json'),record);manifest.unlink(missing_ok=True)
        return [str(p)],{**result,'provider':'vivix','pricing_estimate':record.get('pricing_estimate')},False
    def clear_prompt(self):
        self.prompt.picker.hide()
        if self.prompt.toPlainText():
            cursor=self.prompt.textCursor()
            cursor.beginEditBlock()
            cursor.select(QTextCursor.Document)
            cursor.removeSelectedText()
            cursor.endEditBlock()
            self.prompt.setTextCursor(cursor)
        self.prompt.setFocus()
    def expand_prompt(self):
        dialog=QDialog(self);dialog.setWindowTitle('JUSTJAY / Expanded prompt editor')
        dialog.setWindowFlag(Qt.WindowMaximizeButtonHint,True)
        dialog.setSizeGripEnabled(True);dialog.resize(900,650)
        layout=QVBoxLayout(dialog)
        layout.addWidget(QLabel('PROMPT — Type @ to insert a reference.'))
        editor=ReferenceEditor(dialog);editor.set_cameos(self.cameos);editor.set_references(list(self.prompt.entries))
        editor.setPlainText(self.prompt.toPlainText());layout.addWidget(editor,1)
        cursor=editor.textCursor();cursor.setPosition(self.prompt.textCursor().position());editor.setTextCursor(cursor)
        footer=QHBoxLayout();layout.addLayout(footer)
        count=QLabel();footer.addWidget(count);footer.addStretch()
        def update_count():count.setText(f'{len(editor.toPlainText())} characters')
        editor.textChanged.connect(update_count);update_count()
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Apply prompt')
        buttons.button(QDialogButtonBox.Ok).setAutoDefault(False)
        buttons.button(QDialogButtonBox.Cancel).setAutoDefault(False)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);footer.addWidget(buttons)
        editor.setFocus()
        if dialog.exec()==QDialog.Accepted:
            value=editor.toPlainText();position=editor.textCursor().position()
            if value!=self.prompt.toPlainText():
                cursor=self.prompt.textCursor();cursor.beginEditBlock();cursor.select(QTextCursor.Document);cursor.insertText(value);cursor.endEditBlock()
            cursor=self.prompt.textCursor();cursor.setPosition(position);self.prompt.setTextCursor(cursor)
            self.prompt.setFocus()
    def note(self,s):
        msg=str(s)
        for key in (self.key,self.vkey,self.kkey):
            if key:msg=msg.replace(key,'[redacted]')
        msg=redact(msg)
        if msg.startswith('Generation status: '):
            self.active_status=msg.split(': ',1)[1]
            # Filter only unchanged polling states; preserve errors and other messages.
            if self.active_job is not None:
                if getattr(self,'_last_logged_generation_status',None)==msg:return
                self._last_logged_generation_status=msg
        self.log.appendPlainText('['+time.strftime('%H:%M:%S')+'] '+msg)
        self.statusBar().showMessage('Generation active — see technical log' if self.active_job else msg)
        diagnostic(msg)
    def invalidate(self,*a):
        self.revision+=1;self.dm_offer=None;self.quoted=None;self.kinovi_quote=None;self.update_price()
    def spending_changed(self,*args):
        auto=self.spend_mode.currentData()=='auto'
        self.tolerance.setVisible(auto);self.ceiling.setVisible(auto);self.budget.setVisible(not auto);self.use_budget.setVisible(not auto)
        self.cfg.update(spend_mode=self.spend_mode.currentData(),spend_tolerance=self.tolerance.value(),spend_ceiling=self.ceiling.text(),budget=self.budget.text());save(self.cfg)
        self.invalidate()
    def budget_value(self):
        if self.spend_mode.currentData()=='auto':
            if not self.quoted:return None
            return authorized_limit(self.quoted[1].get('max_cost_usd'),self.tolerance.value(),self.ceiling.text())
        try:
            v=float(self.budget.text().strip())
            return v if math.isfinite(v) and 0.0001<=v<=10000 else None
        except ValueError:return None
    def set_balance(self,b):
        try:
            v=float(b.get('available_usd'));self.available=v if math.isfinite(v) else None
        except (ValueError,TypeError):self.available=None
        self.balance.setText('Available $'+str(b.get('available_usd','?')));self.update_price()
    @staticmethod
    def fetch_duration_limit(provider,model,key,store=None,stamp=None):
        from duration_settings import max_duration
        from kinovi import Kinovi
        mid=model['id']
        if provider=='mart':
            detail=API(key).call('GET','/v1/models/'+quote(mid,safe='/'))
        else:
            detail=Kinovi(key).connect().call('get_model_params',modelId=mid)
        schema=detail.get('parameters' if provider=='mart' else 'jsonSchema')
        if not isinstance(schema,dict) or not isinstance(schema.get('properties'),dict) or not schema['properties']:
            raise ValueError('Model settings unavailable. Keeping previous details.')
        value=max_duration(provider,model,detail)
        if store is None:return value
        store.save_detail(mid,detail,stamp,model)
        return value,detail,stamp

    def refresh_balance(self):
        if self.provider=='dreamina':return self.dm_refresh_balance()
        if self.provider=="kinovi":return self.kinovi_refresh_balance()
        if self.provider=="vivix":
            request=object()
            self._vivix_balance_request=request
            key=self.vkey
            if not key:
                self.balance.setText('Vivix • Add API key')
                return
            self.balance.setText('Vivix • Checking credits…')
            def lookup(status):
                try:
                    return f'Vivix • {Vivix(key).video_balance():,} video credits'
                except Exception:
                    return 'Vivix • Balance unavailable'
            def display(label):
                if self.provider=='vivix' and key==self.vkey and request is self._vivix_balance_request:
                    self.balance.setText(label)
            return self.task(lookup,display,'vivix_balance')
        if not self.key:return self.settings()
        a=API(self.key);self.task(lambda s:a.call('GET','/v1/balance',headers={'Cache-Control':'no-cache'}),lambda b:self.set_balance(b) if a.key==self.key and self.provider=="mart" else None)
    def use_quote(self):
        if not self.quoted:return self.note('Get a live quote first.')
        v=self.quoted[1].get('max_cost_usd')
        if isinstance(v,(int,float)) and math.isfinite(v):
            previous=self.quoted;self.budget.setText(str(v));self.quoted=previous;self.update_price()
    def update_price(self,*args):
        self.vivix_rates.setVisible(self.provider=="vivix")
        if hasattr(self,"connect_provider") and self.sync_connections():return
        if self.provider=='dreamina':return self.dm_price()
        if self.provider=="kinovi":return self.kinovi_update_price()
        if self.provider=="vivix":
            self.price.setStyleSheet('font-size:18px;color:#a9e5b9');valid=True
            try:
                e=self.vivix_cost();msg=vivix_cost_label(e)+f" · Base ${e['base_usd']:.4f} / Images ${e['image_usd']:.4f} / Video ${e['video_usd']:.4f} / Audio ${e['audio_usd']:.4f}"
            except Exception as e:msg='Vivix: '+str(e);valid=False
            self.price.setText(msg if self.vkey else msg+' · Enter API key');self.gen.setEnabled(bool(valid and self.current and self.vkey and self.prompt.toPlainText().strip() and not self.active_job));return
        self.gen.setEnabled(False);color='#a9e5b9';msg='Validate live price to calculate your spending limit' if self.spend_mode.currentData()=='auto' else 'Quote required before generation'
        if self.quoted:
            p,q,_=self.quoted;v=q.get('max_cost_usd');b=self.budget_value();msg=f"Estimate ${q.get('cost_usd')}  •  Validated maximum ${v}  •  Your limit ${b}"
            reason=''
            if q.get('valid') is not True or not isinstance(v,(int,float)) or not math.isfinite(v):reason='Invalid quote'
            elif b is None:reason='Enter a valid spending limit'
            elif v<0 or v>b:reason='Exceeds spending limit'
            elif q.get('within_max_cost') is False:reason='Validation exceeds requested limit'
            elif self.available is not None and v>self.available:reason='Insufficient available balance — refresh balance'
            if reason:color='#ff9999';msg+='  •  '+reason
            else:self.gen.setEnabled(self.active_job is None)
        self.price.setStyleSheet('font-size:18px;color:'+color);self.price.setText(msg)
    def refresh_empty_preview_label(self):
        if not getattr(self,'last',None):
            self.filename.setText('Generation in progress' if self.active_job else 'No media loaded')

    def toggle_activity(self):
        if not self.active_job:return
        if self.stack.currentWidget() is self.comet:
            self.stack.setCurrentWidget(self.previous_preview)
        else:
            self.previous_preview=self.stack.currentWidget()
            self.player.pause()
            self.stack.setCurrentWidget(self.comet)

    def tick(self):
        if self.active_job:
            elapsed=int(time.monotonic()-self.started);self.job_label.setText(f'{getattr(self,"active_title","Creation")} • {getattr(self,"active_status","Working")} • {elapsed//60:02d}:{elapsed%60:02d} elapsed')
            status=getattr(self,'active_status','Working')
            if self.active_job.isInterruptionRequested():status='Stopping wait'
            width=max(120,self.stack.width()-36)
            fit=lambda text:self.activity.fontMetrics().elidedText(text,Qt.ElideRight,width).replace('&','&&')
            self.activity.setText(fit(f'{self.comet.action}  ·  {elapsed//60:02d}:{elapsed%60:02d}  ·  {status}')+'\n'+fit(self.job_detail))
    def stop_polling(self):
        if self.active_job:
            self.active_job.requestInterruption();self.stop_wait.setEnabled(False);self.note('Stop requested; remote job is not canceled. Resume using its manifest.')
    def task(self,fn,done,kind='general'):
        if kind=='generation' and self.active_job:return
        w=Worker(fn);self.jobs[w]=(done,kind);w.status.connect(self.note);w.done.connect(self.task_done);w.error.connect(self.task_error);w.finished.connect(self.task_cleanup)
        if kind=='generation':
            model=str((self.current or {}).get('id',''))
            if getattr(self,'active_status','') in ('Resuming','Checking saved job'):
                self.comet.action='Resuming'
                model=getattr(self,'active_title','Saved job')
            else:
                self.comet.action='Upscaling' if 'upscal' in model.lower() else 'Generating'
            provider={'mart':'MartLLM','kinovi':'Kinovi','vivix':'Vivix','dreamina':'Dreamina'}.get(self.provider,self.provider)
            self.job_detail=provider+'  ·  '+model
            if self.provider=='mart' and self.comet.action=='Upscaling':
                settings=self.values()
                size=settings.get('resolution')
                if 'upscale_factor' in settings:size=str(settings['upscale_factor'])+'×'
                if size:self.job_detail+='  ·  '+str(size)
            self.activity.show()
            self.active_job=w
            self.refresh_empty_preview_label()
            self.toggle_activity()
            self._last_logged_generation_status=None;self.started=time.monotonic();self.stop_wait.setEnabled(True);self.tick();self.update_price()
        if kind=='quote':self.qbtn.setEnabled(False)
        w.start()
    def release_task(self,w):
        if w is self.active_job:
            if self.stack.currentWidget() is self.comet:self.toggle_activity()
            self.activity.hide()
            self.active_job=None;self.stop_wait.setEnabled(False);self.job_label.clear()
            self.refresh_empty_preview_label()
        if self.jobs[w][1]=='quote':self.qbtn.setEnabled(True)
        self.update_price()
    def task_done(self,x):
        w=self.sender();done,kind=self.jobs[w];self.release_task(w);done(x)
    def task_error(self,e):
        w=self.sender();self.release_task(w);self.note(e)
        if e.startswith('Stopped waiting'):return
        try:d=json.loads(e[e.index('{'):]);err=d.get('error',{});msg=err.get('message',e) if isinstance(err,dict) else str(err)
        except (ValueError,TypeError,AttributeError):msg=e
        box=QMessageBox(self);box.setIcon(QMessageBox.Warning);box.setWindowTitle('Request failed');box.setText((msg if len(msg)<700 else 'Request failed. See technical details.')+('\n\n'+e.split('\n\n',1)[1] if '\n\n' in e else ''));box.setDetailedText(e);box.exec()
    def task_cleanup(self):
        w=self.sender();self.jobs.pop(w,None);w.deleteLater();self.update_price()
    def provider_status(self,code):
        if code=='dreamina':return self.dm_state
        key={'mart':self.key,'vivix':self.vkey,'kinovi':self.kkey}[code]
        return 'Key set' if key.strip() else 'Setup'

    def needs_connection(self):
        return self.provider_status(self.provider) not in ('Key set','Connected')

    def sync_connections(self):
        combo=self.provider_select
        for i in range(combo.count()):
            code=combo.itemData(i)
            status=self.provider_status(code)
            text=self.provider_names[code]+'  ·  '+status
            if combo.itemText(i)!=text:
                combo.setItemText(i,text)
                combo.setItemData(i,'API key configured. Check balance to verify access.' if status=='Key set' else status,Qt.ToolTipRole)
        missing=self.needs_connection()
        self.connect_provider.setVisible(missing)
        self.gen.setVisible(not missing)
        self.qbtn.setVisible(not missing and self.provider!='vivix')
        self.budget_panel.setVisible(not missing and self.provider=='mart')
        if missing:
            self.gen.setEnabled(False)
            self.qbtn.setEnabled(False)
            checking=self.provider=='dreamina' and self.dm_state in ('Checking…','Signing in…')
            self.connect_provider.setEnabled(not checking and not self.active_job)
            self.connect_provider.setText(self.dm_state if checking else 'Connect Provider')
            self.price.setStyleSheet('font-size:15px;color:#cfc7ff')
            self.price.setText('Approve access in your browser, then return to Studio.' if checking and self.dm_state=='Signing in…' else 'Checking your Dreamina session…' if checking else
                               'Connect '+self.provider_names[self.provider]+' to generate. Local editing is available.')
        elif self.provider=='mart':
            self.qbtn.setEnabled(not any(kind=='quote' for _,kind in self.jobs.values()))
        return missing

    def settings(self):
        if self.provider=='dreamina':return self.dm_account_action()
        code=self.provider
        name=self.provider_names[code]
        service,attr,site,keys,instruction={
            'mart':(SERVICE,'key','https://martllm.com/signup','https://martllm.com/',
                    'Copy your first key from the dashboard, or open Dashboard → API keys to create one.'),
            'kinovi':(KINOVI_SERVICE,'kkey','https://kinovi.ai/','https://kinovi.ai/api-keys',
                      'Open API Keys in Kinovi and create a key for Studio.'),
            'vivix':(VIVIX_SERVICE,'vkey','https://developers.vivix.ai/','https://developers.vivix.ai/api-keys',
                     'Open the Vivix developer platform and choose API Keys to create a key.'),
        }[code]
        dialog=QDialog(self)
        dialog.setWindowTitle('Connect to '+name)
        dialog.setStyleSheet(workbench.DIALOG_THEME)
        dialog.setFixedWidth(510)
        layout=QVBoxLayout(dialog)
        layout.setContentsMargins(24,22,24,22)
        layout.setSpacing(14)
        def label(text,style=''):
            item=QLabel(text)
            item.setWordWrap(True)
            if style:item.setStyleSheet(style)
            layout.addWidget(item)
        label('Connect to '+name,'font-size:23px;font-weight:bold;color:#e5ddff')
        label('1. Sign in or create a '+name+' account. Check your balance and add credits if needed.')
        label('2. '+instruction)
        links=QHBoxLayout()
        layout.addLayout(links)
        def visit(url):
            if not QDesktopServices.openUrl(QUrl(url)):
                QMessageBox.information(dialog,'Open in your browser',url)
            else:
                field.setFocus()
                self.statusBar().showMessage('Return to JUSTJAY Studio → Studio → API key to finish connecting '+name+'.',15000)
        for caption,url in [('Create account' if code=='mart' else 'Create account / Sign in',site),('Open MartLLM' if code=='mart' else 'Get API key',keys)]:
            button=QPushButton(caption)
            button.setToolTip(url)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked=False,target=url:visit(target))
            links.addWidget(button)
        label('3. Return to JUSTJAY Studio, paste the key below and click Save and connect.','color:#9bf2dc;font-weight:bold')
        label('Closed this window? Select '+name+' again and choose Studio → API key.')
        field=QLineEdit()
        field.setEchoMode(QLineEdit.Password)
        field.setPlaceholderText('Enter a replacement key' if getattr(self,attr) else 'Enter API key')
        field.setAccessibleName(name+' API key')
        layout.addWidget(field)
        label('Studio saves the key in Windows Credential Manager. Connecting loads account information without submitting a generation.','color:#bebcd9')
        actions=QHBoxLayout()
        layout.addLayout(actions)
        cancel=QPushButton('Cancel')
        cancel.clicked.connect(dialog.reject)
        actions.addWidget(cancel)
        actions.addStretch()
        save_key=QPushButton('Save and connect')
        save_key.setStyleSheet('background:#6b47bc;color:white;font-weight:bold')
        save_key.setEnabled(False)
        save_key.setDefault(True)
        actions.addWidget(save_key)
        field.textChanged.connect(lambda text:save_key.setEnabled(bool(text.strip())))
        def save_credential():
            value=field.text().strip()
            if not value:return
            try:keyring.set_password(service,'api',value)
            except Exception:
                QMessageBox.warning(dialog,'Unable to save key','Check Windows Credential Manager and try again. Your settings are unchanged.')
                return
            setattr(self,attr,value)
            dialog.accept()
        save_key.clicked.connect(save_credential)
        field.setFocus()
        if dialog.exec()!=QDialog.Accepted:return
        if code=='vivix':
            self.invalidate()
            self.refresh_balance()
            return
        if code=='mart':
            self.cache.clear()
            self.available=None
        self.reset_catalog(code)
        self.current=None
        self.schema={}
        self.invalidate()
        self.filter_models()
        self.refresh()
    def output(self):
        p=Path(self.cfg.get('output',str(ROOT/'Output')));p.mkdir(parents=True,exist_ok=True);return p
    def folder(self):
        p=QFileDialog.getExistingDirectory(self,'Output folder',str(self.output()))
        if p:self.cfg['output']=p;save(self.cfg)
    def load_mart_picker(self):
        if not self.key:return
        if any(kind in ('mart_refresh','mart_picker') for _,kind in self.jobs.values()):return
        if self.provider=='mart':
            self.refresh()
            return
        if self.mart_models:return
        key=self.key
        def work(status):
            try:data=API(key).call('GET','/v1/models?type=image,video')
            except Exception:return []
            rows=data.get('data') if isinstance(data,dict) else data
            if not isinstance(rows,list):return []
            return [m for m in rows if isinstance(m,dict) and isinstance(m.get('id'),str) and m['id']]
        def done(models):
            if key==self.key and self.provider!='mart' and not self.mart_models:
                self.mart_models=models
        self.task(work,done,kind='mart_picker')
    def reset_catalog(self,code):
        mart=code=='mart'
        store=picker.ModelStore(ROOT,code,self.key if mart else self.kkey)
        self.stop_duration_scan(code)
        self.catalogs[code]=store
        setattr(self,code+'_models',store.rows)
        if mart:self.model_cache=store.details
        else:self.kinovi_contracts=store.details
        if self.provider==code:self.models=store.rows
        self.clear_limits(code)

    def clear_limits(self,code):
        for key in list(self.duration_limits):
            if key[0]==code:self.duration_limits.pop(key)

    def refresh(self):
        if self.provider=='dreamina':return self.dm_refresh(force=True)
        if self.provider=='vivix':return
        self.sync_catalog(self.provider)
        self.refresh_balance()

    def stop_duration_scan(self,code):
        stop=self.duration_scans.pop(code,None)
        if stop:stop.set()

    def schedule_duration_scan(self,code):
        # Let the active model load first. Picker opens never start a scan.
        from threading import Event,Thread
        from kinovi import Kinovi
        store=self.catalogs[code]
        stamp=store.stamp
        key=self.key if code=='mart' else self.kkey
        if not key or not store.rows or code in self.duration_scans:return
        stop=Event()
        self.duration_scans[code]=stop
        def begin():
            if stop.is_set() or stamp!=store.stamp:return
            rows=[m for m in store.rows if model_type(m)=='Video' and m['id'] not in store.limits and not store.details.get(m['id'])]
            if not rows:return
            store.remaining=len(rows)
            def scan():
                # One read-only request at a time. Reuse the Kinovi handshake.
                client=None
                failures=0
                try:
                    for row in rows:
                        if stop.is_set():break
                        mid=row['id']
                        try:
                            if mid in store.limits or store.details.get(mid):continue
                            if client is None:client=API(key) if code=='mart' else Kinovi(key).connect()
                            detail=(client.call('GET','/v1/models/'+quote(mid,safe='/')) if code=='mart'
                                    else client.call('get_model_params',modelId=mid))
                            if stop.is_set():break
                            store.save_detail(mid,detail,stamp,row)
                            if not stop.is_set() and store.stamp==stamp:
                                store.details[mid]=detail
                            failures=0
                        except Exception:
                            failures+=1
                            if failures>=3 or stop.wait(failures):break
                        finally:
                            if not stop.is_set():store.remaining-=1
                        if stop.wait(.15):break
                finally:
                    if not stop.is_set():store.remaining=0
            Thread(target=scan,daemon=True,name=code+'-durations').start()
        QTimer.singleShot(900,self,begin)

    def sync_catalog(self,code,force=False,prices=False):
        from kinovi import Kinovi,attach_public_rates,public_rates
        store=self.catalogs[code]
        full=force or not store.fresh()
        if not full and not prices:return self.schedule_duration_scan(code)
        key=self.key if code=='mart' else self.kkey
        if not key or getattr(store,'busy',False):return
        if full:
            self.stop_duration_scan(code)
            store.remaining=0
        store.busy=True
        self.catalog_status[code]='Refreshing models…' if full else 'Updating rates…'
        stamp=time.time() if full else store.stamp
        def work(status):
            try:
                warning=''
                if code=='mart':
                    data=API(key).call('GET','/v1/models?type=image,video',headers={'Cache-Control':'no-cache'})
                    rows=data.get('data') if isinstance(data,dict) else data
                    if not isinstance(rows,list) or not rows or not all(isinstance(m,dict) and isinstance(m.get('id'),str) and m['id'] for m in rows):
                        raise ValueError('Empty or invalid catalog')
                    if not full:
                        rates={m['id']:m.get('pricing') or {} for m in rows}
                        rows=[dict(m,pricing=rates.get(m['id'],{})) for m in store.rows]
                else:
                    rows=Kinovi(key).connect().catalog() if full else [dict(m) for m in store.rows]
                    if not rows:raise ValueError('Empty catalog')
                    rates=public_rates()
                    if rates:attach_public_rates(rows,rates)
                    else:
                        warning='Price refresh failed'
                        old={m['id']:m['_public_rate'] for m in store.rows if '_public_rate' in m}
                        for m in rows:
                            if m['id'] in old:m['_public_rate']=old[m['id']]
                if not full and rows==store.rows:return [],warning
                if not store.save(rows,full,stamp):warning='Could not save model cache'
                return rows,warning
            except Exception:
                return [],'Model refresh failed' if full else 'Price refresh failed'
        def done(result):
            store.busy=False
            if self.catalogs[code] is not store:return
            rows,warning=result
            self.catalog_status[code]=warning
            if warning:self.note(code+' • '+warning)
            if not rows:return
            if full:
                store.limits.update(store.read_limits(rows,{}))
                self.clear_limits(code)
            store.rows,store.stamp=rows,stamp
            setattr(self,code+'_models',rows)
            if full:self.schedule_duration_scan(code)
            if self.provider!=code:return
            self.models=rows
            if full:
                self.remember_creative_settings()
                self.current=None
                self.filter_models()
                return
            # Update combo data without firing selection changes or rebuilding controls.
            by_id={m['id']:m for m in rows}
            hidden=self.hidden_ids()
            with QSignalBlocker(self.model):
                for i in range(self.model.count()):
                    mid=(self.model.itemData(i) or {}).get('id')
                    if mid in by_id:
                        self.model.setItemData(i,by_id[mid])
                        if code=='mart':
                            v,u=rate(by_id[mid])
                            label=('[Hidden] ' if mid in hidden else '')+model_name(by_id[mid])
                            self.model.setItemText(i,label+(f'  |  ${v:g}/{u}' if v is not None else ''))
            if self.current and self.current['id'] in by_id:
                row=by_id[self.current['id']]
                if code=='mart':
                    self.current['pricing']=row['pricing']
                    self.info.setToolTip(pricing_text(self.current))
                    self.show_input_limits()
                else:self.current=row
                self.update_price()
        self.task(work,done,kind=code+'_picker')
    def compare_prices(self):
        if self.provider=='dreamina':return self.browse_button.click()
        if self.provider=="kinovi":return self.kinovi_prices()
        if self.provider=="vivix":return
        if not self.models:return self.note('Refresh models first.')
        dlg=QDialog(self);dlg.setWindowTitle('JUSTJAY / Catalog price comparison');dlg.resize(1000,650)
        layout=QVBoxLayout(dlg);heading=QLabel('MODEL PRICE COMPARISON');heading.setStyleSheet('font-size:22px;font-weight:700;color:#b8a4ff');layout.addWidget(heading)
        controls=QHBoxLayout();layout.addLayout(controls)
        kind=QComboBox();kind.addItems(['Video','Image','Audio','Other','All']);controls.addWidget(kind)
        unit=QComboBox();controls.addWidget(unit); af=QComboBox();af.addItems(['All audio','Audio supported','Unknown']);controls.addWidget(af);res=QComboBox();res.addItems(['Catalog base','480p','720p','1080p']+sorted({str(r.get('resolution')) for m in self.models for r in (m.get('pricing') or {}).get('resolutions',[]) if r.get('resolution') not in (None,'480p','720p','1080p')}));controls.addWidget(res)
        search=QLineEdit();search.setPlaceholderText('Search models…');controls.addWidget(search,1)
        seconds=QSpinBox();seconds.setRange(1,300);seconds.setValue(12);seconds.setSuffix(' s');controls.addWidget(QLabel('Compare duration'));controls.addWidget(seconds)
        table=QTableWidget(0,6);table.setHorizontalHeaderLabels(['Model','Type','Billing unit','USD / unit','Estimated USD','Audio']);table.setSelectionBehavior(QAbstractItemView.SelectRows);table.setSelectionMode(QAbstractItemView.SingleSelection);table.setEditTriggers(QAbstractItemView.NoEditTriggers);table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch);layout.addWidget(table,1)
        summary=QLabel();summary.setWordWrap(True);layout.addWidget(summary)
        notice=QLabel('Advertised catalog rates only. Estimates assume linear per-second billing or one image. Duration, resolution, audio, references and seller availability may change the actual price. Get a live quote before generating.');notice.setWordWrap(True);layout.addWidget(notice)
        buttons=QHBoxLayout();layout.addLayout(buttons);buttons.addStretch();choose=QPushButton('Use selected model');buttons.addWidget(choose);close=QPushButton('Close');buttons.addWidget(close);close.clicked.connect(dlg.reject)
        include_hidden=QCheckBox('Include hidden models');layout.insertWidget(2,include_hidden)
        def fill(*args):
            rows=[m for m in self.models if (include_hidden.isChecked() or m['id'] not in self.hidden_ids()) and (kind.currentText()=='All' or model_type(m)==kind.currentText()) and (unit.currentText()=='All units' or rate(m)[1]==unit.currentText()) and audio_match({**m,**self.model_cache.get(m['id'],{})},af.currentText()) and all(t in m['id'].lower() for t in search.text().lower().split())]
            rows.sort(key=lambda m:(resolution_rate(m,res.currentText())[0] is None,rate(m)[1],resolution_rate(m,res.currentText())[0] if resolution_rate(m,res.currentText())[0] is not None else float('inf'),m['id']))
            table.setSortingEnabled(False);table.setRowCount(len(rows))
            for i,m in enumerate(rows):
                v,u=resolution_rate(m,res.currentText());est=v*seconds.value() if v is not None and u in ('second','seconds') else v if v is not None and u in ('image','images') else None
                for j,val in enumerate([model_name(m),model_type(m),u or 'Unknown',v,est,audio_cap({**m,**self.model_cache.get(m['id'],{})})]):
                    item=QTableWidgetItem()
                    if val is None:item.setText('—')
                    elif isinstance(val,(int,float)):item.setData(Qt.DisplayRole,val)
                    else:item.setText(val)
                    item.setData(Qt.UserRole,m['id']);table.setItem(i,j,item)
            summary.setText(f'{len(rows)} models • sorted by billing unit, then lowest advertised rate • click a column to sort')
            table.setSortingEnabled(True)
        def units(*args):
            unit.blockSignals(True);unit.clear();unit.addItem('All units');unit.addItems(sorted({rate(m)[1] for m in self.models if rate(m)[1] and (kind.currentText()=='All' or model_type(m)==kind.currentText())}));unit.blockSignals(False);fill()
        selected=[]
        def pick(*args):
            item=table.item(table.currentRow(),0)
            if item:selected.append(item.data(Qt.UserRole));dlg.accept()
        choose.clicked.connect(pick);table.cellDoubleClicked.connect(pick);kind.currentIndexChanged.connect(units);unit.currentIndexChanged.connect(fill);search.textChanged.connect(fill);seconds.valueChanged.connect(fill);af.currentIndexChanged.connect(fill);res.currentIndexChanged.connect(fill);include_hidden.toggled.connect(fill);units()
        if dlg.exec() and selected:
            for w in (self.kind,self.mode,self.sort,self.search):w.blockSignals(True)
            self.audio_filter.blockSignals(True);self.audio_filter.setCurrentText('All audio');self.audio_filter.blockSignals(False);self.kind.setCurrentText('All');self.mode.setCurrentText('All modes');self.sort.setCurrentText('Name');self.search.clear()
            for w in (self.kind,self.mode,self.sort,self.search):w.blockSignals(False)
            if selected[0] in self.hidden_ids():self.show_hidden.setChecked(True)
            self.filter_models()
            for i in range(self.model.count()):
                if self.model.itemData(i)['id']==selected[0]:self.model.setCurrentIndex(i);break

    def hidden_ids(self):
        return alpha_ui.hidden_models(self.cfg,self.provider)
    def set_hidden_ids(self,ids):
        alpha_ui.save_hidden(self,self.provider,ids);self.filter_models()
    def hide_selected_model(self):
        m=self.model.currentData()
        if not m:return
        ids=self.hidden_ids();mid=m['id']
        if mid in ids:ids.remove(mid)
        else:ids.add(mid)
        self.set_hidden_ids(ids)
    def manage_models(self):
        d=QDialog(self);d.setWindowTitle('JUSTJAY / Manage models');d.resize(900,650)
        layout=QVBoxLayout(d);search=QLineEdit();search.setPlaceholderText('Search model names or IDs…');layout.addWidget(search)
        mode=QComboBox();mode.addItems(['All models','Visible models','Hidden models']);layout.addWidget(mode)
        listing=QListWidget();listing.setSelectionMode(QAbstractItemView.ExtendedSelection);layout.addWidget(listing,1)
        count=QLabel();layout.addWidget(count);buttons=QHBoxLayout();layout.addLayout(buttons)
        def refresh(*args):
            ids=self.hidden_ids();listing.clear();catalog={m['id']:model_name(m) for m in self.models}
            for mid,name in sorted(catalog.items()):
                hidden=mid in ids
                if mode.currentIndex()==1 and hidden or mode.currentIndex()==2 and not hidden:continue
                if not all(t in (mid+' '+name).lower() for t in search.text().lower().split()):continue
                item=QListWidgetItem(('[Hidden] ' if hidden else '')+name+' — '+mid);item.setData(Qt.UserRole,mid);listing.addItem(item)
            count.setText(f'{listing.count()} matching • {len(ids.intersection(catalog))} hidden for this provider')
        def change(hide):
            selected={i.data(Qt.UserRole) for i in listing.selectedItems()};ids=self.hidden_ids();self.set_hidden_ids(ids|selected if hide else ids-selected);refresh()
        def restore_all():
            if QMessageBox.question(d,'Restore all','Restore all hidden models for this provider?')==QMessageBox.Yes:
                self.set_hidden_ids(self.hidden_ids().difference(m['id'] for m in self.models))
                refresh()
        for label,fn in [('Select all',listing.selectAll),('Hide selected',lambda:change(True)),('Restore selected',lambda:change(False)),('Restore all',restore_all),('Close',d.accept)]:
            b=QPushButton(label);b.clicked.connect(fn);buttons.addWidget(b)
        search.textChanged.connect(refresh);mode.currentIndexChanged.connect(refresh);refresh();d.exec()
    def favorite(self):
        m=self.model.currentData()
        if not m:return
        f=self.cfg.setdefault('favorites',[]);mid=m['id']
        if mid in f:f.remove(mid)
        else:f.append(mid)
        save(self.cfg);self.star.setText('★' if mid in f else '☆')
        if self.sort.currentText()=='Favorites':self.filter_models()
    def filter_models(self,*args):
        if self.provider=='dreamina':return self.dm_filter()
        if self.provider=="kinovi":return self.kinovi_filter()
        if self.provider=="vivix":return
        old=self.model.currentData();mid=old['id'] if old else self.cfg.get('model','');k=self.kind.currentText();mode=self.mode.currentText();query=self.search.text().lower().strip();sort=self.sort.currentText();fav=self.cfg.get('favorites',[]);recent=self.cfg.get('recent',[])
        rows=[m for m in self.models if (self.show_hidden.isChecked() or m['id'] not in self.hidden_ids()) and (k=='All' or model_type(m)==k) and (mode=='All modes' or model_mode(m)==mode) and audio_match({**m,**self.model_cache.get(m['id'],{})},self.audio_filter.currentText()) and all(t in (m['id']+' '+model_name(m)).lower() for t in query.split())]
        if sort=='Favorites':rows=[m for m in rows if m['id'] in fav]
        if sort=='Recent':rows=[m for m in rows if m['id'] in recent]
        rows.sort(key=lambda m: (rate(m)[1],rate(m)[0] if rate(m)[0] is not None else float('inf'),m['id']) if sort=='Price (by unit)' else (recent.index(m['id']),) if sort=='Recent' else (m['id'],))
        self.model_count.setText(f'Showing {len(rows)} of {len(self.models)} models • {sum(m["id"] in self.hidden_ids() for m in self.models)} hidden')
        self.model.blockSignals(True);self.model.clear();ix=-1
        for m in rows:
            v,u=rate(m);label=('[Hidden] ' if m['id'] in self.hidden_ids() else '')+model_name(m)+(f'  |  ${v:g}/{u}' if v is not None else '')
            self.model.addItem(label,m);self.model.setItemData(self.model.count()-1,m['id'],Qt.ToolTipRole)
            if m['id']==mid:ix=self.model.count()-1
        self.model.setCurrentIndex(ix);self.model.blockSignals(False)
        self.hide_model_button.setText('Restore selected model' if ix>=0 and mid in self.hidden_ids() else 'Hide selected model');self.hide_model_button.setEnabled(ix>=0)
        if ix<0:
            self.remember_creative_settings()
            self.current=None;self.schema={};self.invalidate();self.info.setText(f'{len(rows)} matching models — select a model' if rows else 'No matching models. Audio generation is not enabled in this release.' if k=='Audio' else 'No matching models');self.star.setText('☆')
            self.form.clear()
            self.fields={}
        elif not self.current or self.current['id']!=mid:self.detail()
    def detail(self,*args):
        if self.provider=='dreamina':return self.dm_detail()
        if self.provider=="kinovi":return self.kinovi_detail()
        if self.provider=="vivix":return self.vivix_detail()
        m=self.model.currentData();self.invalidate()
        self.hide_model_button.setEnabled(bool(m));self.hide_model_button.setText('Restore selected model' if m and m['id'] in self.hidden_ids() else 'Hide selected model')
        if not m:return
        self.remember_creative_settings()
        self.schema={};self.current=m;self.fields={};
        self.form.clear()
        self.info.setToolTip('');self.info.setText('Loading model settings…')
        store=self.catalogs['mart'];stamp=store.stamp
        mid=m['id'];a=API(self.key);self.star.setText('★' if mid in self.cfg.get('favorites',[]) else '☆')
        def done(d):
            if self.provider!='mart' or not self.current or self.current['id']!=mid or self.key!=a.key or store.stamp!=stamp:return
            if mid not in self.model_cache:store.save_detail(mid,d,stamp)
            self.invalidate();self.schema=schema_of(d);self.current={**m,**d};self.model_cache[mid]=d
            row=self.model.currentData() or m
            if 'pricing' in row:self.current['pricing']=row['pricing']
            self.picker_sync()
            self.info.setToolTip(pricing_text(self.current))
            self.show_input_limits()
            self.form.clear()
            self.fields={}
            size_pair=mart_size_pair(self.schema)
            for k,p in sorted(self.schema.get('properties',{}).items(), key=lambda item: {'aspect_ratio':0,'duration_seconds':1,'duration':1,'resolution':2}.get(item[0],3 if item[0] in audio_fields(self.current) else 4)):
                if k in ('model','prompt','image','image_url','end_image_url','video_url','audio_url') or k.startswith(('input_','reference_')) or k.endswith('_urls') or 'const' in p:continue
                if is_duration(k):
                    choices,complete=duration_spec(p,field=duration_metadata(d,k))
                    w=self.duration_widget(k,p,choices,complete,p.get('default'),k in self.schema.get('required',[]))
                    self.fields[k]=w;self.form.addRow('Duration',w);continue
                if p.get('type') not in ('boolean','integer','number','string','array','object') and 'enum' not in p:continue
                if 'enum' in p:
                    w=QComboBox()
                    for v in p['enum']:w.addItem(str(v),v)
                    default=p.get('default',12 if k in ('duration_seconds','duration') else None);initial=self.creative_initial(mid,k,[v for v in p['enum'] if valid_value(p,v)] if creative_kind(k) else p['enum'],default);i=w.findData(initial)
                    if i>=0:w.setCurrentIndex(i)
                    w.currentIndexChanged.connect(self.invalidate)
                elif p.get('type')=='boolean':
                    is_audio=k in audio_fields(self.current)
                    w=QComboBox();w.setObjectName('booleanSetting');w.setMinimumHeight(38)
                    if is_audio and k not in self.schema.get('required',[]):w.addItem('Auto',None)
                    w.addItem('Off' if is_audio else 'OFF — Disabled',False)
                    w.addItem('On' if is_audio else 'ON — Enabled',True)
                    initial=self.cfg.get('audio_preferences',{}).get(mid,{}).get(k,self.creative_initial(mid,k,[v for v in (False,True) if valid_value(p,v)],p.get('default',None if k not in self.schema.get('required',[]) else False))) if is_audio else p.get('default',False)
                    w.setCurrentIndex(max(0,w.findData(initial)))
                    def style_boolean(index,widget=w):
                        widget.setStyleSheet('QComboBox { background:#302941; color:#d8c4ff; border:1px solid #8d79d6; font-weight:bold; }' if widget.currentData() is None else 'QComboBox { background:#203c35; color:#b8f5d0; border:1px solid #579d80; font-weight:bold; }' if widget.currentData() is True else 'QComboBox { background:#392c32; color:#ffb8b8; border:1px solid #a16b77; font-weight:bold; }')
                    style_boolean(w.currentIndex());w.currentIndexChanged.connect(style_boolean)
                    w.currentIndexChanged.connect(self.invalidate)
                    if is_audio:w.currentIndexChanged.connect(lambda index,k=k,mid=mid,widget=w:self.remember_audio(mid,k,widget.currentData()))
                elif p.get('type')=='integer':w=QSpinBox();w.setRange(int(p.get('minimum',0)),int(min(p.get('maximum',2147483647),2147483647)));w.setValue(int(p.get('default',12 if 'duration' in k else w.minimum())));w.valueChanged.connect(self.invalidate)
                elif p.get('type')=='number':w=QDoubleSpinBox();w.setDecimals(6);w.setRange(float(p.get('minimum',-1e9)),float(p.get('maximum',1e9)));w.setValue(float(p.get('default',0)));w.valueChanged.connect(self.invalidate)
                elif p.get('type') in ('array','object'):w=QLineEdit(json.dumps(p['default']) if 'default' in p else '');w.setProperty('jsonParameter',True);w.setPlaceholderText('JSON '+p['type']+' (optional if blank)');w.textChanged.connect(self.invalidate)
                else:w=QLineEdit(str(p.get('default','')));w.textChanged.connect(self.invalidate)
                if isinstance(w,QComboBox):
                    w.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon);w.setMinimumContentsLength(0);w.setFixedWidth(90 if w.objectName()=='booleanSetting' and k in audio_fields(self.current) else 280 if w.objectName()=='booleanSetting' else 110 if k in ('aspect_ratio','duration_seconds','duration','resolution') else 130)
                    for idx in range(w.count()):
                        tip={None:'Use provider default',False:'Request silent video',True:'Request generated soundtrack'}.get(w.itemData(idx),w.itemText(idx)) if w.objectName()=='booleanSetting' and k in audio_fields(self.current) else w.itemText(idx)
                        w.setItemData(idx,tip,Qt.ToolTipRole)
                elif isinstance(w,(QSpinBox,QDoubleSpinBox)):w.setMaximumWidth(180)
                elif isinstance(w,QLineEdit) and not w.property('jsonParameter'):w.setMaximumWidth(360)
                w.setToolTip(('Auto: provider default; On: request soundtrack; Off: request silent video. '+p.get('description','')) if k in audio_fields(self.current) and w.objectName()=='booleanSetting' else p.get('description',''))
                self.fields[k]=w
                if k not in size_pair:self.form.addRow('Duration' if k=='duration_seconds' else k.replace('_',' ').title(),w)
            if size_pair:self.add_mart_size(size_pair)
            if self.pending_restore and self.pending_restore.get('model')==mid:
                restore=self.pending_restore;self.pending_restore=None;self.restore_values(restore.get('settings',{}))
            self.cfg['model']=mid;self.cfg['recent']=[mid]+[x for x in self.cfg.get('recent',[]) if x!=mid][:19];save(self.cfg)
        if mid in self.model_cache:done(self.model_cache[mid])
        else:self.task(lambda s:a.call('GET','/v1/models/'+quote(mid,safe='/'),headers={'Cache-Control':'no-cache'}),done)
    def remember_audio(self,mid,k,on):
        self.cfg.setdefault('audio_preferences',{}).setdefault(mid,{})[k]=on;save(self.cfg)
    def model_info(self):
        if self.provider=='dreamina':return QMessageBox.information(self,'Dreamina Direct',self.info.text()+'\n'+self.info.toolTip())
        if self.provider=="kinovi":return self.kinovi_info()
        if self.provider=="vivix":return QMessageBox.information(self,"Vivix model",str(self.current)+"\n5–15 seconds; 8 images / 4 videos / 4 audio or keyframes; direct billing.")
        if not self.current or not self.schema:return self.note('Select a model and wait for its schema.')
        d=QDialog(self);d.setWindowTitle('Model information');d.resize(850,650);l=QVBoxLayout(d);tabs=QTabWidget();l.addWidget(tabs)
        for title,content in [('Capabilities',pricing_text(self.current)+'\n\n'+json.dumps(self.current.get('media_options',{}),indent=2)),('Raw schema',json.dumps(self.current,indent=2)),('Current settings',json.dumps(self.values(),indent=2)),('API Request',json.dumps(self.last_request or {'note':'No submission yet; current settings are not a submitted request.'},indent=2))]:
            e=QPlainTextEdit(content);e.setReadOnly(True);tabs.addTab(e,title)
        price=QPlainTextEdit();price.setReadOnly(True);v,u=rate(self.current);duration=self.values().get('duration_seconds',12);lines=['Catalog estimates — validate before generating','Resolution | USD / unit | Estimated total'];
        for rr in (self.current.get('pricing') or {}).get('resolutions',[]):
            rv,ru=resolution_rate(self.current,rr.get('resolution'));lines.append(f"{rr.get('resolution')} | {rv} / {ru} | {rv*duration:.6f} USD" if rv is not None and ru in ('second','seconds') and isinstance(duration,(int,float)) else str(rr))
        price.setPlainText('\n'.join(lines));tabs.addTab(price,'Pricing');row=QHBoxLayout();l.addLayout(row);b=QPushButton('Copy current tab');b.clicked.connect(lambda:QApplication.clipboard().setText(tabs.currentWidget().toPlainText()));row.addWidget(b)
        b=QPushButton('Compare AUTO / ON / OFF quotes');b.setEnabled(bool(audio_fields(self.current) and self.quoted));b.setToolTip('Get a live quote first. No paid generation.');b.clicked.connect(lambda:(d.accept(),self.compare_audio()));row.addWidget(b);d.exec()
    def compare_audio(self):
        if not self.quoted or not self.current:return self.note('Get a live quote first.')
        fields=audio_fields(self.current)
        if not fields:return self.note('No documented audio toggle.')
        payload=dict(self.quoted[0]);ep=self.endpoint();a=API(self.key);budget=self.budget_value()
        def work(status):
            rows=[]
            for on in (None,True,False):
                body={k:v for k,v in payload.items() if k not in fields}
                if on is not None:body.update({k:on for k in fields})
                try:rows.append((on,a.call('POST',ep,json={**body,'validate':True,'max_cost':budget})))
                except Exception as exc:rows.append((on,{'error':str(exc)}))
            return rows
        def done(rows):
            text='\n'.join(f"Sound {'AUTO' if on is None else 'ON' if on else 'OFF'}: "+(str(redact(q['error'])) if 'error' in q else f"${q.get('cost_usd')} (valid: {q.get('valid')}, within limit: {q.get('within_max_cost')})") for on,q in rows);self.note(text);QMessageBox.information(self,'Audio pricing — validation only',text)
        self.task(work,done)
    def add_mart_size(self,pair):
        # Keep native widgets and original types, but expose only one value.
        group=QWidget()
        layout=QHBoxLayout(group)
        layout.setContentsMargins(0,0,0,0)
        mode=QComboBox()
        mode.setObjectName('martSizeMode')
        stack=QStackedWidget()
        layout.addWidget(mode)
        layout.addWidget(stack)
        props=self.schema['properties']
        for key,label in zip(pair,('Multiplier','Resolution')):
            mode.addItem(label,key)
            field=self.fields[key]
            field.size_mode=mode
            stack.addWidget(field)
            if key=='upscale_factor':
                if isinstance(field,QComboBox):
                    for i in range(field.count()):
                        text=field.itemText(i)
                        if re.fullmatch(r'\d+(?:\.\d+)?',text):field.setItemText(i,text+'×')
                elif isinstance(field,(QSpinBox,QDoubleSpinBox)):field.setSuffix('×')
        mode.currentIndexChanged.connect(stack.setCurrentIndex)
        saved=self.creative_session.get(('mart',self.current['id']),{})
        required=[k for k in pair if k in self.schema.get('required',[])]
        default=next((k for k in pair if props[k].get('default') is not None),pair[0])
        initial=next((k for k in pair if k in saved),default)
        mode.setCurrentIndex(mode.findData(required[0] if required else initial))
        mode.setEnabled(not required)
        mode.currentIndexChanged.connect(self.invalidate)
        self.form.addRow('Output size',group)

    def values(self):
        out={}
        for k,w in self.fields.items():
            if hasattr(w,'size_mode') and w.size_mode.currentData()!=k:continue
            v=self.duration_widget_value(w) if w.property('durationControl') else w.currentData() if isinstance(w,QComboBox) else w.isChecked() if isinstance(w,QCheckBox) else w.value() if isinstance(w,(QSpinBox,QDoubleSpinBox)) else w.text()
            if w.property('durationControl') and v is None:continue
            if v!='':
                if w.property('jsonParameter'):
                    try:v=json.loads(v)
                    except ValueError:pass # schema validation rejects malformed JSON before submission
                out[k]=v
        return out
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls():e.acceptProposedAction()
    def dropEvent(self,e):
        paths=[Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        if len(paths)==1:self.creation_actions(paths[0],ordinary_reference=True)
        elif paths:self.add([str(p) for p in paths if p.suffix.lower()!='.json'])
        e.acceptProposedAction()
    def open_creation(self):
        f,_=QFileDialog.getOpenFileName(self,'Open creation',str(self.output()),MEDIA_FILTER)
        if not f:return
        path=Path(f)
        if path.suffix.lower()=='.json':
            QMessageBox.information(self,'Open creation','To open a JSON file, choose Project → Load Project.')
            return
        self.creation_actions(path)
    def creation_actions(self,p,ordinary_reference=False,manifest=None,sequence=None):
        if p.suffix.lower()=='.json':return self.restore_project(p)
        if not p.is_file():return self.note('Media file missing: '+str(p))
        manifest=manifest or find_manifest(p,self.output())
        if ordinary_reference and not manifest:return self.add([str(p)])
        dlg=QDialog(self);dlg.setWindowTitle('Open creation');layout=QVBoxLayout(dlg)
        label=QLabel(p.name);label.setWordWrap(True);layout.addWidget(label)
        layout.addWidget(QLabel('Associated generation found' if manifest else 'No unique associated generation JSON found'))
        def action(fn):
            dlg.accept();fn()
        def save_asset():
            try:
                item=self.library.add(p,media_kind(p));self.note('Saved to library: '+item['name'])
            except Exception as e:self.note(e)
        for name,fn in [('Restore original generation',lambda:self.restore_project(manifest)),('Use as reference',lambda:self.add([str(p)])),('Preview media',lambda:self.show_media(p,sequence=sequence)),('Save to media library',save_asset)]:
            b=QPushButton(name);layout.addWidget(b);b.setEnabled(bool(manifest) or name!='Restore original generation');b.clicked.connect(lambda checked=False,fn=fn:action(fn))
        b=QPushButton('Cancel');layout.addWidget(b);b.clicked.connect(dlg.reject);dlg.exec()

    def project_data(self):
        return {'cameos':self.cameos.state(),'provider':self.provider,'format':'justjay-project-v1','creation_name':self.creation_name.text(),'model':self.current['id'] if self.current else None,'prompt':self.prompt.toPlainText(),'settings':self.values(),'budget':self.budget_value(),'references':[{'kind':k,'role':r,'path':str(p),'library_id':next((a['id'] for a in self.library.items if self.library.path(a)==p),None)} for k,r,p in self.refs]}
    def save_project(self):
        folder=ROOT/'Projects';folder.mkdir(exist_ok=True)
        f,_=QFileDialog.getSaveFileName(self,'Save Project',str(folder/'project.json'),'JSON (*.json)')
        if f:
            try:write_json(f,self.project_data());self.note('Saved project: '+f)
            except Exception as e:self.note(e)
    def load_project(self):
        folder=ROOT/'Projects';folder.mkdir(exist_ok=True)
        f,_=QFileDialog.getOpenFileName(self,'Load Project or Generation Manifest',str(folder),'JSON (*.json)')
        if f:self.restore_project(Path(f))
    def restore_values(self,values):
        skipped=[]
        pair=mart_size_pair(self.schema) if self.provider=='mart' else ()
        selected=[k for k in pair if values.get(k) not in (None,'')]
        if selected and hasattr(self.fields.get(selected[0]),'size_mode'):
            mode=self.fields[selected[0]].size_mode
            if mode.isEnabled():mode.setCurrentIndex(mode.findData(selected[0]))
            if len(selected)>1:self.note('Saved project contained both sizes. Review Output size before validating.')

        for k in audio_fields(self.current or {}):
            if k not in values and k in self.fields:
                w=self.fields[k];i=w.findData(None)
                if i>=0:w.setCurrentIndex(i)
        for k,v in values.items():
            w=self.fields.get(k)
            if w is not None and w.property('durationControl'):
                if not self.restore_duration(k,w,v):skipped.append(k)
            elif isinstance(w,QComboBox):
                i=w.findData(v)
                if i>=0:w.setCurrentIndex(i)
                else:skipped.append(k)
            elif isinstance(w,QCheckBox) and isinstance(v,bool):w.setChecked(v)
            elif isinstance(w,QSpinBox) and isinstance(v,int) and w.minimum()<=v<=w.maximum():w.setValue(v)
            elif isinstance(w,QDoubleSpinBox) and isinstance(v,(int,float)):w.setValue(v)
            elif isinstance(w,QLineEdit):w.setText(json.dumps(v) if w.property('jsonParameter') else str(v))
            else:skipped.append(k)
        if skipped:self.note('Settings unavailable or changed: '+', '.join(skipped))
        self.invalidate()
    def restore_project(self,path):
        try:
            raw=read_json(path);d=raw.get('project',raw)
            if 'request' in raw and 'project' not in raw:
                req=raw['request'];d={'model':req.get('model'),'prompt':req.get('prompt',''),'budget':req.get('max_cost'),'settings':{k:v for k,v in req.items() if k in ('duration_seconds','duration','resolution','aspect_ratio','audio','generate_audio','size','seed','negative_prompt','n')},'references':raw.get('references',[])}
            if not isinstance(d.get('prompt'),str):raise ValueError('Not a recognized project or manifest')
            refs=[];missing=[]
            for entry in d.get('references',[]):
                e={'path':entry} if isinstance(entry,str) else entry
                p=self.library.resolve(e)
                k=e.get('kind') or media_kind(p)
                if not p.is_file():
                    missing.append(str(p))
                refs.append((k,e.get('role','Reference'),p))
            if QMessageBox.question(self,'Restore project','Replace current prompt, references and settings? No generation will be submitted.')!=QMessageBox.Yes:return
            archived=[]
            for k,r,p in refs:
                if p.is_file():
                    try:p=self.library.path(self.library.add(p,k))
                    except Exception as exc:self.note('Archive warning: '+str(exc))
                archived.append((k,r,p))
            refs=archived
            self.end_takes()
            self.creation_name.setText(d.get('creation_name',raw.get('creation_name','')))
            self.cameos.busy=True
            try:
                self.refs=refs
                self.cameos.restore(d.get('cameos'),refs)
                self.render_refs();self.prompt.setPlainText(d['prompt'])
            finally:self.cameos.busy=False
            self.cameos.sync();self.invalidate()
            mid=d.get('model');self.pending_restore=None
            provider='dreamina' if d.get('provider')=='dreamina' else 'kinovi' if d.get('provider')=='kinovi' else 'vivix' if d.get('provider')=='vivix' or mid in VIVIX_MODELS else 'mart'
            if provider!=self.provider:self.provider_select.setCurrentIndex({'mart':0,'vivix':1,'kinovi':2,'dreamina':3}[provider])
            if provider=='dreamina':
                self.dm_restore=d
                self.dm_filter()
                return
            if provider=='kinovi':
                self.pending_restore=d;self.kind.setCurrentIndex(0);self.sort.setCurrentIndex(0);self.search.clear();self.show_hidden.setChecked(True);self.kinovi_filter()
                if self.current and self.current['id']==mid and self.schema:self.restore_values(d.get('settings',{}));self.pending_restore=None
                return
            if provider=='vivix':
                if mid in VIVIX_MODELS:self.model.setCurrentIndex(list(VIVIX_MODELS).index(mid));self.restore_values(d.get('settings',{}))
                return
            if mid and any(m['id']==mid for m in self.models):
                self.pending_restore=d
                for w in (self.kind,self.mode,self.sort,self.search,self.audio_filter):w.blockSignals(True)
                self.audio_filter.setCurrentIndex(0);self.kind.setCurrentIndex(0);self.mode.setCurrentIndex(0);self.sort.setCurrentIndex(0);self.search.clear()
                for w in (self.kind,self.mode,self.sort,self.search,self.audio_filter):w.blockSignals(False)
                if mid in self.hidden_ids():self.show_hidden.setChecked(True)
                self.filter_models();i=next((i for i in range(self.model.count()) if self.model.itemData(i)['id']==mid),-1)
                if i>=0:
                    if self.model.currentIndex()==i:self.detail()
                    else:self.model.setCurrentIndex(i)
            else:
                self.note('Saved model unavailable; select a compatible model manually.')
                self.model.setCurrentIndex(-1);self.current=None;self.schema={};self.invalidate()
            if missing:self.note('Missing references preserved. Select a red row and click Relink: '+', '.join(missing))
            self.note('Project restored. Validate current pricing before generating. Existing spending limit retained.')
            if 'project' not in raw and 'request' in raw:self.note('Legacy manifest: reference roles may not have been saved; review them.')
        except Exception as e:QMessageBox.warning(self,'Cannot restore',str(e))
    def add_from_library(self):
        self.library_dialog()
    story_media_kind=staticmethod(media_kind)
    def library_dialog(self, replacement_index=None,story_add=None):
        # Qt clicked(bool) must never be treated as a reference index.
        if isinstance(replacement_index, bool):replacement_index=None
        replacing=replacement_index is not None
        required_kind=self.refs[replacement_index][0] if replacing else None
        d=QDialog(QApplication.activeModalWidget() if story_add else self);d.setWindowTitle('JUSTJAY / RELINK '+required_kind if replacing else 'JUSTJAY / MEDIA LIBRARY');d.resize(min(1360,self.screen().availableGeometry().width()-50),min(820,self.screen().availableGeometry().height()-70));l=QVBoxLayout(d)
        l.setContentsMargins(16,14,16,14)
        header=QHBoxLayout()
        l.addLayout(header)
        header.addWidget(alpha_ui.label('Relink reference' if replacing else 'Add Story References' if story_add else 'Media Library','title'))
        search=QLineEdit();search.setPlaceholderText('Search name, description or category');header.addWidget(search,1)
        if not replacing:
            profiles=QPushButton('Cameos')
            profiles.clicked.connect(lambda:self.cameos.manage(d))
            header.addWidget(profiles)
            add_profile=QPushButton('New Cameo from selection')
            add_profile.clicked.connect(lambda:self.cameos.edit(d,selected=selected()))
            header.addWidget(add_profile)
        defaults=['Uncategorized','Characters','Locations','Vehicles','Props','Voices','Generated Media','Other']
        def categories():return sorted(set(defaults+self.cfg.get('asset_categories',[])+[a.get('category','Uncategorized') for a in self.library.items]),key=str.casefold)
        controls=QHBoxLayout();l.addLayout(controls)
        body=QHBoxLayout();l.addLayout(body,1)
        side=QVBoxLayout();body.addLayout(side);side.addWidget(QLabel('CATEGORIES'))
        filters=QListWidget();filters.setObjectName("categories");filters.setMinimumWidth(165);filters.setMaximumWidth(225);side.addWidget(filters,1)
        manage=QPushButton('New category');side.addWidget(manage)
        rename=QPushButton('Rename category');side.addWidget(rename)
        delete=QPushButton('Remove category');side.addWidget(delete)
        right=QVBoxLayout();body.addLayout(right,1)
        kinds=QComboBox();kinds.addItems(['All media','Image','Video','Audio']);controls.addWidget(kinds);controls.addStretch()
        grid=QListWidget();grid.setObjectName("mediaGrid");grid.setMouseTracking(True);grid.setViewMode(QListView.IconMode);grid.setResizeMode(QListView.Adjust);grid.setIconSize(QSize(180,140));grid.setSelectionMode(QAbstractItemView.SingleSelection if replacing else QAbstractItemView.ExtendedSelection);right.addWidget(grid,1)
        def current_filter():return filters.currentItem().data(Qt.UserRole) if filters.currentItem() else ('all','')
        def rebuild_categories():
            old=current_filter();filters.blockSignals(True);filters.clear()
            visible=[a for a in self.library.items if not a.get('hidden') and not a.get('trashed')]
            rows=[('all','All',len(visible)),('recent','Recently Added',None),('favorite','Favorites',sum(bool(a.get('favorite')) for a in visible)),('hidden','Hidden resources',sum(bool(a.get('hidden')) and not a.get('trashed') for a in self.library.items)),('trash','Trash',sum(bool(a.get('trashed')) for a in self.library.items))]+[('category',c,sum(a.get('category')==c for a in visible)) for c in categories()]
            for mode,c,n in rows:
                item=QListWidgetItem(c if n is None else f'{c} ({n})');item.setData(Qt.UserRole,(mode,c));filters.addItem(item)
                if (mode,c)==old:item.setSelected(True);filters.setCurrentItem(item)
            if not filters.currentItem():filters.setCurrentRow(0)
            filters.blockSignals(False)
        def remember_category(c):
            if c not in categories():self.cfg.setdefault('asset_categories',[]).append(c);save(self.cfg)
        def category_action(action):
            mode,old=current_filter()
            if action!='new' and (mode!='category' or old=='Uncategorized'):return
            if action=='remove':
                if QMessageBox.question(d,'Remove category',f'Move assets in {old} to Uncategorized? No files will be deleted.')!=QMessageBox.Yes:return
                new='Uncategorized'
            else:
                new,ok=QInputDialog.getText(d,'Category','Category name',text=old if action=='rename' else '')
                new=new.strip()
                if not ok or not new:return
                remember_category(new)
            if action!='new' and old!=new:
                for a in self.library.items:
                    if a.get('category')==old:a['category']=new
                if old in defaults:defaults.remove(old)
                self.cfg['asset_categories']=[c for c in self.cfg.get('asset_categories',[]) if c!=old]
                self.cfg.setdefault('removed_asset_categories',[]).append(old);self.library.save();save(self.cfg)
            refresh()
        defaults[:]=[c for c in defaults if c not in self.cfg.get('removed_asset_categories',[])]
        manage.clicked.connect(lambda:category_action('new'));rename.clicked.connect(lambda:category_action('rename'));delete.clicked.connect(lambda:category_action('remove'))
        rebuild_categories()
        thumbs=VideoThumbnails(self.library.root/'Thumbnails',d)
        audio_thumbs=AudioThumbnails(thumbs,d)
        # Explicit geometry avoids Qt's cached/default item size clipping thumbnails.
        grid.setWordWrap(False);grid.setUniformItemSizes(True);grid.setSpacing(6)
        grid.setMovement(QListView.Static)
        grid.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        class LibraryTileDelegate(QStyledItemDelegate):
            def sizeHint(self, option, index):
                icon=grid.iconSize(); line=option.fontMetrics.lineSpacing()
                if grid.viewMode()==QListView.IconMode:
                    return QSize(icon.width()+24, icon.height()+2*line+28)
                return QSize(icon.width()+200, max(icon.height(),2*line)+20)
            def paint(self, painter, option, index):
                from PySide6.QtCore import QRect
                from PySide6.QtGui import QPalette
                painter.save()
                try:
                    r=option.rect.adjusted(3,3,-3,-3)
                    if r.width()<=0 or r.height()<=0:return
                    painter.setClipRect(option.rect)
                    selected=bool(option.state & QStyle.State_Selected)
                    role=QPalette.Highlight if selected else QPalette.Base
                    painter.setRenderHint(QPainter.Antialiasing)
                    painter.setBrush(QColor('#2a2147' if selected else '#1a1d2c'))
                    painter.setPen(QColor('#ae87ff' if selected else '#7962ad' if option.state & QStyle.State_MouseOver else '#34374c'))
                    painter.drawRoundedRect(r,10,10)
                    painter.setPen(option.palette.color(QPalette.HighlightedText if selected else QPalette.Text))
                    painter.setFont(option.font)
                    metrics=option.fontMetrics; line=metrics.lineSpacing()
                    icon=index.data(Qt.DecorationRole)
                    if not icon and option.rect.intersects(grid.viewport().rect()):
                        request_tile(index.row())
                    text=str(index.data(Qt.DisplayRole) or '').split('\n',1)
                    name=text[0]; kind=text[1] if len(text)>1 else ''
                    size=grid.iconSize()
                    if grid.viewMode()==QListView.IconMode:
                        w=min(size.width(),max(1,r.width()-12)); h=min(size.height(),max(1,r.height()-2*line-12))
                        image=QRect(r.center().x()-w//2,r.top()+4,w,h)
                        label=QRect(r.left()+6,image.bottom()+4,max(1,r.width()-12),line)
                        align=Qt.AlignHCenter|Qt.AlignVCenter
                    else:
                        w=min(size.width(),max(1,r.width()//2)); h=min(size.height(),max(1,r.height()-8))
                        image=QRect(r.left()+4,r.center().y()-h//2,w,h)
                        label=QRect(image.right()+10,r.center().y()-line,max(1,r.right()-image.right()-14),line)
                        align=Qt.AlignLeft|Qt.AlignVCenter
                    if isinstance(icon,QIcon) and not icon.isNull():
                        icon.paint(painter,image,Qt.AlignCenter,QIcon.Normal,QIcon.Off)
                    painter.drawText(label,align,metrics.elidedText(name,Qt.ElideRight,label.width()))
                    label.translate(0,line);painter.setPen(QColor("#b0a7d3"))
                    painter.drawText(label,align,metrics.elidedText(kind,Qt.ElideRight,label.width()))
                finally:
                    painter.restore()
        grid.setItemDelegate(LibraryTileDelegate(grid))
        def video_icon(item,p):
            cached=thumbs.cached(p)
            if not cached:
                item.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay));thumbs.request(p);return
            path,ms=cached; pix=QPixmap(str(path)).scaled(grid.iconSize(),Qt.KeepAspectRatio,Qt.SmoothTransformation)
            if pix.isNull():return item.setIcon(fallback)
            painter=QPainter(pix);painter.fillRect(0,max(0,pix.height()-24),pix.width(),24,QColor(0,0,0,190));painter.setPen(QColor('white'));painter.drawText(5,pix.height()-7,f'▶  {ms//60000}:{ms//1000%60:02d}');painter.end();item.setIcon(QIcon(pix))
        # Workers only handle files and QImages. Apply results on the GUI thread.
        workers=ThreadPoolExecutor(max_workers=3)
        pending={}
        loading={}
        rows=[]
        by_path={}
        tick=QTimer(d)
        tick.setInterval(12)
        fallback=self.style().standardIcon(QStyle.SP_FileIcon)
        def request_tile(row):
            if row not in loading and row not in pending:
                pending[row]=None
                if not tick.isActive():tick.start()
        def read_tile(path,size):
            reader=QImageReader(str(path))
            reader.setAutoTransform(True)
            original=reader.size()
            if original.isValid():
                original.scale(size,Qt.KeepAspectRatio)
                reader.setScaledSize(original)
            return reader.read()
        def thumb_ready(path):
            for row in by_path.get(str(path),()):
                kind,p=rows[row]
                item=grid.item(row)
                if kind=='Audio':item.setIcon(QIcon(audio_thumbs.tile(p)))
                elif kind=='Video':video_icon(item,p)
        def pump():
            nonlocal totals,sizing
            if sizing is not None and sizing.done():
                totals=sizing.result()
                sizing=None
                storage_update()
            for row,future in list(loading.items()):
                if future.done():
                    del loading[row]
                    img=future.result()
                    grid.item(row).setIcon(fallback if img.isNull() else QIcon(QPixmap.fromImage(img)))
            for row in list(pending)[:8]:
                if len(loading)>=2:break
                del pending[row]
                item=grid.item(row)
                if not grid.visualItemRect(item).intersects(grid.viewport().rect()):continue
                kind,path=rows[row]
                if kind=='Image':loading[row]=workers.submit(read_tile,path,grid.iconSize())
                elif kind=='Video':video_icon(item,path)
                elif kind=='Audio':item.setIcon(QIcon(audio_thumbs.tile(path)))
                else:item.setIcon(fallback)
            if not pending and not loading and sizing is None:tick.stop()
        tick.timeout.connect(pump)
        audio_thumbs.ready.connect(thumbs.ready.emit)
        thumbs.ready.connect(thumb_ready)
        def refresh():
            # Discard stale row numbers on search, filter or layout changes.
            pending.clear()
            for future in loading.values():future.cancel()
            loading.clear()
            rows.clear()
            by_path.clear()
            rebuild_categories();grid.clear();q=search.text().lower();mode,cat=current_filter()
            for a in sorted(self.library.items,key=lambda a:a.get('created',''),reverse=True):
                if bool(a.get('trashed'))!=(mode=='trash'):continue
                if mode!='trash' and bool(a.get('hidden'))!=(mode=='hidden'):continue
                if replacing and a.get('trashed'):continue
                if replacing and (a['kind']!=required_kind or not self.library.path(a).is_file()):continue
                if kinds.currentIndex() and a['kind']!=kinds.currentText():continue
                if mode=='recent':
                    try:
                        if time.time()-__import__('datetime').datetime.fromisoformat(a['created']).timestamp()>7*86400:continue
                    except (ValueError,KeyError):continue
                if mode=='favorite' and not a['favorite']:continue
                if mode=='category' and cat!=a['category']:continue
                if q not in (a['name']+' '+a['description']+' '+a['category']).lower():continue
                item=QListWidgetItem(('★ ' if a['favorite'] else '')+(a['name'] if len(a['name'])<=30 else a['name'][:27]+'…')+'\n'+a['kind']);item.setData(Qt.UserRole,a['id']);item.setToolTip(a['name']+'\n'+(a['description'] or a['original']));p=self.library.path(a)
                if a['kind'] in ('Audio','Video'):by_path.setdefault(str(p),[]).append(len(rows))
                rows.append((a['kind'],p))
                grid.addItem(item)
            update_totals()
        def selected():
            ids={i.data(Qt.UserRole) for i in grid.selectedItems()}
            return [a for a in self.library.items if a['id'] in ids] if ids else []
        def use():
            items=selected()
            if any(a.get('trashed') for a in items):return QMessageBox.information(d,'Trash','Restore assets before using them as references.')
            if replacing:
                if len(items)==1 and self.replace_reference(replacement_index,self.library.path(items[0])):d.accept()
            elif items and story_add:
                story_add(items)
                d.accept()
            elif items:self.add([str(self.library.path(a)) for a in items]);d.accept()
        def edit():
            items=selected()
            if len(items)!=1:return
            a=items[0];ed=QDialog(d);ed.setWindowTitle('JUSTJAY / EDIT ASSET');ed.resize(510,500);layout=QVBoxLayout(ed)
            preview_label=QLabel();preview_label.setAlignment(Qt.AlignCenter)
            icon=grid.currentItem().icon() if grid.currentItem() else QIcon();preview_label.setPixmap(icon.pixmap(240,160));layout.addWidget(preview_label)
            form=QFormLayout();layout.addLayout(form)
            name=QLineEdit(a['name']);form.addRow('Asset name',name)
            category=QComboBox();category.setEditable(True);category.addItems(categories());category.setCurrentText(a['category']);form.addRow('Category (or type new)',category)
            desc=QPlainTextEdit(a['description']);form.addRow('Description',desc)
            fav=QCheckBox('Favorite asset');fav.setChecked(a['favorite']);form.addRow('',fav)
            layout.addWidget(QLabel(a['kind']+' • Original file preserved'))
            buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel);layout.addWidget(buttons)
            def accept():
                if not name.text().strip():QMessageBox.warning(ed,'Asset name','Enter a name.');return
                ed.accept()
            buttons.accepted.connect(accept);buttons.rejected.connect(ed.reject)
            if ed.exec()==QDialog.Accepted:
                c=category.currentText().strip() or 'Uncategorized';remember_category(c);a.update(name=name.text().strip(),category=c,description=desc.toPlainText(),favorite=fav.isChecked());self.library.save();refresh();self.render_refs()
        def bulk_category():
            items=selected()
            if not items:return
            c,ok=QInputDialog.getItem(d,'Categorize assets',f'Category for {len(items)} selected assets',categories(),editable=True)
            if ok:
                c=c.strip() or 'Uncategorized';remember_category(c)
                for a in items:a['category']=c
                self.library.save();refresh();self.render_refs()
        def favorite():
            for a in selected():a['favorite']=not a['favorite']
            self.library.save();refresh()
        def import_files():
            paths=QFileDialog.getOpenFileNames(d,'Import media')[0]
            if paths:
                self.library.import_media(d,paths,media_kind,refresh)
        def preview():
            items=selected()
            if len(items)==1:
                by_id={a['id']:a for a in self.library.items}
                visible=[by_id[grid.item(i).data(Qt.UserRole)] for i in range(grid.count())]
                self.show_media(self.library.path(items[0]),sequence=[self.library.path(a) for a in visible])
            if not replacing and len(items)==1:d.accept()
        def download_selected():
            self.export_media([(self.library.path(a),a['name']) for a in selected()],d)
        def regenerate():
            for a in selected():
                if a['kind']=='Video':thumbs.request(self.library.path(a),force=True)
                elif a['kind']=='Audio':audio_thumbs.tile(self.library.path(a),force=True)
        def context_menu(pos):
            item=grid.itemAt(pos)
            if not item:return
            if not item.isSelected():grid.clearSelection();item.setSelected(True)
            menu=QMenu(d)
            if not replacing:menu.addAction('New Cameo from selection',lambda:self.cameos.edit(d,selected=selected()))
            menu.addAction('Edit details',edit);menu.addAction('Categorize selected',bulk_category);menu.addAction('Toggle favorite',favorite);menu.addAction('Preview',preview);menu.addAction('Download / Save As',download_selected);menu.addAction('Regenerate thumbnail',regenerate);menu.addSeparator();menu.addAction('Restore from Trash',restore_trash) if current_filter()[0]=='trash' else menu.addAction('Delete — move to Trash',trash_selected);menu.exec(grid.viewport().mapToGlobal(pos))
        grid.setContextMenuPolicy(Qt.CustomContextMenu);grid.customContextMenuRequested.connect(context_menu)
        def remove_assets():
            items=selected()
            if not items:return
            # Hide from library without deleting bytes needed by saved projects.
            if QMessageBox.question(d,'Archive resources','Hide selected resources from the library? Files and JSON links will remain intact.')!=QMessageBox.Yes:return
            for a in items:a['hidden']=True
            self.library.save();refresh()
        def unhide():
            for a in selected():a['hidden']=False
            self.library.save();refresh()
        def dependency_info(items):
            ids={a['id'] for a in items};paths={os.path.normcase(str(self.library.path(a).resolve())) for a in items}
            def matches(v):
                if isinstance(v,dict):
                    if v.get('library_id') in ids:return True
                    return any(matches(x) for x in v.values())
                if isinstance(v,list):return any(matches(x) for x in v)
                if isinstance(v,str):return os.path.normcase(v) in paths or v in ids
                return False
            hits=[];unreadable=0
            for p in set((ROOT/'Projects').rglob('*.json')) | set(self.output().rglob('*.json')):
                try:
                    if matches(read_json(p)):hits.append(p.name)
                except Exception:unreadable+=1
            active=any(os.path.normcase(str(p.resolve())) in paths for _,_,p in self.refs)
            text=f'\n\nSaved JSON references found: {len(hits)}.'
            if hits:text+='\n'+', '.join(hits[:5])+(' …' if len(hits)>5 else '')
            if active:text+='\nCurrently loaded as a reference.'
            if unreadable:text+=f'\n{unreadable} JSON files could not be checked.'
            return active,text+'\nJSON files outside the project/output folders are not checked.'
        def trash_selected():
            items=[a for a in selected() if not a.get('trashed')]
            if not items:return
            _,info=dependency_info(items)
            if QMessageBox.question(d,'Move to Trash',f'Move {len(items)} asset(s) to Trash? Archived files and saved links remain intact.'+info,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            try:self.library.set_trashed(items,True);refresh()
            except Exception as e:QMessageBox.warning(d,'Trash failed',str(e))
        def restore_trash():
            items=[a for a in selected() if a.get('trashed')]
            if not items:return
            try:self.library.set_trashed(items,False);refresh()
            except Exception as e:QMessageBox.warning(d,'Restore failed',str(e))
        def empty_trash():
            items=[a for a in self.library.items if a.get('trashed')]
            if not items:return QMessageBox.information(d,'Trash','Trash is empty.')
            active,info=dependency_info(items)
            if active or self.active_job:return QMessageBox.warning(d,'Media in use','Remove affected active references and finish any running generation before emptying Trash.')
            if QMessageBox.question(d,'Permanently delete media',f'Permanently delete {len(items)} archived asset(s), reclaiming {self.library.size(items)/1048576:.2f} MiB? This cannot be undone. Original external files and generated outputs are not deleted. Saved projects may require relinking.'+info,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            errors=[]
            for a in items:
                try:
                    path=self.library.path(a)
                    key=thumbs.key(path) if path.is_file() and a['kind'] in ('Video','Audio') else None
                    self.library.purge(a)
                    if key:
                        for ext in ('.jpg','.json','.audio.json'):(thumbs.root/(key+ext)).unlink(missing_ok=True)
                except Exception as e:errors.append(a['name']+': '+str(e))
            refresh();self.render_refs();self.invalidate()
            if errors:QMessageBox.warning(d,'Cleanup incomplete','\n'.join(errors))
        cleanup=QHBoxLayout();l.addLayout(cleanup)
        download=QPushButton('Download selected');download.setIcon(self.style().standardIcon(QStyle.SP_DialogSaveButton));download.clicked.connect(download_selected);cleanup.addWidget(download);download.setEnabled(False)
        grid.itemSelectionChanged.connect(lambda:download.setEnabled(bool(selected())))
        for label,fn in [('Delete selected',trash_selected),('Restore from Trash',restore_trash),('Empty Trash',empty_trash)]:
            b=QPushButton(label);b.clicked.connect(fn);cleanup.addWidget(b)
        storage=QLabel();l.addWidget(storage)
        totals=sizing=snapshot=None
        def measure(files):
            total=trash=0
            for path,trashed in files:
                try:size=path.stat().st_size
                except OSError:continue
                total+=size
                if trashed:trash+=size
            return total,trash
        def update_totals():
            nonlocal snapshot,sizing,totals
            files=[(self.library.path(a),bool(a.get('trashed'))) for a in self.library.items]
            if files!=snapshot:
                snapshot=files
                if sizing is not None:sizing.cancel()
                totals=None
                sizing=workers.submit(measure,files)
                tick.start()
            storage_update()
        def storage_update():
            chosen=self.library.size(selected())
            summary='Calculating library size…'
            if totals is not None:
                total,trash=totals
                summary=f'Library media: {total/1048576:.2f} MiB  |  Trash: {trash/1048576:.2f} MiB'
            storage.setText(f'{summary}  |  Selected: {chosen/1048576:.2f} MiB')
        grid.itemSelectionChanged.connect(storage_update)
        shortcut=QShortcut(QKeySequence('Delete'),grid);shortcut.setContext(Qt.WidgetWithChildrenShortcut);shortcut.activated.connect(trash_selected)
        view=QComboBox();view.addItems(['Grid','List']);controls.addWidget(view);view.currentIndexChanged.connect(lambda i:(grid.setViewMode(QListView.ListMode if i else QListView.IconMode),resize_icons(sizes.currentIndex())))
        sizes=QComboBox();sizes.addItems(['Large thumbnails','Small thumbnails','Extra large thumbnails']);controls.addWidget(sizes)
        def resize_icons(i):
            from PySide6.QtCore import QSize
            grid.setIconSize(QSize(*[(180,140),(100,80),(260,200)][i]))
            is_grid=grid.viewMode()==QListView.IconMode
            grid.setFlow(QListView.LeftToRight if is_grid else QListView.TopToBottom)
            grid.setWrapping(is_grid)
            grid.setGridSize(QSize(grid.iconSize().width()+30,grid.iconSize().height()+2*grid.fontMetrics().lineSpacing()+38) if is_grid else QSize())
            refresh();grid.doItemsLayout();grid.viewport().update()
        sizes.currentIndexChanged.connect(resize_icons)
        row=QHBoxLayout();l.addLayout(row)
        for label,fn in [('Import',import_files),('Edit details',edit),('Categorize',bulk_category),('Toggle favorite',favorite),('Hide',remove_assets),('Unhide',unhide),('Close',d.reject)]:
            b=QPushButton(label);b.clicked.connect(fn);row.addWidget(b)
        alpha_ui.inspector(body,grid,self.library,thumbs,use,preview,replacing)
        search.textChanged.connect(refresh);filters.currentItemChanged.connect(lambda *_:refresh());kinds.currentIndexChanged.connect(refresh);grid.itemDoubleClicked.connect(lambda _:use() if replacing or story_add else preview());view.blockSignals(True);sizes.blockSignals(True);view.setCurrentIndex(1 if self.cfg.get('library_view')==1 else 0);sizes.setCurrentIndex(max(0,min(2,int(self.cfg.get('library_size',0)))))
        view.blockSignals(False)
        sizes.blockSignals(False)
        grid.setViewMode(QListView.ListMode if view.currentIndex() else QListView.IconMode)
        resize_icons(sizes.currentIndex())
        try:
            d.exec()
            self.cfg.update(library_view=view.currentIndex(),library_size=sizes.currentIndex())
            save(self.cfg)
        finally:
            tick.stop()
            workers.shutdown(wait=False,cancel_futures=True)
            audio_thumbs.close()
            thumbs.close()
            d.deleteLater()
    def history_dialog(self):
        d=QDialog(self);d.setWindowTitle('JUSTJAY / GENERATION HISTORY');d.resize(950,650);l=QVBoxLayout(d);search=QLineEdit();search.setPlaceholderText('Search creation name, model or prompt');l.addWidget(search)
        table=QTableWidget(0,6);table.setHorizontalHeaderLabels(['Date','Model','Status','Cost (USD / credits)','Prompt','Output']);table.setSelectionBehavior(QAbstractItemView.SelectRows);table.setSelectionMode(QAbstractItemView.SingleSelection);table.setEditTriggers(QAbstractItemView.NoEditTriggers);table.horizontalHeader().setStretchLastSection(True);l.addWidget(table,1)
        summary=QLabel();l.addWidget(summary);records=[]
        for p in sorted(self.output().rglob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True):
            try:
                r=read_json(p)
                if 'request' in r:records.append((p,r))
            except Exception:continue
        def refresh():
            table.setRowCount(0);total=0;known=0;estimated=0
            for p,r in records:
                req=r['request'];resp=r.get('response',{});prompt=str(req.get('prompt',''));model=str(req.get('model',''));cost=resp.get('usage',{}).get('cost_usd');status='Completed' if r.get('outputs') else resp.get('status','Failed' if r.get('submission_error') else 'Unknown')
                if search.text().lower() not in (str(r.get('creation_name',''))+' '+model+' '+prompt).lower():continue
                if isinstance(cost,(int,float)):total+=cost;known+=1
                est=r.get('pricing_estimate',{}).get('estimated_usd')
                if r.get('provider')=='vivix' and isinstance(est,(int,float)):
                    if r.get('outputs'):estimated+=est
                    if cost is None:cost=f'~{est:.4f} (est.)'
                if r.get('provider')=='vivix':prompt=str((req.get('jobs') or [{}])[0].get('prompt',''))
                if r.get('provider')=='dreamina':cost='Max '+str(req.get('maxCredits','?'))+' credits'
                if r.get('provider')=='kinovi':cost=str(resp.get('creditsUsed','Unknown'))+' credits'
                i=table.rowCount();table.insertRow(i)
                for j,v in enumerate([time.strftime('%Y-%m-%d %H:%M',time.localtime(r.get('started_at',p.stat().st_mtime))),str(r.get('creation_name') or model)+' / '+model,status,str(cost) if cost is not None else 'Unknown',prompt[:180],', '.join(f.name for f in output_paths(p,r))]):
                    item=QTableWidgetItem(str(v));item.setData(Qt.UserRole,str(p));table.setItem(i,j,item)
            summary.setText(f'{table.rowCount()} matching jobs • Recorded charges: ${total:.4f} ({known} known costs) • Completed Vivix estimates: ${estimated:.4f}')
        def visible_outputs():
            by_path=dict(records)
            return [file for i in range(table.rowCount())
                    for p in [Path(table.item(i,0).data(Qt.UserRole))]
                    for file in output_paths(p,by_path[p])]
        def chosen():
            i=table.currentRow();return Path(table.item(i,0).data(Qt.UserRole)) if i>=0 else None
        def restore():
            p=chosen()
            if p:d.accept();self.restore_project(p)
        def preview():
            p=chosen()
            if p:
                files=output_paths(p,read_json(p))
                if files and Path(files[0]).is_file():d.accept();self.show_media(files[0],sequence=visible_outputs())
                else:QMessageBox.information(d,'Output','No local output available.')
        def actions():
            p=chosen()
            if not p:return
            files=output_paths(p,read_json(p))
            if not files:return QMessageBox.information(d,'Output','No local output available.')
            f=files[0]
            if len(files)>1:
                names=[str(x) for x in files];name,ok=QInputDialog.getItem(d,'Choose output','File',names,editable=False)
                if not ok:return
                f=Path(name)
            d.accept();self.creation_actions(f,manifest=p,sequence=visible_outputs())
        def download_history():
            p=chosen()
            if p:self.export_media([(f,None) for f in output_paths(p,read_json(p))],d,manifest=p)
        def history_menu(pos):
            item=table.itemAt(pos)
            if item is None:return
            table.selectRow(item.row());menu=QMenu(d);menu.addAction('Download / Save As',download_history);menu.exec(table.viewport().mapToGlobal(pos))
        table.setContextMenuPolicy(Qt.CustomContextMenu);table.customContextMenuRequested.connect(history_menu)
        def rename_or_copy(rename):
            p=chosen()
            if not p:return
            name,ok=QInputDialog.getText(d,'Rename creation' if rename else 'Save creation as','Creation name')
            if not ok or not name.strip():return
            folder=p.parent if rename else QFileDialog.getExistingDirectory(d,'Save creation in',str(p.parent))
            if not folder:return
            try:
                self.player.stop();self.player.setSource(QUrl());target=copy_creation(p,folder,name,rename);self.note('Saved '+str(target));d.accept()
            except Exception as e:QMessageBox.warning(d,'Cannot save',str(e))
        row=QHBoxLayout();l.addLayout(row)
        for label,fn in [('Download',download_history),('Rename',lambda:rename_or_copy(True)),('Save As',lambda:rename_or_copy(False)),('Restore settings',restore),('Preview output',preview),('Output actions',actions),('Close',d.reject)]:
            b=QPushButton(label);b.clicked.connect(fn);row.addWidget(b)
        search.textChanged.connect(refresh);table.cellDoubleClicked.connect(lambda *_:restore());refresh();d.exec()
    def optimization_changed(self,enabled):
        self.cfg["optimize_images"]=enabled;save(self.cfg);self.invalidate()
    def add_files(self):self.add(QFileDialog.getOpenFileNames(self,'Reference files')[0])
    def add(self,paths):
        for f in paths:
            try:
                p=Path(f);k=media_kind(p);limit=float('inf') if self.provider in ('kinovi','dreamina') else 10 if k=='Image' else 50
                if p.stat().st_size>limit*1000000 and (k!="Image" or not self.optimize_images.isChecked()):raise ValueError(f'{p.name}: exceeds {limit} MB upload limit')
                item=self.library.add(p,k);self.refs.append((k,'Reference',self.library.path(item)));self.note('Reference archived: '+item['name']);
                if k=="Image" and p.stat().st_size>10000000:self.note("Oversized image archived; upload copy will be optimized during validation.")
            except Exception as e:self.note(e)
        self.render_refs();self.invalidate()
    def expand_references(self):
        dialog=QDialog(self)
        dialog.setWindowTitle('JUSTJAY Studio   /   References')
        dialog.setWindowFlag(Qt.WindowMaximizeButtonHint,True)
        area=self.screen().availableGeometry()
        dialog.resize(min(1100,int(area.width()*.9)),min(760,int(area.height()*.85)))
        layout=QVBoxLayout(dialog)
        top=workbench.row(layout)
        summary=workbench.label(top,'','font-weight:bold;font-size:16px')
        top.addStretch()
        workbench.label(top,'Thumbnails')
        sizes=QComboBox()
        for name,width in [('Small',128),('Medium',184),('Large',256),('Extra large',352)]:
            sizes.addItem(name,width)
        sizes.setCurrentIndex(max(0,sizes.findData(self.cfg.get('refs_thumb_width',184))))
        top.addWidget(sizes)
        workbench.button(top,'+ Files',self.add_files)
        workbench.button(top,'+ Library',self.add_from_library)

        # Share the compact strip's model and selection so tags, pending media
        # thumbnails and multi-select actions always refer to the same rows.
        grid=QListView()
        grid.setModel(self.list.model())
        grid.setSelectionModel(self.list.selectionModel())
        grid.setViewMode(QListView.IconMode)
        grid.setMovement(QListView.Static)
        grid.setResizeMode(QListView.Adjust)
        grid.setWrapping(True)
        grid.setSelectionMode(QAbstractItemView.ExtendedSelection)
        grid.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        grid.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        grid.setStyleSheet('QListView {background:#141928;border:1px solid #535c80;border-radius:10px;padding:6px} QListView::item {background:#22293d;border:1px solid #3b4560;border-radius:8px;padding:5px;color:#eef0ff} QListView::item:hover {border-color:#9586d7} QListView::item:selected {background:#493877;border-color:#c6acff}')
        layout.addWidget(grid,1)
        detail=workbench.label(layout,'')
        detail.setMinimumWidth(0)
        detail.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        bottom=workbench.row(layout)
        actions={}
        def act(name):
            if name in ('Preview','Insert tag'):dialog.accept()
            self.ref_buttons[name].click()
        for name in self.ref_buttons:
            actions[name]=workbench.button(bottom,name,lambda n=name:act(n))
        bottom.addStretch()
        workbench.button(bottom,'Done',dialog.accept,True)
        grid.doubleClicked.connect(lambda _:act('Insert tag'))
        delete=QShortcut(QKeySequence('Delete'),grid)
        delete.activated.connect(self.remove)
        def refresh():
            rows=grid.selectedIndexes()
            summary.setText(f'References ({len(self.refs)})')
            for name,b in actions.items():
                b.setVisible(bool(rows) and not self.ref_buttons[name].isHidden())
            if len(rows)==1:
                item=self.list.item(rows[0].row())
                detail.setText((item.toolTip() or item.text()).split('\n',1)[0])
            elif rows:detail.setText(f'{len(rows)} selected')
            else:detail.setText('Select a reference for actions. Ctrl or Shift selects multiple.' if self.refs else 'Add files or choose references from your media library.')
        def resize_tiles():
            width=sizes.currentData()
            height=round(width*.72)
            grid.setIconSize(QSize(width,height))
            grid.setGridSize(QSize(width+32,height+grid.fontMetrics().height()+36))
            grid.doItemsLayout()
            grid.scrollTo(grid.currentIndex())
        sizes.currentIndexChanged.connect(resize_tiles)
        resize_tiles()
        self.expanded_refs_refresh=refresh
        try:
            for i,(kind,_,path) in enumerate(self.refs):
                self.reference_icon(self.list.item(i),path,kind)
            refresh()
            dialog.exec()
        finally:
            self.expanded_refs_refresh=None
            for i,(kind,_,path) in enumerate(self.refs):
                if kind in ('Video','Audio') and path.is_file():
                    self.reference_media_icon(self.list.item(i),path,kind)
            self.list.scrollTo(self.list.currentIndex())
            self.cfg['refs_thumb_width']=sizes.currentData()
            dialog.deleteLater()
            save(self.cfg)

    def reference_icon(self,item,p,kind):
        if not p.is_file():return
        if kind=='Image':
            reader=QImageReader(str(p))
            size=reader.size()
            bound=QSize(352,254) if getattr(self,'expanded_refs_refresh',None) else QSize(136,84)
            if size.isValid():reader.setScaledSize(size.scaled(bound,Qt.KeepAspectRatio))
            img=reader.read()
            if not img.isNull():item.setIcon(QIcon(QPixmap.fromImage(img)))
        elif kind in ('Video','Audio'):
            self.reference_media_icon(item,p,kind)

    def reference_media_icon(self,item,p,kind):
        # Keep generation duration untouched: this is the reference file's metadata only.
        try:key=reference_key(p)+(kind,)
        except OSError:return
        item.setData(Qt.UserRole,key)
        fallback=QStyle.SP_MediaVolume if kind=='Audio' else QStyle.SP_MediaPlay
        reading='\nReading '+kind.lower()+' duration…'
        if key not in self.reference_preview_cache:
            item.setIcon(self.style().standardIcon(fallback))
            item.setToolTip(item.toolTip().split(reading)[0]+reading)
            if key not in self.reference_preview_pending:
                self.reference_preview_pending[key]=self.reference_preview_pool.submit(read_audio_reference if kind=='Audio' else read_video_reference,key)
            if not self.reference_preview_timer.isActive():self.reference_preview_timer.start()
            return
        data,duration=self.reference_preview_cache[key]
        size=QSize(352,254) if getattr(self,'expanded_refs_refresh',None) else self.list.iconSize();pix=QPixmap(size);pix.fill(QColor('#202331'))
        img=QPixmap();img.loadFromData(data)
        if img.isNull():img=self.style().standardIcon(fallback).pixmap(size)
        img=img.scaled(size,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        painter=QPainter(pix)
        try:
            painter.drawPixmap((pix.width()-img.width())//2,(pix.height()-img.height())//2,img)
            label=duration_label(duration);font=painter.font();font.setPixelSize(11);font.setBold(True);painter.setFont(font)
            width=min(pix.width(),painter.fontMetrics().horizontalAdvance(label)+8)
            painter.fillRect(pix.width()-width,pix.height()-16,width,16,QColor(0,0,0,210));painter.setPen(QColor('white'))
            painter.drawText(pix.width()-width+3,pix.height()-4,label)
        finally:painter.end()
        item.setIcon(QIcon(pix))
        item.setToolTip(item.toolTip().split(reading)[0]+'\nDuration: '+(duration_label(duration) if duration is not None else 'Unavailable'))
    def poll_reference_previews(self):
        for key,future in list(self.reference_preview_pending.items()):
            if not future.done():continue
            del self.reference_preview_pending[key]
            try:self.reference_preview_cache[key]=future.result()
            except Exception:self.reference_preview_cache[key]=(b'',None)
            # Apply only to currently displayed, unchanged references; never rebuild the list.
            for row in range(self.list.count()):
                item=self.list.item(row)
                if tuple(item.data(Qt.UserRole) or ())==key:
                    self.reference_media_icon(item,Path(key[0]),key[3])
        while len(self.reference_preview_cache)>128:self.reference_preview_cache.pop(next(iter(self.reference_preview_cache)))
        if not self.reference_preview_pending:self.reference_preview_timer.stop()
    def show_input_limits(self):
        if not self.current or not self.schema or self.provider not in ('mart','kinovi'):return
        video=model_type(self.current)=='Video'
        detail={'parameters' if self.provider=='mart' else 'jsonSchema':self.schema}
        try:
            maximum,short,description=picker.reference_info(self.provider,self.current,detail,video)
        except (KeyError,ValueError,TypeError,AttributeError):
            maximum,short,description=None,'Unknown','Reference support unknown'
        count=sum(k=='Image' and role not in ('First frame','Last frame') for k,role,_ in self.refs)
        summary=picker.prices(self,self.provider,self.current,rate)[0]
        if maximum is not None and maximum>=0 and count>maximum:
            reason=f'max {maximum}' if maximum else 'no image references'
            text=f'⚠ {count} image refs attached · {reason}. Change model or remove references.'
        else:
            text='Image refs · '+short
            if count:text+=f' ({count} attached)'
        if video and self.provider=='mart':text+='    ·    Audio: '+str(audio_cap(self.current))
        if self.provider=='kinovi':text+='    ·    Validate live credits'
        self.info.setText(summary+'    ·    '+text)
        self.info.setToolTip(description+('\n\n'+pricing_text(self.current) if self.provider=='mart' else ''))

    def render_refs(self):
        if getattr(self,"take_reference",None) and self.take_reference not in self.refs:self.end_takes()
        self.list.clear();counts={};entries=[]
        for k,role,p in self.refs:
            counts[k]=counts.get(k,0)+1;tag=f'@{k}{counts[k]}';self.list.addItem(f'{tag}  |  {role}  |  {next((a["name"] for a in self.library.items if self.library.path(a)==p),p.name)}');
            if p.is_file():
                entries.append((tag,role,p))
                if getattr(getattr(self,'shell',None),'modern',False):
                    item=self.list.item(self.list.count()-1)
                    item.setToolTip(item.text()+'\n'+str(p));item.setText(tag+' · '+role)
                    self.reference_icon(item,p,k)
            else:
                item=self.list.item(self.list.count()-1);item.setText(item.text()+'  |  MISSING');item.setForeground(QColor('#ff7777'));item.setToolTip(str(p))
        # Cancel queued work for references that were removed before decoding started.
        active={tuple(self.list.item(i).data(Qt.UserRole) or ()) for i in range(self.list.count())}
        for key,future in list(self.reference_preview_pending.items()):
            if key not in active and future.cancel():del self.reference_preview_pending[key]
        self.prompt.set_references(entries)
        if getattr(getattr(self,"shell",None),"modern",False):
            self.list.setFixedHeight(76 if self.refs else 0)
            self.list.setVisible(bool(self.refs))
        else:
            self.list.show()
        self.sync_reference_actions()
        if self.provider=='dreamina':self.dm_fields()
        else:self.show_input_limits()

    def selected_reference(self):
        rows=self.list.selectedIndexes()
        return rows[0].row() if len(rows)==1 and rows[0].row()<len(self.refs) else -1

    def sync_reference_actions(self):
        rows=[idx.row() for idx in self.list.selectedIndexes() if idx.row()<len(self.refs)]
        self.ref_hint.setVisible(bool(self.refs) and not rows)
        self.ref_actions.setVisible(bool(rows))
        refresh=getattr(self,'expanded_refs_refresh',None)
        if not rows:
            if refresh:refresh()
            return
        refs=[self.refs[i] for i in rows]
        managed=any(ref in self.cameos.auto for ref in refs)
        actions={'Cameos'} if managed else {'Remove'}
        if len(rows)==1:
            kind,_,path=refs[0]
            if path.is_file():actions.update(('Preview','Insert tag'))
            if not managed:
                actions.add('Relink')
                if kind=='Image':actions.add('Role')
        for label,button in self.ref_buttons.items():
            button.setVisible(label in actions)
        if refresh:refresh()

    def relink(self):
        i=self.selected_reference()
        if i<0:return
        if self.refs[i] in self.cameos.auto:return self.cameos.manage()
        k,r,old=self.refs[i]
        choice,ok=QInputDialog.getItem(self,'Replace reference','Choose replacement source',['Media Library','Browse local files'],editable=False)
        if not ok:return
        if choice=='Media Library':self.library_dialog(replacement_index=i);return
        f,_=QFileDialog.getOpenFileName(self,'Relink '+old.name)
        if f:self.replace_reference(i,Path(f))
    def replace_reference(self,i,p):
        k,r,old=self.refs[i]
        try:
            p=Path(p)
            if media_kind(p)!=k:raise ValueError('Replacement must be '+k)
            limit=10 if k=='Image' else 50
            if p.stat().st_size>limit*1000000 and (k!="Image" or not self.optimize_images.isChecked()):raise ValueError(f'{p.name}: exceeds {limit} MB upload limit')
            item=self.library.add(p,k);self.refs[i]=(k,r,self.library.path(item));self.render_refs();self.list.setCurrentRow(i);self.invalidate();return True
        except Exception as e:QMessageBox.warning(self,'Cannot relink',str(e));return False
    def remove(self):
        rows=sorted({index.row() for index in self.list.selectedIndexes()},reverse=True)
        if not rows:return
        if any(self.refs[i] in self.cameos.auto for i in rows):return self.cameos.manage()
        for i in rows:
            if 0<=i<len(self.refs):self.refs.pop(i)
        self.render_refs();self.invalidate()
    def role(self):
        i=self.selected_reference()
        if i<0:return
        if self.refs[i] in self.cameos.auto:return self.cameos.manage()
        k,current,p=self.refs[i]
        if k!='Image':return
        roles=['Reference','First frame','Last frame']
        v,ok=QInputDialog.getItem(self,'Reference role','Role',roles,roles.index(current) if current in roles else 0,False)
        if ok:self.refs[i]=(k,v,p);self.render_refs();self.list.setCurrentRow(i);self.invalidate()
    def tag(self):
        row=self.selected_reference()
        i=self.list.item(row) if row>=0 else None
        if i:self.prompt.insert_reference(i.text().split(' ')[0])
    def preview_ref(self):
        i=self.selected_reference()
        if i>=0:
            if self.refs[i][2].is_file():self.show_media(self.refs[i][2],sequence=[ref[2] for ref in self.refs])
            else:self.note("Missing reference: use Relink.")
    def continue_video(self,checked=False,story_action=None):
        story_clip=self.story_page.clips[-1] if story_action is not None else None
        story_refs=list(self.story_page.references()) if story_clip else []
        source=story_clip.path if story_clip else getattr(self,'last',None)
        if story_clip and not source.is_file():return QMessageBox.warning(self,'Story Studio','Restore the missing last scene first.')
        if not source or not Path(source).is_file() or media_kind(Path(source))!='Video':
            f,_=QFileDialog.getOpenFileName(self,'Select previous video','','Videos (*.mp4 *.mov *.webm)')
            if not f:return
            source=Path(f)
        try:duration,_,_,ratio=probe_details(source)
        except Exception as e:return QMessageBox.warning(self,'Continue Video',str(e))
        d=QDialog(self);d.setWindowTitle('Continue Video');layout=QVBoxLayout(d)
        layout.addWidget(QLabel(f'{Path(source).name} · {duration:.2f}s'+(f' · {ratio}' if ratio else '')))
        method=QComboBox();method.addItem('Economy — final frame','frame');method.addItem('Premium — video tail','video');method.setCurrentIndex(method.findData('frame'));layout.addWidget(method)
        conflict=bool(story_refs) and self.provider in ('vivix','dreamina')
        if conflict:
            method.model().item(0).setEnabled(False)
            method.setCurrentIndex(method.findData('video'))
            info=QLabel(('Dreamina' if self.provider=='dreamina' else 'Vivix')+' Economy uses a first frame alone. Premium keeps story references. Cancel to revise them before continuing.')
            info.setWordWrap(True)
            layout.addWidget(info)
        tail_panel=QWidget()
        tail_row=QHBoxLayout(tail_panel)
        tail_row.setContentsMargins(0,0,0,0)
        tail=QDoubleSpinBox()
        tail.setDecimals(3)
        tail.setSingleStep(.25)
        tail.setRange(min(.1,duration),min(15,duration))
        tail.setValue(DEFAULT_TAIL_SECONDS)
        tail.setSuffix(' s')
        tail.setAccessibleName('Video reference length')
        tail_end=duration
        tail_row.addWidget(tail)
        bounds=QLabel()
        tail_row.addWidget(bounds,1)
        def edit_tail():
            nonlocal tail_end
            self.player.pause()
            try:editor_dialog=workbench.TrimVideo(self,source,tail_range=(max(0,tail_end-tail.value()),tail_end))
            except Exception as exc:return QMessageBox.warning(d,'Video reference',str(exc))
            editor_dialog.setParent(d,editor_dialog.windowFlags())
            if editor_dialog.exec():
                tail_end=editor_dialog.end.value()
                tail.setRange(min(.001,tail_end),min(15,tail_end))
                tail.setValue(round(tail_end-editor_dialog.start.value(),3))
                refresh()
            editor_dialog.deleteLater()
        def reset_tail():
            nonlocal tail_end
            tail_end=duration
            tail.setRange(min(.1,duration),min(15,duration))
            tail.setValue(DEFAULT_TAIL_SECONDS)
            refresh()
        workbench.button(tail_row,'Preview / set range',edit_tail)
        workbench.button(tail_row,'Reset',reset_tail)
        layout.addWidget(tail_panel)
        project=source_project(source,self.library,self.output())
        choices,missing,notes=cast_options(project,self.library,self.refs,self.prompt.toPlainText())
        prior=project.get('cameos',{}) if project else self.cameos.state()
        modes=prior.get('modes',{}) if isinstance(prior,dict) else {}
        prior_names=['@'+self.cameos.profiles[k]['name'] for k in modes if k in self.cameos.profiles]
        if prior_names:
            automatic={self.library.resolve(r) for i,r in enumerate(project['references']) if i in prior.get('auto',[]) and isinstance(r,dict)} if project else {r[2] for r in self.cameos.auto}
            choices=[entry for entry in choices if entry[2] not in automatic]
            extra=[h for h in prior_names if h[1:].lower() not in workbench.handles(notes,self.cameos.profiles)]
            notes=(' '.join(extra)+'\n'+notes).strip()
        origin='Saved video project' if project is not None else 'Workspace fallback — verify the cast matches the video'
        if prior_names:origin+='\nCameos in the cast text load their assigned references. Remove a handle to omit it.'
        if missing:origin+=f' · {missing} unavailable'
        cast_source=QLabel(origin)
        layout.addWidget(cast_source)
        editor=ReferenceEditor();editor.set_cameos(self.cameos)
        editor.setPlainText(notes)
        editor.setPlaceholderText('Optional cast assignments from the previous scene')
        editor.setFixedHeight(110)
        layout.addWidget(editor)
        retain=QCheckBox('Retain checked references');retain.setChecked(bool(choices));layout.addWidget(retain)
        cast=QGroupBox('Original reference tags')
        rows=QVBoxLayout(cast)
        fields=[]
        def renumber(*_):
            counts={'Image':0,'Audio':0}
            mapping={}
            for check,kind,n,path in fields:
                tag=f'@{kind}{n}'
                if check.isChecked():
                    counts[kind]+=1
                    mapping[kind,n]=f'@{kind}{counts[kind]}'
                    if tag!=mapping[kind,n]:tag+=' → '+mapping[kind,n]
                check.setText(tag)
            return mapping
        for kind,n,path,name,selected in choices:
            row=QHBoxLayout()
            check=QCheckBox()
            check.setChecked(selected)
            if kind=='Image':
                reader=QImageReader(str(path));reader.setAutoTransform(True)
                size=reader.size()
                if size.isValid():reader.setScaledSize(size.scaled(QSize(48,48),Qt.KeepAspectRatio))
                check.setIcon(QIcon(QPixmap.fromImage(reader.read())))
                check.setIconSize(QSize(48,48))
            fields.append((check,kind,n,path))
            check.toggled.connect(renumber)
            row.addWidget(check);row.addWidget(QLabel(name[:36]),1);rows.addLayout(row)
        renumber()
        area=QScrollArea();area.setWidgetResizable(True);area.setWidget(cast)
        area.setFixedHeight(min(260,65+len(fields)*64))
        layout.addWidget(area)
        d.setMinimumWidth(540)
        instructions=QCheckBox('Replace prompt with editable continuity instructions');instructions.setChecked(True);layout.addWidget(instructions)
        if story_refs:
            instructions.setEnabled(False)
            instructions.setToolTip('Story prompts are required to keep reference tags aligned.')
        note=QLabel();note.setWordWrap(True);layout.addWidget(note)
        def refresh(*_):
            premium=method.currentData()=='video'
            bounds.setText(f'{max(0,tail_end-tail.value()):.3f} – {tail_end:.3f} s')
            for widget in (tail_panel,cast_source,editor):
                widget.setVisible(premium)
            retain.setVisible(premium and bool(fields))
            area.setVisible(premium and bool(fields))
            cast.setEnabled(retain.isChecked())
            editor.setEnabled(premium and instructions.isChecked())
            msg='Replaces the previous video. Verify checked images and voice references before generating.' if premium else 'Replaces all references with the final frame as First frame. Vivix keyframe fees are not documented.'

            if self.provider=='dreamina' and not premium:msg='Use the final image as the first frame. Check model support and live credits.'
            if story_refs:
                msg=f'{len(story_refs)} story references will be merged with the continuation. Review model limits and validate the price in Create.'
            if self.provider=='vivix' and premium and not story_refs:
                try:
                    v=self.values();e=vivix_estimate(self.current['id'],v['resolution'],v['duration'],sum(check.isChecked() and kind=='Image' for check,kind,_,_ in fields) if retain.isChecked() else 0,self.cfg.get('vivix_pricing',VIVIX_PRICING),min(duration,tail.value()));msg+='\n'+vivix_cost_label(e)
                except Exception:pass
            if premium and tail_end<duration-.001:
                msg+='\nReference ends early. The original timeline stays unchanged. Check Trim end in Review join.'
            note.setText(msg)
        instructions.toggled.connect(refresh)
        for check,*_ in fields:check.toggled.connect(refresh)
        def change_method(*_):
            refresh()
            layout.activate()
            d.resize(d.width(),layout.totalHeightForWidth(d.width()) if layout.hasHeightForWidth() else layout.sizeHint().height())
        method.currentIndexChanged.connect(change_method)
        tail.valueChanged.connect(refresh)
        retain.toggled.connect(refresh)
        refresh()
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel);buttons.button(QDialogButtonBox.Ok).setText('Prepare Continuation');buttons.accepted.connect(d.accept);buttons.rejected.connect(d.reject);layout.addWidget(buttons)
        if not d.exec():return
        mode=method.currentData();seconds=tail.value();keep=retain.isChecked();insert=instructions.isChecked();old=list(self.refs);oldprompt=self.prompt.toPlainText();provider=self.provider
        mapping=renumber() if mode=='video' and keep else {}
        selected_cast=[(kind,'Reference',path) for check,kind,n,path in fields if (kind,n) in mapping]
        header=cast_header(editor.toPlainText(),mapping) if mode=='video' else ''
        def work(status):
            status('Extracting local continuation reference');return extract(source,ROOT/'ContinuationCache',mode,seconds,end=tail_end)
        def done(path):
            if self.provider!=provider or self.refs!=old or self.prompt.toPlainText()!=oldprompt:
                self.note('Continuation extracted to '+str(path)+'; workspace changed, add it manually.');return
            kind='Image' if mode=='frame' else 'Video';role='First frame' if mode=='frame' else 'Reference'
            item=self.library.add(path,kind);p=self.library.path(item)
            self.end_takes()
            if story_clip is not None and self.story_page.clips and self.story_page.clips[-1] is story_clip:
                self.take_clip=story_clip
                self.take_reference=(kind,role,p)
                self.takes_button.setText('Story takes')
                self.takes_button.show()
            self.cameos.auto.clear()
            self.cameos.restore(prior if mode=='video' and insert else {},[])
            self.refs,scene_text=workbench.merge_story(selected_cast+[(kind,role,p)],story_refs,story_action or '')
            self.cameos.busy=True
            try:self.render_refs()
            finally:self.cameos.busy=False
            if insert:
                tag=('the first frame' if self.provider=='dreamina' else '@Image1') if mode=='frame' else '@Video1'
                prefix='Continue immediately from '+tag+'. Preserve established identities, wardrobe, environment, lighting, camera geography and ongoing action. Do not replay the preceding footage. Only change details explicitly requested below.'
                if mode=='video':
                    prefix=header+'SCENE CONTINUITY\nContinue immediately from the final frame of @Video1. Keep each character’s identity, wardrobe, voice, accent and personality consistent. Match the setting, lighting, camera position, eyelines and movement at the cut. Do not replay footage, repeat dialogue or reintroduce characters. Only change details requested below.'
                self.prompt.setPlainText(prefix+'\n\nNEW SCENE ACTION:\n'+scene_text)
            self.cameos.sync()
            warning=apply_continuation_aspect(self.fields,ratio)
            self.invalidate()
            self.note(warning or 'Continuation ready. Enter new scene action and confirm generation. Original video unchanged.')
            if warning:QMessageBox.information(self,'Check aspect ratio',warning)
        self.task(work,done)
    def preview_media_status(self,status):
        media=QMediaPlayer.MediaStatus
        if status==media.NoMedia:
            if self.player.source().isEmpty():
                self.preview_starting=False;self.preview_status.clear()
        elif status==media.LoadingMedia:
            self.preview_status.setText('Loading media…')
        elif status==media.LoadedMedia:
            self.inspect_tracks()
            if not self.preview_starting:self.preview_status.clear()
        elif status==media.StalledMedia:
            self.preview_status.setText('Buffering…')
        elif status==media.BufferingMedia:
            self.preview_status.setText('Loading media…' if self.preview_starting else 'Buffering…')
        elif status==media.BufferedMedia:
            if not self.preview_starting:self.preview_status.clear()
        elif status==media.EndOfMedia:
            self.preview_starting=False;self.preview_status.clear()
        elif status==media.InvalidMedia:
            self.preview_starting=False;self.preview_status.setText('Playback unavailable')
            self.preview_status.setToolTip('Try Open output, or restart Studio with Start-FFmpeg.bat.')
    def preview_playback_state(self,state):
        if state==QMediaPlayer.PlaybackState.PausedState:
            self.preview_starting=False;self.preview_status.clear()
    def preview_playback_error(self,error,message):
        self.preview_starting=False;self.preview_status.setText('Playback error')
        self.preview_status.setToolTip('Try Open output, or restart Studio with Start-FFmpeg.bat.')
        self.note('Playback error: '+str(message))
    def play(self):
        if self.stack.currentWidget() is self.comet:self.toggle_activity()
        if self.player.playbackState()==QMediaPlayer.PlayingState:self.player.pause()
        else:self.player.play()
    def media_position(self,pos):
        if pos>0 and self.preview_starting:
            self.preview_starting=False
            if self.player.mediaStatus()!=QMediaPlayer.MediaStatus.StalledMedia:self.preview_status.clear()
        if not self.seek.isSliderDown():self.seek.setValue(pos)
        def fmt(ms):return f'{ms//60000}:{ms//1000%60:02d}'
        self.clock.setText(fmt(pos)+' / '+fmt(self.player.duration()))
    def eventFilter(self,obj,event):
        if obj is self.picture and event.type()==QEvent.Resize:self.fit_picture()
        if obj in (self.picture,self.video) and event.type()==QEvent.MouseButtonDblClick:self.fullscreen();return True
        return super().eventFilter(obj,event)
    def fit_picture(self):
        if not self.original.isNull():self.picture.setPixmap(self.original.scaled(self.picture.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def fullscreen(self):
        if self.stack.currentWidget() is self.comet:self.toggle_activity()
        if not hasattr(self,'last') or not self.last.is_file():return
        dialog=FullscreenPlayer(self)
        dialog.showFullScreen()
        try:
            dialog.exec()
        finally:
            dialog.cleanup()
            dialog.deleteLater()
    def inspect_tracks(self):
        if not self.player.videoTracks() or self.player.mediaStatus() in (QMediaPlayer.MediaStatus.NoMedia,QMediaPlayer.MediaStatus.LoadingMedia):return
        source=self.player.source().toString();audio=len(self.player.audioTracks())
        if self.inspected_source==(source,audio):return
        self.inspected_source=(source,audio)
        md=self.player.videoTracks()[0];parts=[]
        for key in ('Resolution','VideoFrameRate','VideoCodec','VideoBitRate'):
            try:
                val=md.stringValue(getattr(QMediaMetaData.Key,key))
                if val:parts.append(key+': '+val)
            except (AttributeError,TypeError):pass
        if audio:
            try:parts.append('Audio codec: '+self.player.audioTracks()[0].stringValue(QMediaMetaData.Key.AudioCodec))
            except (AttributeError,TypeError):pass
        self.note(f'Media inspection: {len(self.player.videoTracks())} video track(s), {audio} audio track(s); '+', '.join(parts))
        if not audio:self.note('WARNING: audio was requested but no audio track detected.' if self.expected_audio else 'No audio track detected in this video.')
    def set_review(self,paths,index):
        self.review_paths=paths
        self.review_index=index
        self.media_count.setText(f'{index+1} / {len(paths)}' if paths else '')
        self.previous_media.setEnabled(index>0)
        self.next_media.setEnabled(0<=index<len(paths)-1)

    def step_media(self,offset):
        index=self.review_index+offset
        if 0<=index<len(self.review_paths):
            self.set_review(self.review_paths,index)
            self.load_review_item(self.review_paths[index])

    def show_media(self,p,expected_audio=False,sequence=None):
        current=Path(p).resolve()
        supported={'.png','.jpg','.jpeg','.webp','.gif','.heic','.avif','.mp4','.mov','.webm','.mp3','.wav','.m4a','.aac','.ogg','.flac','.opus'}
        if sequence is None:
            sequence=[current]
            output=Path(self.cfg.get('output',ROOT/'Output')).resolve()
            if current.is_relative_to(output) and not current.is_relative_to(self.library.root.resolve()):
                try:
                    siblings=[file for file in current.parent.iterdir()
                              if file.suffix.lower() in supported and not file.is_symlink() and file.is_file()]
                    sequence=sorted(siblings,key=lambda f:(f.stat().st_mtime_ns,f.name),reverse=True)
                except OSError:pass
        paths=list(dict.fromkeys(Path(f).resolve() for f in sequence if Path(f).suffix.lower() in supported))
        if current not in paths:paths.insert(0,current)
        self.set_review(paths,paths.index(current))
        self.load_review_item(current,expected_audio)

    def preview_filename(self,path):
        # Only use the library label for the indexed copy. Keep the real path for playback.
        if path.is_relative_to(self.library.root.resolve()):
            for asset in self.library.items:
                if not asset.get('file'):continue
                source=self.library.path(asset)
                if source.name!=path.name or source.resolve()!=path:continue
                label=str(asset.get('name') or '').strip() or Path(asset.get('original') or path.name).stem
                return label if label.lower().endswith(path.suffix.lower()) else label+path.suffix
        return path.name

    def load_review_item(self,p,expected_audio=False):
        active=getattr(self,"fullscreen_dialog",None)
        if active is not None:active.reject();active.cleanup()
        self.expected_audio=expected_audio;self.inspected_source=None
        self.preview_starting=False;self.preview_status.clear();self.preview_status.setToolTip('')
        self.last=Path(p).resolve();self.player.stop();self.player.setSource(QUrl());self.filename.setTextFormat(Qt.PlainText);self.filename.setText(self.preview_filename(self.last))
        self.seek.setRange(0,0)
        self.clock.setText('0:00 / 0:00')
        self.clear_view.setEnabled(True)
        self.preview_identity=self.file_identity(self.last)
        self.trim_view.setVisible(bool(self.preview_identity) and media_kind(self.last)=="Video")
        if self.preview_identity is None:
            self.original=QPixmap()
            self.picture.setText('File missing or unavailable')
            self.stack.setCurrentWidget(self.picture)
            self.preview_status.setText('File unavailable')
            self.filename.setToolTip(str(self.last))
            self.seek.setRange(0,0)
            self.clock.setText('0:00 / 0:00')
            for button in self.preview_buttons.values():button.setEnabled(False)
            indexed=any(a.get('file') and self.library.path(a).resolve()==self.last and not a.get('trashed') for a in self.library.items)
            self.delete_view.setText('Remove entry…')
            self.delete_view.setToolTip('Move the library entry to Library Trash')
            self.delete_view.setEnabled(indexed)
            return
        self.filename.setToolTip(str(self.last))
        self.delete_view.setText('Delete…')
        self.delete_view.setEnabled(True)
        self.delete_view.setToolTip('Move to trash after confirmation')
        self.preview_buttons['Download / Save As'].setEnabled(self.last.is_file());self.preview_buttons['Open output'].setEnabled(True);self.preview_buttons['Full screen'].setEnabled(True);self.preview_buttons['Play / pause'].setEnabled(media_kind(self.last)!='Image')
        if media_kind(self.last)=='Image':
            self.stack.setCurrentWidget(self.picture);self.original=QPixmap(str(self.last));self.picture.clear()
            if self.original.isNull():self.picture.setText('Image could not be decoded');self.note('Image preview failed')
            else:self.fit_picture()
        else:
            self.original=QPixmap();self.stack.setCurrentWidget(self.video)
            self.preview_starting=True;self.preview_status.setText('Loading media…')
            # Preserve the exact setSource/play sequence that worked in the Windows backend test.
            self.player.setSource(QUrl.fromLocalFile(str(self.last)))
            if self.player.mediaStatus()!=QMediaPlayer.MediaStatus.InvalidMedia:self.player.play()
    def download_preview(self):
        if hasattr(self,'last'):self.export_media([(self.last,self.preview_filename(self.last)[:-len(self.last.suffix)])],self)
    def export_media(self,entries,parent,manifest=None):
        entries=list(entries)
        if not entries:return QMessageBox.information(parent,'Download','Select media first.')
        start=self.cfg.get('export_folder') or str(Path.home()/'Downloads')
        if not Path(start).is_dir():start=str(Path.home())
        if len(entries)==1:
            source,name=entries[0];source=Path(source)
            dest,_=QFileDialog.getSaveFileName(parent,'Download / Save As',str(Path(start)/export_name(source,name)), 'All files (*)',options=QFileDialog.DontConfirmOverwrite)
            if not dest:return
            target=Path(dest)
            if target.suffix.lower()!=source.suffix.lower():target=target.with_name(target.name+source.suffix)
            folder=target.parent; pairs=[(source,target)]
        else:
            dest=QFileDialog.getExistingDirectory(parent,'Download selected media',start)
            if not dest:return
            folder=Path(dest);pairs=[];used=set()
            for source,name in entries:
                source=Path(source);target=folder/export_name(source,name);base=target;n=2
                while str(target).casefold() in used:
                    target=base.with_name(f'{base.stem}_{n}{base.suffix}');n+=1
                used.add(str(target).casefold());pairs.append((source,target))
        if manifest and QMessageBox.question(parent,'Generation JSON','Also copy the original generation JSON? It may contain prompts and local paths.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            manifest=Path(manifest);pairs.append((manifest,folder/manifest.name))
        self.cfg['export_folder']=str(folder)
        try:save(self.cfg)
        except OSError:pass
        done=0;errors=[];skipped=0
        for source,target in pairs:
            try:
                if source.resolve()==target.resolve():skipped+=1;continue
                overwrite=target.exists()
                if overwrite and QMessageBox.question(parent,'Replace file?',f'{target.name} already exists. Replace it?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:skipped+=1;continue
                copy_media(source,target,overwrite);done+=1
            except Exception as e:errors.append(f'{source.name}: {e}')
        message=f'Saved {done} file(s) to {folder}. Skipped: {skipped}.'
        if errors:QMessageBox.warning(parent,'Download incomplete',message+'\n'+'\n'.join(errors))
        else:QMessageBox.information(parent,'Download',message)
    @staticmethod
    def file_identity(path):
        try:
            st=path.stat()
            if path.is_file():return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns
        except OSError:pass
        return None

    def trim_video(self):
        path=getattr(self,'last',None)
        if not path or not self.preview_identity or self.file_identity(path)!=self.preview_identity:
            return QMessageBox.warning(self,'Trim video','Reopen the source video before trimming.')
        self.player.pause()
        try:
            dialog=workbench.TrimVideo(self,path)
        except Exception as error:
            return QMessageBox.warning(self,'Trim video',str(error))
        dialog.exec()
        target=dialog.result_path
        dialog.deleteLater()
        if target:
            self.note('Trimmed copy saved: '+str(target))
            if getattr(self,'last',None)==path:
                self.show_media(target,sequence=[target,path,*self.review_paths])

    def clear_preview(self):
        self.trim_view.hide()
        self.set_review([], -1)
        if hasattr(self,'last'):del self.last
        self.preview_identity=None
        self.player.stop()
        self.player.setSource(QUrl())
        self.preview_starting=False
        self.inspected_source=None
        self.expected_audio=False
        self.original=QPixmap()
        self.picture.setText('Your creations appear here')
        self.stack.setCurrentWidget(self.picture)
        self.refresh_empty_preview_label()
        self.filename.setToolTip('')
        self.delete_view.setText('Delete…')
        self.preview_status.clear()
        self.preview_status.setToolTip('')
        self.seek.setRange(0,0)
        self.clock.setText('0:00 / 0:00')
        for b in (*self.preview_buttons.values(),self.clear_view,self.delete_view):
            b.setEnabled(False)

    def trash_preview(self):
        from PySide6.QtCore import QFile
        path=getattr(self,'last',None)
        if not path:return
        def blocked():
            if self.jobs or self.active_job:return 'Wait for active jobs to finish.'
            if any(Path(ref[2]).resolve()==path for ref in self.refs):
                return 'Remove this file from References first.'
            if self.file_identity(path)!=self.preview_identity or path.resolve()!=path:
                return 'The file changed or is missing. Reopen it before deleting.'
        def warn(reason):
            QMessageBox.information(self,'Delete previewed media',reason)
        reason=blocked()
        if reason:return warn(reason)
        items=[a for a in self.library.items if a.get('file') and self.library.path(a).resolve()==path]
        if items:
            if any(a.get('trashed') for a in items):return warn('Already in Library Trash.')
            destination='Library Trash'
        elif self.preview_identity is None:return warn('There is no library entry to remove.')
        elif path.is_relative_to(Path(self.cfg.get('output',ROOT/'Output')).resolve()) and not path.is_relative_to(self.library.root.resolve()):
            destination='the Recycle Bin'
        else:return warn('This file is outside the managed outputs. Use Clear preview to unload it.')
        prompt=QMessageBox(self)
        display=self.preview_filename(path)
        prompt.setWindowTitle('Delete previewed media')
        prompt.setTextFormat(Qt.PlainText)
        prompt.setText(f'Move {display} to {destination}?')
        prompt.setInformativeText(str(path)+'\n\nProject files and generation history will be kept.')
        if self.preview_identity is None:
            prompt.setText(f'Move the entry for {display} to Library Trash?')
            prompt.setInformativeText('The file is unavailable. Only the library entry will change.')
        prompt.setStandardButtons(QMessageBox.Yes|QMessageBox.Cancel)
        prompt.setDefaultButton(QMessageBox.Cancel)
        if prompt.exec()!=QMessageBox.Yes or getattr(self,'last',None)!=path:return
        reason=blocked()
        if reason:return warn(reason)
        paths,index=self.review_paths,self.review_index
        self.clear_preview()
        try:
            if items:self.library.set_trashed(items,True)
            elif not QFile(str(path)).moveToTrash():
                raise OSError('Could not move the file to the Recycle Bin. Close other players and try again.')
        except Exception as error:
            self.set_review(paths,index)
            self.load_review_item(path)
            QMessageBox.warning(self,'Delete failed',str(error))
            return
        remaining=[p for p in paths if p!=path]
        if remaining:
            index=min(index,len(remaining)-1)
            self.set_review(remaining,index)
            self.load_review_item(remaining[index])
        self.statusBar().showMessage('Moved '+display+' to '+destination,5000)

    def open_output(self):
        if hasattr(self,'last'):QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last)))
    def get_quote(self):
        if self.needs_connection():return self.settings()
        if self.provider=='dreamina':return self.dm_get_quote()
        if self.provider=="kinovi":return self.kinovi_get_quote()
        if self.provider=="vivix":return
        if not self.current or not self.schema:return self.note('Select a model with a published parameter schema first.')
        if self.refs and not any(k=='Video' for k,_,_ in self.refs):
            try:
                build_payload(self.current['id'],self.schema,'',self.values(),
                              [(k,r,'file_placeholder') for k,r,_ in self.refs],validate=False)
            except ValueError as exc:
                QMessageBox.warning(self,'Check model inputs',str(exc)+'\nChoose a compatible model or adjust the references.')
                return
        if self.cameos.active() and not self.cameos.review(self,True):return
        model=self.current['id'];schema=self.schema;prompt=self.cameos.compile();values=self.values();refs=list(self.refs);budget=self.budget_value();auto=self.spend_mode.currentData()=='auto';a=API(self.key);ep=self.endpoint()
        if auto:
            budget=authorized_limit(10000,0,self.ceiling.text())
        if budget is None:return self.note('Enter a valid spending limit first.')
        if any(not p.is_file() for _,_,p in refs):
            QMessageBox.warning(self,'Missing references','Relink or remove missing references before validating.');return
        known={tag.lower() for tag,_,_ in self.prompt.entries}
        missing=sorted({m.group() for m in re.finditer(r'(?<![\w@])@(?:Image|Video|Audio)\d+\b',prompt,re.I) if m.group().lower() not in known})
        if missing:
            QMessageBox.warning(self,'Missing references','Resolve these prompt tags before validating: '+', '.join(missing));return
        self.invalidate();revision=self.revision;optimize=self.optimize_images.isChecked()
        def work(s):
            # Recheck live reference-video capabilities before any uploads.
            active_schema=mart_reference_schema(a,model,schema,refs,s)
            try:
                build_payload(model,active_schema,prompt,values,[(k,r,'file_placeholder') for k,r,p in refs],validate=False)
            except ValueError as e:
                if any(k=='Video' for k,_,_ in refs):
                    raise ValueError(str(e)+'; live model: '+model+'; live schema fields: '+', '.join(sorted(active_schema.get('properties',{})))) from e
                raise
            uploaded=[]
            for k,r,p in refs:
                original=p;limit=10000000 if k=="Image" else 50000000
                if p.stat().st_size>limit:
                    if k!="Image" or not optimize:raise ValueError(f"{p.name}: exceeds {limit/1000000:g} MB upload limit")
                    s("Optimizing "+p.name);p=prepare_image(p,ROOT/"Cache"/"Optimized",limit);s(f"Reference optimized: {original.stat().st_size/1e6:.2f} MB → {p.stat().st_size/1e6:.2f} MB; original preserved")
                st=p.stat();ck=(str(p),st.st_mtime_ns,st.st_size);cached=self.cache.get(ck)
                if not cached or time.time()-cached[0]>22*3600:s('Uploading '+p.name);cached=(time.time(),a.upload(p));self.cache[ck]=cached
                uploaded.append((k,r,cached[1]))
            payload=build_payload(model,active_schema,prompt,values,uploaded);request={**payload,'validate':True,'max_cost':budget};self.last_request=safe_request(request);s('Validation request: '+json.dumps(self.last_request));s('Reference mapping: '+json.dumps(reference_summary(payload)))
            try:q=a.call('POST',ep,json=request)
            except RuntimeError as e:
                if str(e).startswith('HTTP 400:'):
                    hints=validation_hints(payload,active_schema)
                    if hints:raise RuntimeError(str(e)+'\n\n'+hints) from e
                raise
            return payload,q,budget
        def done(x):
            if revision!=self.revision or a.key!=self.key:return self.note("Discarded stale validation; settings changed.")
            self.quoted=x;self.note(json.dumps(x[1],indent=2));self.note(f"Quote received: requested budget ${x[2]}; current budget ${self.budget_value()}");self.update_price()
        self.task(work,done,kind="quote")
    def endpoint(self):
        m=self.current;eps=m.get('endpoints',[]);text=json.dumps(eps)
        if '/v1/images/edits' in text and ('edit' in m['id'] or '/v1/images/generations' not in text):return '/v1/images/edits'
        return '/v1/video/generations' if m.get('type')=='video' or '/v1/video/generations' in text else '/v1/images/generations'
    def generate(self):
        if self.needs_connection():return self.settings()
        if self.provider=='dreamina':return self.dm_generate()
        if self.provider=="kinovi":return self.kinovi_generate()
        if self.provider=="vivix":return self.generate_vivix()
        if self.active_job or not self.quoted:return
        self.update_price()
        if not self.gen.isEnabled():return
        p,q,_=self.quoted;b=self.budget_value();auto=self.spend_mode.currentData()=='auto'
        if q.get('expires_at',time.time()+1)<time.time():self.invalidate();return self.note('Quote expired. Request a new quote.')
        ep=self.endpoint();out=self.output();a=API(self.key)
        if QMessageBox.question(self,'Authorize generation',f"Estimated ${q.get('cost_usd')}; validated maximum ${q.get('max_cost_usd')}; your authorized limit ${b}. Submit paid job?")!=QMessageBox.Yes:return
        project=self.project_data();started_at=time.time();name=self.creation_name.text().strip() or model_name(self.current);date=time.strftime('%Y-%m-%d');filename_model=model_name(self.current);template=self.name_template.text() or '{name}';base=template.replace('{name}',name).replace('{model}',model_name(self.current)).replace('{date}',date);dest=out/date if self.date_folders.isChecked() else out;self.cfg.update(date_folders=self.date_folders.isChecked(),name_template=template);self.active_title=name+' • '+model_name(self.current)+' • '+str(project['settings'].get('duration_seconds',''))+'s • '+str(project['settings'].get('resolution',''))+' • $'+str(q.get('cost_usd'));self.active_title+=' • Audio '+('ON' if any(project['settings'].get(k) is True for k in ('audio','generate_audio','enable_audio','sound')) else 'OFF requested' if any(project['settings'].get(k) is False for k in ('audio','generate_audio','enable_audio','sound')) else 'AUTO / unspecified');self.active_status='Submitting'
        self.invalidate();body={**p,'max_cost':b};self.last_request=safe_request(body);uid=str(uuid.uuid4());reference_paths=[str(path) for _,_,path in self.refs]
        def work(s):
            manifest=job_folder(out,'Pending')/(uid+'.json');record={'creation_id':uid,'filename_model':filename_model,'creation_name':name,'output_folder':str(dest),'output_root':str(out),'filename_base':base,'request':body,'endpoint':ep,'idempotency_key':uid,'references':reference_paths,'project':project,'started_at':started_at};write_json(manifest,record);s('Submitting generation: '+json.dumps({'endpoint':ep,'model':body['model'],'pricing_mode':'endpoint_validation','max_cost':body['max_cost'],'quoted_maximum':q.get('max_cost_usd'),'estimate':q.get('cost_usd')}))
            s('Request settings: '+json.dumps(safe_request(body)));record['quote']=q;write_json(manifest,record)
            try:
                fresh=a.call('POST',ep,json={**body,'validate':True});record['preflight']=fresh;write_json(manifest,record);s('Final validation: '+json.dumps(fresh))
                maximum=fresh.get('max_cost_usd')
                if fresh.get('valid') is not True or fresh.get('within_max_cost') is False or not isinstance(maximum,(int,float)) or not math.isfinite(maximum) or maximum<0 or maximum>b or (not auto and maximum>q['max_cost_usd']):raise RuntimeError('Price validation changed or exceeds your authorization. Get a fresh validation before generating. No paid request submitted.')
                result=a.call('POST',ep,json=body,headers={'Idempotency-Key':uid} if 'video' in ep else {})
            except Exception as e:
                record['submission_error']=str(e);manifest=move_job(manifest,record,out,'Interrupted')
                if 'max_cost_too_low' in str(e):s(f'Pricing conflict: submitted max_cost=${body["max_cost"]}; validated maximum=${q.get("max_cost_usd")}. No automatic retry. See manifest: {manifest.name}')
                raise
            record['response']=result;write_json(manifest,record);return self.finish_job(a,result,record,manifest,s)
        self.task(work,self.take_callback(project),kind="generation")
    def finish_job(self,a,result,record,manifest,s):
        poll=result.get('poll_url') or (record['endpoint']+'/'+result['id'] if result.get('id') and 'video' in record['endpoint'] else None)
        previous=None
        while result.get('status') in ('queued','running','processing','pending','in_progress','submitted'):
            if result['status']!=previous:s('Generation status: '+result['status']);previous=result['status']
            for _ in range(7):
                if QThread.currentThread().isInterruptionRequested():
                    if record.get('output_root'):manifest=move_job(manifest,record,record['output_root'],'Interrupted')
                    raise RuntimeError('Stopped waiting; remote job may continue. Resume using '+manifest.name)
                time.sleep(1)
            try:result=a.call('GET',poll)
            except Exception:
                if record.get('output_root'):move_job(manifest,record,record['output_root'],'Interrupted')
                raise
            record['response']=result;write_json(manifest,record)
        if result.get('status') in ('failed','canceled','cancelled'):
            if record.get('output_root'):move_job(manifest,record,record['output_root'],'Failed')
            raise RuntimeError(json.dumps(result))
        files=[];dest=Path(record.get('output_folder',manifest.parent));stem=creation_stem(dest,record.get('filename_base',manifest.stem),record);items=result.get('results') or result.get('data') or []
        for i,item in enumerate(result.get('results') or result.get('data') or []):
            ext=mimetypes.guess_extension(item.get('content_type','')) or ('.mp4' if 'video' in record['endpoint'] else '.png');p=dest/(stem+batch_suffix(i,len(items))+ext)
            tmp=p.with_name(uuid.uuid4().hex+'.part')
            try:
                if item.get('url'):a.download(item['url'],tmp)
                elif item.get('b64_json'):tmp.write_bytes(base64.b64decode(item['b64_json']))
                else:continue
                publish_new(tmp,p);files.append(str(p))
            except Exception:
                tmp.unlink(missing_ok=True)
                for f in files:Path(f).unlink(missing_ok=True)
                if record.get('output_root'):move_job(manifest,record,record['output_root'],'Interrupted')
                raise
        record.update(response=result,outputs=files,completed_at=time.time());
        if files:
            target=dest/(stem+'.json');save_creation(target,record);
            if target!=manifest:manifest.unlink(missing_ok=True)
        else:write_json(manifest,record)
        return files,result,any(record.get('request',{}).get(k) is True for k in ('audio','generate_audio','enable_audio','sound'))
    def end_takes(self):
        self.take_clip=None
        self.take_reference=None
        self.take_list=[]
        self.takes_button.hide()

    def story_ready(self):
        clip=self.take_clip
        if clip is None or not self.story_page.clips or self.story_page.clips[-1] is not clip:return False
        try:return workbench.st.stamp(clip.path)==clip.stamp
        except OSError:return False

    def take_callback(self,project):
        # Bind the source at submission. A resumed or unrelated job must never
        # inherit a continuation just because its output is being played.
        anchor=getattr(self,'take_reference',None)
        if not anchor or anchor not in self.refs:return self.finished
        if not self.story_ready():return self.finished
        source=self.take_clip.path
        previous_color=getattr(self.take_clip,"color",(0,0,0))
        group=self.take_list
        def complete(result):
            self.finished(result)
            paths=[Path(f) for f in result[0] if Path(f).suffix.lower() in ('.mp4','.mov','.webm')]
            if not paths or self.take_list is not group or not self.story_ready():return
            def analyze(status):
                status('Checking continuation against '+source.name)
                items=[]
                for path in paths:
                    try:items.append((workbench.st.check_take(source,path,previous_color),project))
                    except Exception as e:status('Could not check '+path.name+' — '+str(e))
                return items
            def ready(items):
                if self.take_list is not group or not self.story_ready():return
                if not items:
                    self.statusBar().showMessage('Continuity check unavailable. See Technical log.',10000)
                    return
                group.extend(items)
                self.takes_button.setText(f'Takes ({len(group)})')
                self.takes_button.show()
                if not self.active_job and not QApplication.activeModalWidget() and getattr(self,'last',None) in paths:
                    workbench.review_takes(self)
            self.task(analyze,ready)
        return complete

    def finished(self,x):
        self.update_price();files,result,expected=x;self.note('Completed • Dreamina Direct') if result.get('provider')=='dreamina' else self.note('Completed • Kinovi credits '+str(result.get('creditsUsed','unknown'))) if result.get('provider')=='kinovi' else self.note(('Completed • '+vivix_cost_label(result['pricing_estimate']) if result.get('pricing_estimate') else 'Completed • Vivix provider billing') if result.get('provider')=='vivix' else 'Completed • cost '+str(result.get('usage',{}).get('cost_usd','pending/unknown')))
        if files:
            for f in files:
                try:
                    p=Path(f);item=self.library.add(p,media_kind(p))
                    if item['category']=='Uncategorized':item['category']='Generated Media';self.library.save()
                except Exception as e:self.note('Output saved, library archive failed: '+str(e))
            self.show_media(files[0],expected_audio=expected)
        else:self.note('No downloadable media returned; see JSON manifest.')
        QTimer.singleShot(300,self.refresh_balance)
    def resume(self):
        if self.active_job:return self.note("A job is already active.")
        f,_=QFileDialog.getOpenFileName(self,'Select job manifest',str(job_folder(self.output(),'Pending').parent),'JSON (*.json)')
        if not f:return
        p=Path(f);a=API(self.key)
        try:r0=read_json(p)
        except Exception as e:return self.note(str(e))
        if output_paths(p,r0):return self.note('Already downloaded. Open creation instead.')
        if r0.get('provider')=='dreamina':
            return self.dm_resume(r0,p)
        if r0.get('provider')=='kinovi':return self.kinovi_resume(r0,p)
        if r0.get('provider')=='vivix':
            if not self.vkey:return self.note('Enter Vivix key before resuming.')
            if not r0.get('response',{}).get('job_id'):return self.note('No remote job ID. Check Vivix dashboard before resubmitting.')
            a=Vivix(self.vkey)
            def work(s):
                r0['response']=a.poll(r0['response']['job_id']);write_json(p,r0);return self.finish_vivix(a,r0,p,s)
            self.active_title=r0.get('creation_name','Vivix');self.active_status='Resuming';return self.task(work,self.finished,kind='generation')
        self.active_title=r0.get('creation_name','Recovered creation');self.active_status='Resuming'
        def work(s):
            r=json.loads(p.read_text());result=r.get('response',{});poll=result.get('poll_url') or (r['endpoint']+'/'+result['id'] if result.get('id') else None)
            if not poll:raise ValueError('No recorded remote job ID. Check dashboard before resubmitting.')
            return self.finish_job(a,a.call('GET',poll),r,p,s)
        self.task(work,self.finished,kind="generation")
    def closeEvent(self,e):
        if hasattr(self,"story_page") and not self.story_page.confirm():e.ignore();return
        if self.jobs:e.ignore();self.note('Wait for active request to finish before closing.');return
        for code in list(self.duration_scans):self.stop_duration_scan(code)
        self.reference_preview_timer.stop();self.reference_preview_pool.shutdown(wait=False,cancel_futures=True)
        e.accept()
if __name__=='__main__':
    from studio_caption import set_taskbar_identity
    set_taskbar_identity(diagnostic)
    diagnostic('Requested multimedia backend: '+os.getenv('QT_MEDIA_BACKEND','Qt default'))
    qInstallMessageHandler(lambda mode,context,message:(diagnostic(message), print(message) if sys.stderr is not None else None));app=QApplication(sys.argv);app.setStyle('Fusion');app.setStyleSheet('''
QWidget { background:#171821; color:#e9e8f2; font-size:13px; }
QLabel { padding:3px; }
QLabel#sectionHeading { color:#b8a4ff; font-weight:700; padding-top:7px; }
QLineEdit,QPlainTextEdit,QTextEdit,QListWidget,QTableWidget,QComboBox,QSpinBox,QDoubleSpinBox { background:#222432; border:1px solid #45475d; border-radius:7px; padding:7px; selection-background-color:#655099; selection-color:white; }
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus { border-color:#a48aef; }
QAbstractItemView { background:#222432; alternate-background-color:#292a39; selection-background-color:#655099; selection-color:white; }
QListWidget::item:selected:!active { background:#44385f; color:white; }
QPushButton { background:#7653d1; color:white; border:1px solid #9475e2; border-radius:7px; padding:9px; }
QPushButton:hover { background:#8966e0; border-color:#b8a4ff; }
QPushButton:pressed { background:#6040b5; }
QPushButton:focus { border-color:#d6c8ff; }
QPushButton:checked { background:#554478; border-color:#a48aef; }
QPushButton#generate { background:#7957db; font-weight:bold; font-size:16px; }
QPushButton#generate:hover { background:#906bea; }
QPushButton:disabled,QPushButton#generate:disabled { background:#292a36; color:#77798a; border-color:#393b4b; }
QCheckBox { spacing:7px; }
QCheckBox::indicator { width:16px; height:16px; border:1px solid #77728e; border-radius:4px; background:#222432; }
QCheckBox::indicator:checked { background:#7957db; border:4px solid #b8a4ff; }
QCheckBox::indicator:disabled { background:#292a36; border-color:#45475d; }
QScrollBar:vertical { background:#1c1d28; width:12px; margin:0; }
QScrollBar:horizontal { background:#1c1d28; height:12px; margin:0; }
QScrollBar::handle { background:#56506e; border-radius:5px; min-height:24px; min-width:24px; }
QScrollBar::handle:hover { background:#9475e2; }
QScrollBar::add-line,QScrollBar::sub-line { width:0; height:0; }
QScrollBar::add-page,QScrollBar::sub-page { background:transparent; }
QComboBox::drop-down { border:0; width:24px; background:#353047; border-top-right-radius:6px; border-bottom-right-radius:6px; }
QComboBox QAbstractItemView { border:1px solid #655099; }
QHeaderView::section { background:#353047; color:#e9e8f2; padding:6px; border:0; }
QTabBar::tab { background:#303247; padding:8px 12px; }
QTabBar::tab:selected { background:#655099; color:white; }
QTabWidget::pane { border:1px solid #45475d; }
QToolTip { background:#353047; color:white; border:1px solid #9475e2; }
QSplitter::handle { background:#655099; }
QSplitter::handle:hover { background:#b8a4ff; }
''');w=Window();w.show();sys.exit(studio_updates.finish_update(w,app.exec()))
