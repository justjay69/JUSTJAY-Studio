"""Check a versioned GitHub manifest and install verified Studio modules and documentation."""
from pathlib import Path
from datetime import datetime
import hashlib, json, os, queue, re, shutil, subprocess, sys, tempfile, threading
import requests

VERSION = '0.10.11'
ROOT = Path(__file__).resolve().parent
REPO = 'justjay69/JUSTJAY-Studio'
MANIFEST = 'studio-update.json'
FILES = {n+'.py' for n in ('alpha_ui continuation creative_defaults duration_settings export_media kinovi kinovi_options kinovi_ui modern_ui optimization picker reference_thumbnails spending studio studio_caption studio_updates thumbnails vivix vivix_pricing workbench workspace').split()}

def digest(data):
    return hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()

def version(value):
    if not isinstance(value,str) or not re.fullmatch(r'[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}',value):
        raise ValueError('Unrecognized Studio version.')
    return tuple(map(int,value.split('.')))

def download(url,limit):
    with requests.get(url,timeout=(5,12),stream=True,allow_redirects=False,
                      headers={'User-Agent':'JUSTJAY-Studio/'+VERSION}) as response:
        if response.status_code!=200:
            raise RuntimeError(f'GitHub returned HTTP {response.status_code}. Please try again later.')
        data=bytearray()
        for block in response.iter_content(65536):
            data.extend(block)
            if len(data)>limit:raise ValueError('Update exceeds size limit.')
        return bytes(data)

DOC_FILES={'User-Guide.html','User-Manual.pdf','Quick-Start.pdf'}
DOC_INDEX='docs-update.json'

def docs_root():
    return ROOT/'Docs' if (ROOT/'Docs').exists() or not (ROOT/'DOCS').exists() else ROOT/'DOCS'

def doc_path(name):
    if name not in DOC_FILES|{DOC_INDEX} and not re.fullmatch(r'Images/[A-Za-z0-9][A-Za-z0-9_-]{0,120}\.png',name):
        raise ValueError('Invalid documentation path.')
    root=docs_root()
    target=root/name
    for path in (root,target.parent,target):
        if path.is_symlink() or (path.exists() and getattr(path.stat(),'st_file_attributes',0)&1024):
            raise ValueError('Cannot update linked documentation files.')
    return target

def doc_hash(name,data):
    if name.endswith('.html'):return digest(data)
    return hashlib.sha256(data).hexdigest()

def docs_changes(base,meta):
    from concurrent.futures import ThreadPoolExecutor
    if meta.get('format')!=1:raise ValueError('Unknown guide format.')
    revision=version(meta['version'])
    files=meta['files']
    if not DOC_FILES<=set(files) or len(files)>200 or DOC_INDEX in files:
        raise ValueError('Incomplete guide manifest.')
    marker=doc_path(DOC_INDEX)
    raw=(json.dumps(meta,indent=2)+'\n').encode()
    old=marker.read_bytes() if marker.exists() else b''
    try:
        if old and version(json.loads(old)['version'])>revision:return {}
    except (KeyError,TypeError,ValueError):pass
    pending=[]
    total=0
    for name,entry in files.items():
        target=doc_path(name)
        size=entry['size']
        if type(size)!=int or not 0<size<=24000000 or not re.fullmatch('[0-9a-f]{64}',entry['sha256']):
            raise ValueError('Invalid documentation file metadata.')
        total+=size
        if total>64000000:raise ValueError('Documentation exceeds size limit.')
        if target.is_file() and target.stat().st_size<=24000000 and doc_hash(name,target.read_bytes())==entry['sha256']:continue
        pending.append(name)
    def fetch(name):
        entry=files[name]
        data=download(base+'DOCS/'+name,entry['size']+65536)
        if doc_hash(name,data)!=entry['sha256']:raise ValueError('Checksum failed for '+name)
        return name,data
    # Fetch from one pinned revision. Only the UI thread commits the verified batch.
    with ThreadPoolExecutor(max_workers=4) as pool:
        changes=dict(pool.map(fetch,sorted(pending,key=lambda name:name.endswith('.html'))))
    if changes or old.replace(b'\r\n',b'\n')!=raw:changes[DOC_INDEX]=raw
    return changes

def install_docs(changes):
    if not changes:return
    backup=ROOT/'UpdateBackups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')/'Docs'
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='.docs-stage-') as folder:
        stage=Path(folder)
        for name,data in changes.items():
            target=doc_path(name)
            target.parent.mkdir(parents=True,exist_ok=True)
            (stage/name).parent.mkdir(parents=True,exist_ok=True)
            (stage/name).write_bytes(data)
            if target.exists():
                (backup/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(target,backup/name)
        done=[]
        try:
            for name in changes:
                os.replace(stage/name,doc_path(name))
                done.append(name)
        except Exception:
            failed=[]
            for name in reversed(done):
                try:
                    if (backup/name).exists():shutil.copy2(backup/name,doc_path(name))
                    else:doc_path(name).unlink(missing_ok=True)
                except OSError:failed.append(name)
            if failed:raise RuntimeError('Restore files from '+str(backup)+': '+', '.join(failed))
            raise

def check():
    sha=download('https://api.github.com/repos/'+REPO+'/git/ref/heads/main',16384)
    commit=json.loads(sha)['object']['sha']
    if not re.fullmatch('[0-9a-f]{40}',commit):raise ValueError('Invalid release identifier.')
    base=f'https://raw.githubusercontent.com/{REPO}/{commit}/'
    raw=download(base+MANIFEST,32768)
    meta=json.loads(raw)
    if version(meta['version'])<version(VERSION):return None
    if version(meta['version'])==version(VERSION):
        docs=meta.get('docs')
        if not docs:return None
        return {'version':docs['version'],'changes':docs_changes(base,docs)}
    hashes=meta['files']
    if meta.get('format')!=1 or set(hashes)!=FILES or not all(re.fullmatch('[0-9a-f]{64}',v) for v in hashes.values()):
        raise ValueError('This release requires a full Studio installation. See the GitHub README.')
    return base,raw,meta

def prepare(release):
    base,raw,meta=release
    changes={}
    for name,expected in meta['files'].items():
        target=ROOT/name
        if target.is_symlink():raise ValueError('Cannot replace a symbolic link.')
        existing=target.read_bytes() if target.exists() else None
        if existing is not None and digest(existing)==expected:continue
        data=download(base+name,2000000)
        if digest(data)!=expected:raise ValueError('Checksum failed for '+name)
        compile(data,name,'exec')
        changes[name]=data
    if 'studio_updates.py' not in changes:raise ValueError('Missing version change.')
    changes[MANIFEST]=raw
    return changes

def install(changes):
    if not changes or not set(changes)<=FILES|{MANIFEST}:raise ValueError('Invalid update files.')
    backup=ROOT/'UpdateBackups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='.studio-stage-') as stage:
        stage=Path(stage)
        for name,data in changes.items():
            target=ROOT/name
            if target.is_symlink():raise ValueError('Cannot replace a symbolic link.')
            if target.exists():shutil.copy2(target,backup/name)
            (stage/name).write_bytes(data)
        applied=[]
        try:
            for name in changes:
                os.replace(stage/name,ROOT/name)
                applied.append(name)
            subprocess.Popen([sys.executable,str(ROOT/'studio.py')],cwd=ROOT)
        except Exception:
            failed=[]
            for name in reversed(applied):
                try:
                    if (backup/name).exists():shutil.copy2(backup/name,ROOT/name)
                    else:(ROOT/name).unlink(missing_ok=True)
                except OSError:failed.append(name)
            if failed:raise RuntimeError('Restore these files manually from '+str(backup)+': '+', '.join(failed))
            raise

def attach(o,menu):
    from PySide6.QtCore import QTimer,Qt
    from PySide6.QtWidgets import QApplication,QMessageBox
    menu.addSeparator()
    manual=menu.addAction('Check for updates…')
    automatic=menu.addAction('Check for updates on startup')
    automatic.setCheckable(True)
    automatic.setChecked(o.cfg.get('check_updates_on_startup',True))
    def preference(value):
        o.cfg['check_updates_on_startup']=value
        o.kinovi_save()
    automatic.toggled.connect(preference)
    results=queue.Queue()
    poll=QTimer(o)
    poll.setInterval(250)
    o.pending_update=None
    def start(fn,action,silent=False):
        if poll.isActive():return
        manual.setEnabled(False)
        manual.setText('Checking…' if action=='check' else 'Downloading…')
        def worker():
            try:results.put((action,silent,fn(),None))
            except Exception as e:results.put((action,silent,None,str(e)))
        poll.start()
        threading.Thread(target=worker,daemon=True).start()
    def receive():
        if results.empty() or QApplication.activeModalWidget() or QApplication.activePopupWidget():return
        if o.jobs and o.isEnabled():return
        action,silent,data,error=results.get_nowait()
        poll.stop()
        manual.setEnabled(True)
        manual.setText('Check for updates…')
        if action=='install':
            o.setEnabled(True)
            o.statusBar().clearMessage()
        if error:
            if not silent:QMessageBox.warning(o,'Studio updates',error)
            return
        if action=='check':
            if silent and not automatic.isChecked():return
            if isinstance(data,dict):
                try:install_docs(data['changes'])
                except Exception as exc:
                    message='Could not refresh the guide. Close open PDFs and check again.'
                    if silent:o.statusBar().showMessage(message,12000)
                    else:QMessageBox.warning(o,'Studio documentation',message+'\n'+str(exc))
                    return
                changed=bool(data['changes'])
                msg='Studio '+VERSION+' Alpha is up to date. Documentation '+data['version']+(' updated.' if changed else ' is up to date.')
                if not silent:QMessageBox.information(o,'Studio updates',msg)
                elif changed:o.statusBar().showMessage(msg,9000)
                return
            if data is None:
                if not silent:QMessageBox.information(o,'Studio updates','Studio '+VERSION+' Alpha is up to date.')
                return
            meta=data[2]
            box=QMessageBox(o)
            box.setWindowTitle('Studio update available')
            box.setTextFormat(Qt.PlainText)
            box.setText('JUSTJAY Studio '+meta['version']+' Alpha is available')
            box.setInformativeText(str(meta.get('notes',''))[:550]+'\n\nInstalled version '+VERSION+' Alpha. Save your project and close other Studio instances first. Restarting discards unsaved edits.')
            accept=box.addButton('Update and restart',QMessageBox.AcceptRole)
            later=box.addButton('Later',QMessageBox.RejectRole)
            box.setDefaultButton(later)
            box.exec()
            if box.clickedButton()!=accept:return
            if o.jobs:
                QMessageBox.information(o,'Studio busy','Wait for current jobs to finish, then check again.')
                return
            o.setEnabled(False)
            o.statusBar().showMessage('Downloading and verifying Studio update…')
            start(lambda:prepare(data),'install')
        else:
            if o.jobs:
                QMessageBox.information(o,'Studio busy','Update postponed. Check again after jobs finish.')
                return
            o.pending_update=data
            if not o.close():o.pending_update=None
    poll.timeout.connect(receive)
    manual.triggered.connect(lambda *_:start(check,'check'))
    QTimer.singleShot(3000,o,lambda:automatic.isChecked() and o.isVisible() and start(check,'check',True))

def finish_update(o,code):
    if o.pending_update and not o.jobs:
        try:install(o.pending_update)
        except Exception as exc:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(None,'Studio update failed',str(exc)+'\nCheck UpdateBackups before restarting Studio.')
            return 1
    return code
