"""Local workspace storage; no network access."""
import json, hashlib, shutil, uuid, os, sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone

def write_json(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8');tmp.replace(path)
    finally: tmp.unlink(missing_ok=True)

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

class Library:
    def __init__(self,root):
        self.root=Path(root);self.index=self.root/'library.json'
        self.items=read_json(self.index) if self.index.exists() else []
    def save(self):write_json(self.index,self.items)
    def path(self,item):return self.root/item['file']
    def set_trashed(self, items, trashed):
        previous=[(a, a.get('trashed')) for a in items]
        for a in items:a['trashed']=bool(trashed)
        try:self.save()
        except Exception:
            for a,v in previous:
                if v is None:a.pop('trashed',None)
                else:a['trashed']=v
            raise
    def purge(self, item):
        if not item.get('trashed'):raise ValueError('Only Trash assets can be permanently deleted')
        p=self.path(item)
        # Never delete external files, symlinks or arbitrary index paths.
        folder=self.root/(item['kind']+'s')
        if item['kind'] not in ('Image','Video','Audio') or p.parent.resolve()!=folder.resolve() or folder.resolve().parent!=self.root.resolve() or p.is_symlink() or not p.name.startswith(item['id'][:20]+'.'):
            raise ValueError('Unsafe library path; file was not deleted')
        if any(a is not item and self.path(a).resolve()==p.resolve() for a in self.items):raise ValueError('File is shared by another library entry')
        p.unlink(missing_ok=True)
        self.items.remove(item)
        try:self.save()
        except Exception:self.items.append(item);raise
    def size(self, items):
        total=0
        for a in items:
            try:total+=self.path(a).stat().st_size
            except OSError:pass
        return total

    def resolve(self,entry):
        item=next((a for a in self.items if a['id']==entry.get('library_id')),None)
        if item and self.path(item).is_file():return self.path(item)
        p=Path(entry['path'])
        if p.is_file():return p
        # Legacy filename matches are not proof of identity; leave for manual relink.
        return p
    def import_media(self,parent,paths,kind_for,refresh):
        from PySide6.QtCore import Qt,QTimer
        from PySide6.QtWidgets import QDialog,QVBoxLayout,QLabel,QProgressBar,QPushButton,QMessageBox
        from concurrent.futures import ThreadPoolExecutor,CancelledError
        from threading import Event
        import tempfile
        paths=list(map(Path,paths))
        if not paths:return
        stop=Event()
        class Meter(QDialog):
            def reject(self):
                stop.set()
                cancel.setEnabled(False)
                cancel.setText('Stopping…')
        dialog=Meter(parent)
        dialog.setWindowTitle('Importing media')
        dialog.setFixedWidth(460)
        layout=QVBoxLayout(dialog)
        heading=QLabel()
        name=QLabel()
        name.setTextFormat(Qt.PlainText)
        bar=QProgressBar()
        bar.setRange(0,1000)
        bar.setAlignment(Qt.AlignCenter)
        bar.setStyleSheet("QProgressBar {border:1px solid #51476e;border-radius:6px;background:#141522;color:white;height:24px;} QProgressBar::chunk {background:#7144c9;border-radius:5px;}")
        cancel=QPushButton('Cancel')
        cancel.clicked.connect(dialog.reject)
        for widget in (heading,name,bar,cancel):layout.addWidget(widget)
        errors=[]
        self.root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.root,prefix='.import-') as folder, ThreadPoolExecutor(max_workers=1) as pool:
            tmp=Path(folder)/'media.part'
            fraction=0.0
            def stage(p):
                nonlocal fraction
                kind=kind_for(p)
                size=p.stat().st_size
                h=hashlib.sha256()
                with p.open('rb') as source,tmp.open('wb') as dest:
                    for chunk in iter(lambda:source.read(1024*1024),b''):
                        if stop.is_set():raise CancelledError
                        dest.write(chunk)
                        h.update(chunk)
                        fraction=min(.99,dest.tell()/max(1,size))
                info=p.stat()
                os.utime(tmp,ns=(info.st_atime_ns,info.st_mtime_ns))
                return kind,h.hexdigest()
            i=0
            job=None
            def advance():
                nonlocal i,job,fraction
                if job is not None and job.done():
                    try:
                        kind,digest=job.result()
                        if not stop.is_set():
                            self.add(paths[i],kind,prepared=(digest,tmp))
                    except CancelledError:pass
                    except Exception as exc:errors.append(f'{paths[i].name} — {exc}')
                    job=None
                    i+=1
                if job is None:
                    if stop.is_set() or i==len(paths):
                        timer.stop()
                        if not stop.is_set():bar.setValue(1000)
                        heading.setText('Refreshing Media Library…')
                        name.clear()
                        cancel.setEnabled(False)
                        def finish():
                            try:refresh()
                            finally:dialog.accept()
                        QTimer.singleShot(30,finish)
                        return
                    p=paths[i]
                    heading.setText(f'Importing file {i+1} of {len(paths)}')
                    name.setText(name.fontMetrics().elidedText(p.name,Qt.ElideMiddle,410))
                    name.setToolTip(p.name)
                    fraction=0.0
                    job=pool.submit(stage,p)
                bar.setValue(int(1000*(i+fraction)/len(paths)))
            timer=QTimer(dialog)
            timer.timeout.connect(advance)
            timer.start(20)
            advance()
            dialog.exec()
            timer.stop()
        if errors:
            box=QMessageBox(parent)
            box.setWindowTitle('Media Library')
            box.setText(f'{len(errors)} file(s) could not be imported.')
            box.setDetailedText(chr(10).join(errors))
            box.exec()
        dialog.deleteLater()

    def add(self,path,kind,prepared=None):
        path=Path(path)
        if prepared is None:
            h=hashlib.sha256()
            with path.open('rb') as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
            digest=h.hexdigest()
        else:digest,tmp=prepared
        def store(target):
            if prepared is None:shutil.copy2(path,target)
            else:os.replace(tmp,target)
        for item in self.items:
            if item['id']==digest:
                if not self.path(item).exists():
                    self.path(item).parent.mkdir(parents=True,exist_ok=True);store(self.path(item))
                if item.get('trashed'):
                    self.set_trashed([item],False)
                return item
        dest=Path(kind+'s')/(digest[:20]+path.suffix.lower());target=self.root/dest;target.parent.mkdir(parents=True,exist_ok=True)
        if path.resolve()!=target.resolve():store(target)
        item=dict(id=digest,file=dest.as_posix(),name=path.stem,original=path.name,kind=kind,category='Uncategorized',description='',favorite=False,created=datetime.now(timezone.utc).isoformat());self.items.append(item)
        try:self.save()
        except Exception:self.items.pop();raise
        return item

def output_paths(manifest, record):
    manifest=Path(manifest)
    result=[]
    for value in record.get('outputs',[]):
        if not isinstance(value,str):continue
        p=Path(value)
        for candidate in (p,manifest.parent/p.name):
            if candidate.is_file():
                result.append(candidate.resolve());break
    return result

def find_manifest(media, output_folder):
    media=Path(media).resolve()
    folders=list(dict.fromkeys([media.parent,Path(output_folder).resolve()]))
    matches=[]
    for folder in folders:
        for p in folder.rglob('*.json'):
            try:
                record=read_json(p)
                if 'request' in record and media in output_paths(p,record):matches.append(p.resolve())
            except (OSError,ValueError,TypeError,AttributeError):continue
    matches=list(dict.fromkeys(matches))
    return matches[0] if len(matches)==1 else None

import re

def safe_name(value,limit=100):
    value=re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(value)).strip(' .')[:limit].rstrip(' .')
    return value or 'Creation'

NUMBER_DB = Path(__file__).resolve().with_name('creation_numbers.sqlite3')

def local_stamp():
    return datetime.now().strftime('%y%j_%H%M%S')

def creation_stem(folder, name, record):
    """Reserve a local timestamped name across Studio processes and output folders."""
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    model=record.get('filename_model') or (record.get('project') or {}).get('model') or (record.get('request') or {}).get('model')
    base=safe_name(name)
    if model:
        label=safe_name(model)
        if not re.search(r'(?<![a-z0-9])'+re.escape(label)+r'(?![a-z0-9])',base,re.I):
            prefix=base[:max(0,99-len(label))].rstrip(' ._')
            base=prefix+'_'+label if prefix else label
    stamp=local_stamp()
    prefix=f'{base}_{stamp}'
    existing={p.name.casefold() for p in folder.iterdir() if p.name.casefold().startswith(prefix.casefold())}
    # Keep the old six-digit ledger intact. A single transaction protects simultaneous exports.
    with closing(sqlite3.connect(str(NUMBER_DB),timeout=10)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS reserved_names (stem TEXT PRIMARY KEY)')
        index=1
        while True:
            suffix='' if index==1 else f'_{index:02d}'
            stem=prefix+suffix
            key=stem.casefold()
            index+=1
            if any(n.startswith((key+'.',key+'_')) for n in existing):continue
            if db.execute('INSERT OR IGNORE INTO reserved_names VALUES (?)',(key,)).rowcount:
                break
    record.setdefault('creation_id',str(uuid.uuid4()))
    record.pop('filename_number',None)
    record['filename_stamp']=stamp+suffix
    return stem

def batch_suffix(index,count):
    # Keep batch members distinct from same-second collisions, including item 10.
    return f'_item{index+1:02d}' if count>1 else ''

def publish_new(tmp, target):
    """Commit a finished file without replacing an existing destination."""
    if os.name=='nt':
        tmp.rename(target)  # Windows fails if the destination already exists.
    else:
        os.link(tmp,target)
        tmp.unlink()

def save_creation(target, record):
    tmp=target.with_name(target.name+'.'+uuid.uuid4().hex+'.part')
    try:
        tmp.write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf-8')
        publish_new(tmp,target)
    finally:
        tmp.unlink(missing_ok=True)

def job_folder(root,state):
    p=Path(root)/'Jobs'/state;p.mkdir(parents=True,exist_ok=True);return p

def move_job(path,record,root,state):
    target=job_folder(root,state)/Path(path).name
    write_json(target,record)
    if Path(path)!=target:Path(path).unlink(missing_ok=True)
    return target

def copy_creation(manifest,folder,name,rename=False):
    manifest=Path(manifest);record=read_json(manifest);files=output_paths(manifest,record)
    if not files or len(files)!=len(record.get('outputs',[])):raise ValueError('Missing output files')
    folder=Path(folder);stem=creation_stem(folder,name,record);created=[]
    try:
        for i,src in enumerate(files):
            dst=folder/(stem+batch_suffix(i,len(files))+src.suffix)
            with src.open('rb') as source, dst.open('xb') as output:
                created.append(dst)
                shutil.copyfileobj(source,output)
            shutil.copystat(src,dst)
        record['outputs']=[str(p.resolve()) for p in created];record['creation_name']=name
        if isinstance(record.get('project'),dict):record['project']['creation_name']=name
        target=folder/(stem+'.json');save_creation(target,record)
    except Exception:
        for p in created:p.unlink(missing_ok=True)
        raise
    if rename:
        for p in files:p.unlink()
        manifest.unlink()
    return target
