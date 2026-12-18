"""Non-destructive local media export."""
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
