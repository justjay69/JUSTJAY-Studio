"""Provider integrations for Kinovi and Dreamina. Uses the existing worker and workspace."""
import json, math, os, time, uuid, re
from pathlib import Path
from urllib.parse import urlparse
from PySide6.QtCore import QThread, Qt
from PySide6.QtWidgets import QInputDialog, QLineEdit, QMessageBox, QComboBox, QDialog, QVBoxLayout, QPlainTextEdit, QPushButton, QFormLayout, QLabel
from kinovi import Kinovi, build_inputs, public_rates, attach_public_rates
from kinovi_options import valid_value, options_plan, presentation_schema, duration_spec, duration_metadata
from workspace import batch_suffix, write_json, publish_new, save_creation, job_folder, move_job, creation_stem
from optimization import prepare_image

ROOT=Path(__file__).resolve().parent

def check_stop():
    if QThread.currentThread().isInterruptionRequested():raise RuntimeError('Stopped waiting; check Kinovi dashboard or resume the saved task.')

class KinoviUI:
    def load_kinovi_picker(self):
        """Read the catalog without switching the workspace or loading a contract."""
        if not self.kkey or self.kinovi_models:return
        if any(kind in ('kinovi_refresh','kinovi_picker') for _,kind in self.jobs.values()):return
        if self.provider=='kinovi':
            self.kinovi_refresh()
            return
        key=self.kkey
        def work(status):
            try:models=Kinovi(key).connect().catalog()
            except Exception:return []
            try:return attach_public_rates(models,public_rates())
            except Exception:return models  # Optional pricing must not hide the catalog.
        def done(models):
            if self.kkey==key and self.provider!='kinovi' and not self.kinovi_models:
                self.kinovi_models=models
        self.task(work,done,kind='kinovi_picker')

    def kinovi_refresh(self):
        if not self.kkey:return self.note('Enter your Kinovi API key first.')
        key=self.kkey
        self.info.setText('Loading live Kinovi catalog…')
        def work(status):
            a=Kinovi(key).connect()
            models,account=a.catalog(),a.call('get_account')
            return attach_public_rates(models,public_rates()),account
        def done(x):
            if self.provider!='kinovi' or self.kkey!=key:return
            self.remember_creative_settings()
            self.kinovi_models,self.kinovi_account=x;self.models=self.kinovi_models;self.kinovi_contracts={};self.current=None;self.schema={};self.fields={};self.kinovi_balance_display(self.kinovi_account);self.kinovi_filter()
            self.note(f'Kinovi: loaded {len(self.models)} live models')
        self.task(work,done,kind='kinovi_refresh')

    def kinovi_balance_display(self,d):
        value=next((d[k] for k in ('credits','creditBalance','creditsBalance','balance','availableCredits') if isinstance(d.get(k),(int,float,str))),None)
        self.balance.setText('Kinovi credits: '+str(value if value is not None else 'see account info'))

    def kinovi_refresh_balance(self):
        if not self.kkey:return self.note('Enter your Kinovi API key first.')
        key=self.kkey
        def done(d):
            if self.provider=='kinovi' and self.kkey==key:self.kinovi_account=d;self.kinovi_balance_display(d)
        self.task(lambda s:Kinovi(key).connect().call('get_account'),done)

    def kinovi_filter(self):
        old=self.model.currentData();mid=(old or {}).get('id') or getattr(self,'kinovi_selected',None) or self.cfg.get('kinovi_model');pending=self.pending_restore
        if pending and pending.get('provider')=='kinovi':mid=pending.get('model')
        kind=self.kind.currentText().lower();query=self.search.text().lower().split();sort=self.sort.currentText();fav=self.cfg.get('favorites',[]);recent=self.cfg.get('recent',[])
        rows=[m for m in self.models if (kind=='all' or m['type']==kind) and all(q in (m['id']+' '+str(m['display_name'])).lower() for q in query) and (self.show_hidden.isChecked() or m['id'] not in self.hidden_ids()) and (sort!='Favorites' or m['id'] in fav) and (sort!='Recent' or m['id'] in recent)]
        rows.sort(key=lambda m:str(m['display_name']).lower())
        self.model.blockSignals(True);self.model.clear();ix=-1
        for i,m in enumerate(rows):
            self.model.addItem(str(m['display_name'])+'  |  '+m['id'],m)
            if m['id']==mid:ix=i
        if ix<0 and rows:ix=0
        self.model.setCurrentIndex(ix);self.model.blockSignals(False);self.model_count.setText(f'{len(rows)} of {len(self.models)} live Kinovi models');self.hide_model_button.setEnabled(ix>=0)
        if ix<0:self.remember_creative_settings();self.current=None;self.schema={};self.fields={};self.form.clear();self.info.setText('No matching models. Enter API key or refresh models.');self.invalidate()
        elif not self.current or self.current['id']!=rows[ix]['id'] or not self.schema:self.kinovi_detail()

    def kinovi_detail(self):
        self.remember_creative_settings()
        m=self.model.currentData();self.current=m;self.schema={};self.fields={};self.kinovi_auto_inputs={};self.form.clear();self.invalidate()
        if not m:return
        store=self.catalogs['kinovi'];stamp=store.stamp
        mid=m['id'];key=self.kkey;self.kinovi_selected=mid;self.cfg['kinovi_model']=mid;self.kinovi_save();self.star.setText('★' if mid in self.cfg.get('favorites',[]) else '☆');self.info.setText('Loading model contract…')
        def done(d):
            if self.provider!='kinovi' or self.kkey!=key or not self.current or self.current['id']!=mid:return
            if store.stamp!=stamp:return
            if mid not in self.kinovi_contracts:store.save_detail(mid,d,stamp)
            self.kinovi_contracts[mid]=d;schema=d.get('jsonSchema');self.schema=schema if isinstance(schema,dict) else {};self.form.clear();self.fields={}
            if self.schema.get('type')!='object':self.info.setText('Model listed but no usable JSON Schema; paid submission disabled. See Model info.');self.invalidate();return
            required=set(self.schema.get('required',[]))
            main,extra,auto,hidden=options_plan(self.schema,mid)
            self.kinovi_auto_inputs=auto
            def make_widget(name,label):
                original=self.schema['properties'][name];p=presentation_schema(original)
                typ=p.get('type');default=p.get('default');choices=p.get('enum')
                if choices is None and typ=='boolean':choices=[True,False]
                if label.startswith('Duration'):
                    field=duration_metadata(d,name)
                    choices,complete=duration_spec(original,mid,field)
                    if default is None and isinstance(field,dict):default=field.get('default')
                    w=self.duration_widget(name,original,choices,complete,default,name in required)
                    self.fields[name]=w
                    return w
                if choices is not None:
                    w=QComboBox();w.setFixedWidth(145)
                    w.addItem('Select…' if name in required else 'Provider default',None)
                    for value in choices:
                        if value is None:continue
                        display=('On' if value else 'Off') if isinstance(value,bool) else str(value)
                        w.addItem(display,value)
                    valid_choices=[v for v in choices if v is not None and valid_value(original,v)]
                    if name not in required:valid_choices.append(None)
                    initial=self.creative_initial(mid,name,valid_choices,default)
                    i=w.findData(initial)
                    if i>=0:w.setCurrentIndex(i)
                    w.currentIndexChanged.connect(self.invalidate)
                else:
                    w=QLineEdit();w.setMaximumWidth(180)
                    if typ!='string':w.setProperty('jsonParameter',True)
                    if default is not None:w.setText(str(default) if typ=='string' else json.dumps(default))
                    hint='Random' if label=='Seed' else 'Required' if name in required else 'Provider default'
                    if typ in ('array','object'):hint+=' · JSON'
                    w.setPlaceholderText(hint);w.textChanged.connect(self.invalidate)
                w.setToolTip(str(p.get('description','')));self.fields[name]=w
                return w
            for name,label in main:self.form.addRow(label,make_widget(name,label))
            if extra:
                button=QPushButton('Settings…');button.setFixedWidth(145)
                dialog=QDialog(button);dialog.setWindowTitle('Kinovi additional settings');dialog.setMinimumWidth(340)
                layout=QVBoxLayout(dialog);form=QFormLayout();layout.addLayout(form)
                for name,label in extra:form.addRow(label,make_widget(name,label))
                close=QPushButton('Done');close.clicked.connect(dialog.accept);layout.addWidget(close)
                button.clicked.connect(dialog.exec);self.form.addRow('Optional',button)
            if not main and not extra:
                label=QLabel('Provider defaults');label.setToolTip('No editable creative settings in this model contract.');self.form.addRow('Settings',label)
            from picker import prices
            shown=prices(self,'kinovi',m,None)[0]
            self.info.setText(f'Kinovi · {m["type"].title()} · {shown} · Validate live credits for your settings')
            if self.pending_restore and self.pending_restore.get('provider')=='kinovi' and self.pending_restore.get('model')==mid:
                pending=self.pending_restore;self.pending_restore=None;self.restore_values(pending.get('settings',{}))
            self.invalidate()
        if mid in self.kinovi_contracts:done(self.kinovi_contracts[mid])
        else:self.task(lambda s:Kinovi(key).connect().call('get_model_params',modelId=mid),done)

    def kinovi_info(self):
        d=QDialog(self);d.setWindowTitle('Kinovi model / live parameters and prices');d.resize(850,650);layout=QVBoxLayout(d);edit=QPlainTextEdit(json.dumps({'model':self.current,'contract':self.kinovi_contracts.get((self.current or {}).get('id'))},indent=2));edit.setReadOnly(True);layout.addWidget(edit);b=QPushButton('Close');b.clicked.connect(d.accept);layout.addWidget(b);d.exec()

    def kinovi_prices(self):
        d=QDialog(self);d.setWindowTitle('Kinovi live catalog price variants');d.resize(850,650);layout=QVBoxLayout(d);edit=QPlainTextEdit(json.dumps(self.models,indent=2));edit.setReadOnly(True);layout.addWidget(edit);b=QPushButton('Close');b.clicked.connect(d.accept);layout.addWidget(b);d.exec()

    def kinovi_update_price(self):
        q=self.kinovi_quote;ready=bool(self.current and self.schema and self.kkey and not self.active_job)
        self.qbtn.setText('Validate live credits');self.qbtn.setEnabled(ready and not any(k=='quote' for _,k in self.jobs.values()));self.gen.setEnabled(ready and bool(q))
        self.price.setStyleSheet('font-size:18px;color:#a9e5b9');self.price.setText(f'Kinovi estimate {q["credits"]:g} credits · submission ceiling {q["cap"]} credits' if q else 'Kinovi: validate live credits before generation' if self.kkey else 'Kinovi: enter API key to load all live models')

    def kinovi_get_quote(self):
        if not self.current or not self.schema or not self.kkey:return self.note('Load a model contract first.')
        if self.active_job or any(k=='quote' for _,k in self.jobs.values()):return
        if self.cameos.active() and not self.cameos.review(self,True):return
        self.invalidate();revision=self.revision;key=self.kkey;mid=self.current['id'];schema=self.schema;values={**getattr(self,'kinovi_auto_inputs',{}),**self.values()};refs=list(self.refs);prompt=self.cameos.compile().strip();opt=self.optimize_images.isChecked()
        known={tag.lower() for tag,_,_ in self.prompt.entries}
        if any(t.lower() not in known for t in re.findall(r'@(?:Image|Video|Audio)\d+\b',prompt,re.I)):return QMessageBox.warning(self,'Missing reference','Resolve missing reference tags before quoting.')
        if refs and QMessageBox.question(self,'Upload references','Validate price by uploading the selected reference files to Kinovi temporary storage? No generation is submitted. Links expire in seven days.')!=QMessageBox.Yes:return
        def work(status):
            a=Kinovi(key).connect()
            def upload(path):
                check_stop();status('Uploading Kinovi reference')
                if opt and path.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.heic','.avif'):path=prepare_image(path,ROOT/'UploadCache')
                return a.upload(path)
            inputs=build_inputs(schema,values,prompt,refs,upload,model_id=mid);credits=a.estimate(mid,inputs)
            return {'model':mid,'inputs':inputs,'credits':credits,'cap':math.ceil(credits),'revision':revision,'time':time.monotonic()}
        def done(q):
            if self.provider=='kinovi' and self.kkey==key and self.revision==revision:self.kinovi_quote=q;self.update_price()
        self.task(work,done,kind='quote')

    def kinovi_generate(self):
        q=self.kinovi_quote
        if self.active_job or not q or self.revision!=q['revision']:return
        if time.monotonic()-q['time']>300:self.invalidate();return self.note('Quote expired. Validate live credits again.')
        if QMessageBox.question(self,'Kinovi paid generation',f'Estimated {q["credits"]:g} credits. Maximum at submission: {q["cap"]} credits. Usage-based final charges may differ. Submit now?')!=QMessageBox.Yes:return
        key=self.kkey;out=self.output();date=time.strftime('%Y-%m-%d');name=self.creation_name.text().strip() or q['model'];dest=out/date if self.date_folders.isChecked() else out;base=(self.name_template.text() or '{name}').replace('{name}',name).replace('{model}',q['model']).replace('{date}',date);project=self.project_data();uid=str(uuid.uuid4());self.active_title=name+' • Kinovi';self.active_status='Submitting';self.kinovi_quote=None
        record={'creation_id':uid,'filename_model':q['model'],'provider':'kinovi','creation_name':name,'output_folder':str(dest),'output_root':str(out),'filename_base':base,'request':{'model':q['model'],'inputs':q['inputs'],'prompt':project['prompt'],'maxCredits':q['cap']},'pricing_estimate':{'credits':q['credits']},'project':project,'references':[str(p) for _,_,p in self.refs],'started_at':time.time()}
        def work(status):
            manifest=job_folder(out,'Pending')/(uid+'.json');write_json(manifest,record)
            try:
                a=Kinovi(key).connect();check_stop();record['response']=a.submit(q['model'],q['inputs'],q['cap']);write_json(manifest,record);return self.kinovi_finish(a,record,manifest,status)
            except Exception:
                if manifest.exists():move_job(manifest,record,out,'Interrupted')
                raise
        self.task(work,self.take_callback(project),kind='generation')

    def kinovi_finish(self,a,record,manifest,status):
        tid=record.get('response',{}).get('taskId')
        if not tid:raise RuntimeError('No recorded Kinovi task ID; check dashboard before submitting again.')
        result=record['response']
        while result.get('status') not in ('success','fail'):
            check_stop();status('Generation status: '+str(result.get('status','waiting')))
            for _ in range(5):check_stop();time.sleep(1)
            result=a.poll(tid);result['taskId']=tid;record['response']=result;write_json(manifest,record)
            if result.get('status') not in ('waiting','generating','queued','processing','success','fail'):raise RuntimeError('Unknown Kinovi task state; resume later or inspect dashboard.')
        if result['status']=='fail':raise RuntimeError('Kinovi task failed: '+str(result.get('error')))
        dest=Path(record['output_folder']);dest.mkdir(parents=True,exist_ok=True);stem=creation_stem(dest,record['filename_base'],record);files=[]
        outputs=result.get('output') or []
        if not outputs:raise RuntimeError('Kinovi completed without downloadable assets')
        allowed={'.png','.jpg','.jpeg','.webp','.gif','.avif','.mp4','.mov','.webm','.wav','.mp3','.m4a','.aac','.ogg'}
        try:
            for i,item in enumerate(outputs):
                check_stop();url=item['url'];ext=Path(urlparse(url).path).suffix.lower()
                if ext not in allowed:ext={'image/png':'.png','image/jpeg':'.jpg','video/mp4':'.mp4','audio/wav':'.wav','audio/mpeg':'.mp3','image/webp':'.webp'}.get(item.get('mediaType'))
                if not ext:raise RuntimeError('Unsupported output type: '+str(item.get('mediaType')))
                p=dest/(stem+batch_suffix(i,len(outputs))+ext);tmp=p.with_name(uuid.uuid4().hex+'.part')
                try:a.download(url,tmp);publish_new(tmp,p);files.append(str(p))
                finally:tmp.unlink(missing_ok=True)
            record.update(outputs=files,completed_at=time.time());save_creation(dest/(stem+'.json'),record);manifest.unlink(missing_ok=True)
        except Exception:
            for f in files:Path(f).unlink(missing_ok=True)
            raise
        return files,{**result,'provider':'kinovi'},False

    def kinovi_resume(self,record,path):
        if not self.kkey:return self.note('Enter Kinovi key before resuming.')
        if not record.get('response',{}).get('taskId'):return self.note('No remote Kinovi task ID. Check dashboard before resubmitting.')
        key=self.kkey;self.active_title=record.get('creation_name','Kinovi');self.active_status='Resuming'
        def work(status):
            a=Kinovi(key).connect();tid=record['response']['taskId'];record['response']=a.poll(tid);record['response']['taskId']=tid;write_json(path,record);return self.kinovi_finish(a,record,path,status)
        self.task(work,self.finished,kind='generation')

# Dreamina Direct. Keep provider integrations in the existing updater file set.
import shutil, subprocess, tempfile
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication
from workspace import read_json

def cli(*args):
    exe=Path.home()/('bin/dreamina-canvas.exe' if os.name=='nt' else '.local/bin/dreamina-canvas')
    if not exe.is_file():
        exe=shutil.which('dreamina-canvas',path=os.environ.get('PATH',''))
    if not exe:
        raise FileNotFoundError('Open Studio → Dreamina setup to install the official CLI.')
    try:
        result=subprocess.run([str(exe),'--non-interactive','--format','json',*args],
            capture_output=True,stdin=subprocess.DEVNULL,timeout=330 if args[:2]==('auth','wait') else 150,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        data=json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        raise ValueError('Timed out. Check Dreamina Canvas before trying again.')
    except (ValueError,OSError):
        raise ValueError('Could not run Dreamina or read its JSON. Check Studio → Dreamina setup.')
    if result.returncode or not data.get('ok'):
        if args[:2] in [('auth','login'),('auth','wait')]:raise ValueError('Sign-in incomplete. Retry Dreamina setup.')
        err=data.get('error',{})
        raise ValueError(str(err.get('message','Dreamina command failed.'))+' '+
            ' '.join(str(d.get('detail','')) for d in err.get('diagnostics',[]))[:350])
    return data['data']

def prepare(kind,prompt,refs,ratio,duration,model,resolution=None):
    if not prompt.strip():raise ValueError('Enter a prompt.')
    if '{{' in prompt:raise ValueError('Use Studio @Image1 style tags instead of raw Canvas references.')
    keys=any(role!='Reference' for _,role,_ in refs)
    if keys:
        if kind!='video' or sorted((k,r) for k,r,_ in refs) not in (
                [('Image','First frame')],[('Image','First frame'),('Image','Last frame')]):
            raise ValueError('Use a first image and optional last image alone, or set all roles to Reference.')
        mode='first_last_frame'
    elif kind=='image':
        if any(k!='Image' for k,_,_ in refs):raise ValueError('Use only images for image generation.')
        mode='i2i' if refs else 't2i'
    else:mode='m2v' if refs else 't2v'
    tags={};counts={}
    for k,role,path in refs:
        counts[k]=counts.get(k,0)+1
        tags[f'@{k}{counts[k]}'.lower()]=(role,path)
    pattern=r'@(?:image|video|audio)\d+\b'
    for tag in re.findall(pattern,prompt,flags=re.I):
        if tag.lower() not in tags:raise ValueError('Missing reference '+tag)
    if keys and re.search(pattern,prompt,flags=re.I):
        raise ValueError('Describe the motion without numbered tags. Frame roles set the order.')
    ordered=sorted(tags,key=lambda t:tags[t][0]=='Last frame')
    def command(ids):
        translated=re.sub(pattern,lambda m:'{{res:'+ids[m[0].lower()]+'}}',prompt,flags=re.I)
        args=['node','create',kind,'--title','JUSTJAY Studio','--mode',mode,'--prompt',translated]
        if ratio:args+=['--ratio',ratio]
        if model:args+=['--model',model]
        if resolution:args+=['--resolution',resolution]
        if kind=='video' and duration:args+=['--duration',str(duration)]
        for tag in ordered:args+=['--ref','res:'+ids[tag]]
        return args
    return mode,[(tag,tags[tag][1]) for tag in ordered],command

def submit(plan,send,progress):
    mode,files,command=plan
    for tag,path in files:
        progress('Checking '+path.name)
        cli('resource','upload','--file',str(path),'--dry-run')
    checked=cli(*command({tag:str(uuid.uuid4()) for tag,_ in files}),'--dry-run')
    if not checked.get('dryRun'):raise ValueError('Local verification unavailable.')
    if not send:return f'Local check passed • {mode} • {len(files)} files. No uploads. Model access and limits require Dreamina.',None
    if not cli('auth','status').get('loggedIn'):raise ValueError('Sign in via Studio → Dreamina setup first.')
    progress('Creating a new Dreamina canvas…')
    project=str(uuid.uuid4())
    canvas=cli('canvas','create','JUSTJAY Studio','--project-id',project)
    url=canvas.get('project',canvas).get('webUrl') or ''
    if urlparse(url).scheme!='https' or urlparse(url).hostname!='dreamina.capcut.com':url=None
    try:
        ids={}
        for tag,path in files:
            progress('Uploading '+path.name)
            upload=cli('resource','upload','--file',str(path),'--project-id',project)
            ids[tag]=upload['resourceId']
        progress('Saving draft…')
        saved=cli(*command(ids),'--project-id',project)
    except Exception as e:
        return f'Canvas created. Check it before retrying. Draft unconfirmed. {e}',url
    node=saved['node']
    actual=saved.get('mutation',{}).get('effectiveGeneration') or node.get('generation',{})
    item=dict(project=project,node=node['nodeId'],url=url,kind=node['type'].lower(),
              settings=' · '.join(str(actual[k])+(' s' if k=='durationSeconds' else '') for k in ('model','ratio','resolution','durationSeconds') if actual.get(k)))
    progress('Draft saved. Checking the live price…')
    try:return 'quote',quote(item)
    except Exception as e:return 'Saved draft. Quote unavailable. '+str(e),url

def node_args(t):
    return ['--project-id',t['project'],'--node-id',t['node']]

def quote(t):
    q=cli('node','quote',*node_args(t))
    items=q.get('items') or []
    cap=q.get('totalMaxCredits')
    if (type(cap)!=int or cap<0 or len(items)!=1 or items[0].get('nodeId')!=t['node']
        or items[0].get('error') or items[0].get('generationDiff')
        or q.get('confirmable') is False or not isinstance(q.get('draftVersion'),int)):
        raise ValueError('Could not verify a complete price for these settings. Review the draft in Dreamina.')
    return dict(t,cap=cap,version=q['draftVersion'],subject=q.get('consumptionSubject'))

def run_once(t,record,manifest,progress):
    progress('Rechecking draft and credit limit…')
    if quote(t)!=t:raise ValueError('Price, account or draft changed. Get a new quote.')
    args=node_args(t)
    approval=cli('node','confirm',*args,'--credit-ceiling',str(t['cap']))
    token=approval.get('creditConfirmationToken')
    if not token or approval.get('creditCeiling')!=t['cap'] or approval.get('consumptionSubject')!=t['subject']:
        raise ValueError('Dreamina did not confirm this spending limit. Nothing submitted.')
    ticket={k:t[k] for k in ('project','node','url','kind','cap')}
    ticket['submit']=record['creation_id']
    record['dreamina']=ticket
    record['response']={'status':'Submitting'}
    dm_stop()
    write_json(manifest,record)
    progress('Submitting once to Dreamina…')
    try:
        response=cli('node','run',*args,'--submit-id',ticket['submit'],'--credit-token',token)
        item=response['items'][0]
        if item.get('submitId')!=ticket['submit'] or item.get('error') or str(item.get('state')).lower()!='accepted':
            raise ValueError()
    except Exception:
        raise ValueError('Submission unconfirmed. Use Resume job or inspect the canvas before starting another job.') from None
    return finish_dreamina(record,manifest,progress)

def observe(t,output,record,progress):
    from workspace import publish_new,creation_stem
    result=cli('operation','status',t['submit'],'--project-id',t['project'])
    state=str(result.get('state','unknown')).lower()
    resources=result.get('resources') or []
    if state in ('pending','running','accepted') and not any(str(x.get('state')).lower()=='failed' for x in resources):
        return 'watch',dict(t,state=state)
    if state not in ('succeeded','completed') or len(resources)!=1 or str(resources[0].get('state')).lower()!='succeeded':
        raise ValueError(f'Dreamina status: {state}. Inspect the canvas or check this job again. No automatic retry.')
    rid=resources[0]['resourceId']
    progress('Downloading the completed output…')
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        cli('resource','download',rid,'--project-id',t['project'],'--output',tmp)
        files=[p for p in Path(tmp).iterdir() if p.is_file() and not p.is_symlink() and p.stat().st_size]
        if len(files)!=1:raise ValueError('Unexpected download. Check the original canvas.')
        src=files[0]
        if t['kind']=='video':
            import continuation
            if src.suffix.lower() not in ('.mp4','.mov','.webm') or continuation.probe(src)[0]<=0:
                raise ValueError('Could not verify downloaded video.')
        else:
            from PySide6.QtGui import QImageReader
            if src.suffix.lower() not in ('.png','.jpg','.jpeg','.webp') or not QImageReader(str(src)).canRead():
                raise ValueError('Could not verify downloaded image.')
        target=output/(creation_stem(output,record['filename_base'],record)+src.suffix.lower())
        publish_new(src,target)
    return 'saved',target


def dm_stop():
    if QThread.currentThread().isInterruptionRequested():
        raise RuntimeError('Stopped waiting. If submitted, Dreamina continues. Use Resume job with the Pending JSON.')

def finish_dreamina(record,manifest,progress):
    t=record['dreamina']
    output=Path(record['output_folder'])
    while True:
        dm_stop()
        state,item=observe(t,output,record,progress)
        if state=='saved':
            record.update(outputs=[str(item)],completed_at=time.time(),response={'status':'Completed'})
            write_json(manifest,record)
            save_creation(item.with_suffix('.json'),record)
            manifest.unlink(missing_ok=True)
            return [str(item)],dict(provider='dreamina'),False
        progress('Dreamina • '+item['state'])
        record['response']['status']=item['state']
        write_json(manifest,record)
        for _ in range(8):
            dm_stop()
            time.sleep(1)

def dm_mode(kind,refs):
    if kind=='image':return 'i2i' if refs else 't2i'
    if any(role!='Reference' for _,role,_ in refs):return 'first_last_frame'
    return 'm2v' if refs else 't2v'

def dm_items(kind,rows):
    supported={'t2v','m2v','first_last_frame'} if kind=='video' else {'t2i','i2i'}
    models=[]
    for m in rows:
        key=m.get('model')
        if not key:continue
        modes={v['name']:v for v in m.get('modes',[]) if v.get('name') in supported}
        if m.get('modes') and not modes:continue
        models.append(dict(id='dreamina/'+kind+'/'+key,display_name=m.get('displayName') or key,
                           type=kind,canonical=key,modes=modes))
    return models

def dm_options(mode):
    result={}
    for flag in mode.get('flags',[]):
        key=flag['flag'].lstrip('-')
        if key not in ('ratio','resolution','duration'):continue
        values=flag.get('values') or []
        if key=='duration':
            values=[int(v) for v in values if str(v).isdigit()]
            if not values and 0<flag.get('min',0)<=flag.get('max',0)<=600:
                values=list(range(math.ceil(flag['min']),int(flag['max'])+1,max(1,int(flag.get('step',1)))))
        if values:result[key]=values
    return result

def dm_account():
    data=cli('auth','account')
    return data.get('availableCredits',(data.get('credits') or {}).get('available','unknown'))

def dm_load(progress):
    balance=dm_account()
    models=[]
    errors=[]
    for kind in ('video','image'):
        try:models.extend(dm_items(kind,cli('model','ls','--type',kind,'--refresh')['items']))
        except Exception as exc:errors.append(str(exc))
    if not models:raise ValueError('No supported Dreamina models. '+' '.join(errors))
    return models,balance,errors

class DreaminaUI:
    def dm_account_action(self):
        if self.dm_state=='Sign in':
            self.dm_refresh(login=True)
        else:
            self.dm_setup()

    def dm_account_state(self,state):
        self.dm_state=state
        self.sync_connections()
        self.dm_button.setText(state)
        self.dm_button.setEnabled(state in ('Setup','Sign in','Connected'))
        self.dm_button.setToolTip({
            'Sign in':'Authorize Dreamina in your browser',
            'Connected':'Open Dreamina setup or refresh models',
            'Signing in…':'Complete Dreamina authorization in your browser',
            'Checking…':'Checking your Dreamina session',
        }.get(state,'Open Dreamina setup'))
        self.dm_button.setStyleSheet('color:#7ddcc7;' if state=='Connected' else
                                     'background:#7044ce;color:white;' if state=='Sign in' else '')

    def dm_setup(self):
        box=QMessageBox(self)
        box.setWindowTitle('Connect to Dreamina Direct')
        box.setText('Dreamina uses browser sign-in. No API key is required.')
        box.setInformativeText('Install Dreamina Canvas CLI once using the CLI guide or Copy command in PowerShell. Select Sign in, approve access in your browser, then return here. Studio loads your models automatically. To reopen this window, choose Studio → Dreamina setup.')
        cmd='irm https://dreamina.capcut.com/canvas-cli/install.ps1 | iex'
        box.setDetailedText(cmd)
        guide=box.addButton('CLI guide',QMessageBox.ActionRole)
        copy=box.addButton('Copy command',QMessageBox.ActionRole)
        login=box.addButton('Sign in',QMessageBox.ActionRole)
        refresh=box.addButton('Refresh models',QMessageBox.ActionRole)
        box.addButton(QMessageBox.Close)
        box.exec()
        if box.clickedButton()==guide:
            guide_url='https://dreamina.capcut.com/tools/dreamina-cli'
            if not QDesktopServices.openUrl(QUrl(guide_url)):
                QMessageBox.information(self,'Open in your browser',guide_url)
        elif box.clickedButton()==copy:
            QApplication.clipboard().setText(cmd)
            QMessageBox.information(self,'Dreamina setup','Run this in PowerShell, then return to Studio → Dreamina setup → Sign in.\n\n'+cmd)
        elif box.clickedButton()==login:self.dm_refresh(login=True)
        elif box.clickedButton()==refresh:self.dm_refresh(force=True)

    def dm_refresh(self,login=False,picker=False,force=False):
        if any(k in ('dreamina_refresh','dreamina_picker') for _,k in self.jobs.values()):return
        self.dm_account_state('Signing in…' if login else 'Checking…')
        if self.provider=='dreamina':
            self.balance.setText('Waiting for browser…' if login else 'Loading Dreamina…')
            self.invalidate()
        def work(status):
            state='Sign in' if login else 'Setup'
            try:
                if login:
                    status('Complete Dreamina authorization in your browser.')
                    auth=cli('auth','login')
                    if auth.get('status')=='authorization_required':
                        challenge=auth['challenge']
                        # Some CLI builds return the authorization page instead of launching it.
                        if not (auth.get('browserOpened') or challenge.get('browserOpened')):
                            link=next((challenge.get(k) for k in ('verificationUriComplete','verificationUrlComplete','authorizationUrl','verificationUrl','verificationUri') if challenge.get(k)),None)
                            if link:
                                url=QUrl(link)
                                if url.scheme()!='https' or url.userInfo() or not (url.host()=='capcut.com' or url.host().endswith('.capcut.com')):
                                    raise ValueError('Unexpected sign-in page. Use the official Dreamina CLI guide to connect.')
                                if not QDesktopServices.openUrl(url):
                                    raise ValueError('Could not open the browser. Check your default browser and retry Sign in.')
                        cli('auth','wait','--device-code',challenge['deviceCode'],'--timeout','5m')
                if not cli('auth','status').get('loggedIn'):
                    return 'Sign in',[],None,['Sign in to Dreamina in the header.']
                state='Connected'
                if not (login or force) and self.dm_store.fresh():
                    return state,self.dm_store.rows,dm_account(),[]
                return state,*dm_load(status)
            except FileNotFoundError as exc:return 'Setup',[],None,[str(exc)]
            except Exception as exc:return state,[],None,[str(exc)]
        def done(result):
            state,rows,balance,errors=result
            self.dm_account_state(state)
            store=self.dm_store
            if rows and not errors and rows is not store.rows:
                store.rows,store.stamp=rows,time.time()
                store.save(rows,True,store.stamp)
            elif not rows and state=='Connected' and not login:
                rows=self.dm_models
            elif login or state!='Connected':
                store.rows,store.stamp=[],0
                store.save([],True,0)
            self.dm_models=rows
            self.dm_balance=balance
            self.dm_error=' '.join(errors)
            if self.provider=='dreamina':
                self.balance.setText('Dreamina • '+str(balance)+' credits' if rows else 'Refresh models' if state=='Connected' else 'Dreamina')
                self.dm_filter()
            if errors:
                self.note(self.dm_error)
                if not picker and (login or self.provider!='dreamina'):QMessageBox.warning(self,'Dreamina',self.dm_error)
        self.task(work,done,'dreamina_picker' if picker else 'dreamina_refresh')

    def dm_refresh_balance(self):
        def done(balance):
            self.dm_balance=balance
            if self.provider=='dreamina':self.balance.setText(f'Dreamina • {balance} credits')
        self.task(lambda _:dm_account(),done)

    def dm_filter(self):
        self.models=self.dm_models
        saved=self.dm_restore or {}
        mid=saved.get('model') or self.cfg.get('dm_model')
        self.model.blockSignals(True)
        self.model.clear()
        hidden=self.hidden_ids()
        for m in self.models:
            if m['id'] not in hidden or self.show_hidden.isChecked() or m['id']==saved.get('model'):
                self.model.addItem(m['display_name'],m)
        i=next((i for i in range(self.model.count()) if self.model.itemData(i)['id']==mid),-1)
        if i<0 and not saved and self.model.count():i=0
        self.model.setCurrentIndex(i)
        self.model.blockSignals(False)
        self.dm_detail()
        if self.models:self.dm_restore=None

    def dm_detail(self,*_):
        m=self.model.currentData()
        self.current=m
        self.form.clear()
        self.fields={}
        self.schema={}
        self.dm_active_mode=None
        if not m:
            self.info.setText('Choose a Dreamina model' if self.models else 'Dreamina • Use Studio → Dreamina setup to connect')
            self.info.setToolTip(self.dm_error)
            self.invalidate()
            return
        self.cfg['dm_model']=m['id']
        self.kinovi_save()
        self.dm_fields()
        if self.dm_restore and self.dm_restore.get('model')==m['id']:
            self.restore_values(self.dm_restore.get('settings',{}))
        self.invalidate()

    def dm_fields(self):
        m=self.current
        if not m:return
        mode=dm_mode(m['type'],self.refs)
        if self.dm_active_mode==mode:return
        self.dm_active_mode=mode
        old=self.values() or self.cfg.get('dm_settings',{}).get(m['id'],{})
        self.form.clear()
        self.fields={}
        spec=m['modes'].get(mode,{})
        labels={'t2v':'Text to video','m2v':'Multimodal video','first_last_frame':'First / last frame','i2i':'Image reference','t2i':'Text to image'}
        self.dm_supported=not m['modes'] or mode in m['modes']
        self.info.setText('Dreamina • '+labels[mode]+(' • Live credits' if self.dm_supported else ' unavailable • Change model or references'))
        self.info.setToolTip('Supported modes: '+', '.join(labels[k] for k in m['modes']))
        options=dm_options(spec)
        if not spec.get('flags'):
            options={'ratio':['9:16','16:9','1:1','4:5','3:4']}
            if m['type']=='video':options['duration']=[5,8,10,12,15]
        for key,title,name in [('ratio','Aspect Ratio','aspect_ratio'),('duration','Duration','duration'),('resolution','Resolution','resolution')]:
            choices=options.get(key,[])
            if not choices:continue
            box=QComboBox()
            box.addItem('Model default','')
            for val in choices:box.addItem(str(val)+(' s' if key=='duration' else ''),val)
            default={'aspect_ratio':'9:16','duration':self.cfg.get('duration_preference',10)}.get(name,'')
            box.setCurrentIndex(max(0,box.findData(old.get(name,default))))
            self.fields[name]=box
            self.form.addRow(title,box)
            box.currentIndexChanged.connect(self.dm_change)
        self.invalidate()

    def dm_change(self,*_):
        if self.provider!='dreamina' or not self.current:return
        self.cfg.setdefault('dm_settings',{})[self.current['id']]={k:w.currentData() for k,w in self.fields.items()}
        self.kinovi_save()
        self.invalidate()

    def dm_price(self):
        offer=self.dm_offer
        busy=any(kind in ('dreamina_refresh','quote') for _,kind in self.jobs.values())
        self.qbtn.setText('Get credit quote' if self.dm_models else 'Dreamina setup')
        self.qbtn.setEnabled(not busy and not self.active_job and (not self.dm_models or bool(self.current and self.dm_supported)))
        self.price.setStyleSheet('font-size:16px;color:#a9e5b9')
        self.price.setText(f"Maximum {offer['cap']} Dreamina credits" if offer else
                           'Review a live quote before generation' if self.dm_models else 'Connect your Dreamina account')
        self.gen.setEnabled(bool(offer and not self.active_job and not busy))

    def dm_request(self):
        prompt=self.cameos.compile().strip()
        m=self.current
        v=self.values()
        refs=list(self.refs)
        plan=prepare(m['type'],prompt,refs,v.get('aspect_ratio'),v.get('duration'),m['canonical'],v.get('resolution'))
        spec=m['modes'].get(plan[0],{})
        if m['modes'] and not spec:raise ValueError('Select a model that supports these references.')
        rules=spec.get('references') or {}
        if not rules.get('min',0)<=len(refs)<=rules.get('max',len(refs)):raise ValueError('Reference count outside model limits.')
        for rule in rules.get('types',[]):
            n=sum(k.lower()==rule['mediaType'].lower() for k,_,_ in refs)
            if not rule.get('min',0)<=n<=rule.get('max',n):raise ValueError('Check '+rule['mediaType']+' reference count.')
        fingerprint=(m['id'],prompt,v,[(k,r,str(p),p.stat().st_size,p.stat().st_mtime_ns) for k,r,p in refs])
        return plan,fingerprint

    def dm_get_quote(self):
        if not self.dm_models:return self.dm_setup()
        if not self.current or self.active_job:return
        if self.cameos.active() and not self.cameos.review(self,True):return
        try:plan,key=self.dm_request()
        except Exception as e:return QMessageBox.warning(self,'Dreamina',str(e))
        if QMessageBox.question(self,'Dreamina quote',f'Save the prompt and {len(self.refs)} original reference files to a new Dreamina canvas for a live quote? This does not generate.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        self.invalidate()
        revision=self.revision
        def done(result):
            state,t=result
            self.dm_url=t.get('url') if state=='quote' else t
            if self.provider!='dreamina' or revision!=self.revision:return self.note('Dreamina draft saved. Settings changed, request a fresh quote.')
            if state!='quote':return QMessageBox.warning(self,'Dreamina quote',state)
            self.dm_offer=t
            self.dm_key=key
            self.dm_time=time.monotonic()
            self.note('Dreamina • '+t['settings']+' • maximum '+str(t['cap'])+' credits')
            self.update_price()
        self.task(lambda status:submit(plan,True,status),done,'quote')

    def dm_generate(self):
        t=self.dm_offer
        if not t or self.active_job:return
        try:
            if time.monotonic()-self.dm_time>300 or self.dm_request()[1]!=self.dm_key:
                raise ValueError('Quote expired or inputs changed. Request another quote.')
        except Exception as exc:
            self.invalidate()
            return QMessageBox.warning(self,'Dreamina',str(exc))
        message=f"{self.current['display_name']} • {t['settings']}\nGenerate one {t['kind']} for up to {t['cap']} Dreamina credits?"
        if QMessageBox.question(self,'Approve Dreamina generation',message,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        if self.dm_offer is not t or self.active_job:return
        project=self.project_data()
        model=self.current['canonical']
        name=self.creation_name.text().strip() or 'Dreamina'
        out=self.output()
        day=time.strftime('%Y-%m-%d')
        dest=out/day if self.date_folders.isChecked() else out
        base=(self.name_template.text() or '{name}').replace('{name}',name).replace('{model}',model).replace('{date}',day)
        record=dict(provider='dreamina',creation_id=str(uuid.uuid4()),creation_name=name,filename_model=model,
            output_folder=str(dest),output_root=str(out),filename_base=base,project=project,started_at=time.time(),
            request=dict(model=model,prompt=self.dm_key[1],maxCredits=t['cap']),references=[str(p) for _,_,p in self.refs])
        self.invalidate()
        self.active_title=name+' • Dreamina'
        self.active_status='Submitting'
        def work(status):
            manifest=job_folder(out,'Pending')/(record['creation_id']+'.json')
            return run_once(t,record,manifest,status)
        self.task(work,self.take_callback(project),'generation')

    def dm_open_canvas(self):
        url=getattr(self,'dm_url',None)
        if not url:return QMessageBox.information(self,'Dreamina','Get a Dreamina quote first to open its canvas.')
        QDesktopServices.openUrl(QUrl(url))

    def dm_resume(self,record,manifest):
        ticket=record.get('dreamina',{})
        if not ticket.get('submit') or not ticket.get('project'):return self.note('Missing Dreamina submission ID.')
        self.active_title='Dreamina'
        self.active_status='Checking saved job'
        self.task(lambda status:finish_dreamina(record,manifest,status),self.finished,'generation')
