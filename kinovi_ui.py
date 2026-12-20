"""Kinovi-specific Studio UI methods. Uses the existing worker and workspace."""
import json, math, os, time, uuid, re
from pathlib import Path
from urllib.parse import urlparse
import keyring
from PySide6.QtCore import QThread, Qt
from PySide6.QtWidgets import QInputDialog, QLineEdit, QMessageBox, QComboBox, QDialog, QVBoxLayout, QPlainTextEdit, QPushButton, QFormLayout, QLabel
from kinovi import Kinovi, SERVICE, build_inputs, public_rates, attach_public_rates
from kinovi_options import valid_value, options_plan, presentation_schema, duration_spec, duration_metadata
from workspace import batch_suffix, write_json, publish_new, save_creation, job_folder, move_job, creation_stem
from optimization import prepare_image

ROOT=Path(__file__).resolve().parent

def check_stop():
    if QThread.currentThread().isInterruptionRequested():raise RuntimeError('Stopped waiting; check Kinovi dashboard or resume the saved task.')

class KinoviUI:
    def kinovi_settings(self):
        k,ok=QInputDialog.getText(self,'Kinovi API key','Stored separately in Windows Credential Manager:',QLineEdit.Password,self.kkey)
        if ok and k.strip():
            keyring.set_password(SERVICE,'api',k.strip());self.kkey=k.strip();self.kinovi_models=[];self.kinovi_contracts={};self.models=[];self.current=None;self.schema={};self.invalidate();self.kinovi_refresh()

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
        mid=m['id'];key=self.kkey;self.kinovi_selected=mid;self.cfg['kinovi_model']=mid;self.kinovi_save();self.star.setText('★' if mid in self.cfg.get('favorites',[]) else '☆');self.info.setText('Loading model contract…')
        def done(d):
            if self.provider!='kinovi' or self.kkey!=key or not self.current or self.current['id']!=mid:return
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
