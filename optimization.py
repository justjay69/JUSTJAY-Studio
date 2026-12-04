"""Non-destructive reference upload preparation."""
from pathlib import Path
import hashlib, io, os, tempfile
from PIL import Image, ImageOps

def prepare_image(path, cache, limit=10_000_000):
    path=Path(path)
    if path.stat().st_size<=limit:return path
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
    cache=Path(cache);cache.mkdir(parents=True,exist_ok=True)
    stem=f'{digest.hexdigest()}-{limit}-v1'
    for ext in ('.png','.jpg'):
        target=cache/(stem+ext)
        if target.is_file() and 0<target.stat().st_size<=limit:return target
    with Image.open(path) as source:
        if getattr(source,'n_frames',1)>1:raise ValueError('Oversized animated image: resize manually to preserve animation')
        im=ImageOps.exif_transpose(source)
        alpha='A' in im.getbands() or 'transparency' in im.info
        im=im.convert('RGBA' if alpha else 'RGB')
        icc=source.info.get('icc_profile');opts={'icc_profile':icc} if icc else {}
        for _ in range(20):
            formats=[('PNG','.png',{'optimize':True})] if alpha else [('PNG','.png',{'optimize':True}),*[('JPEG','.jpg',{'quality':q,'subsampling':0,'optimize':False}) for q in (95,92,88,82)]]
            for fmt,ext,kw in formats:
                buf=io.BytesIO();im.save(buf,format=fmt,**kw,**opts)
                if buf.tell()<=limit:
                    target=cache/(stem+ext)
                    fd,tmp=tempfile.mkstemp(dir=cache)
                    try:
                        with os.fdopen(fd,'wb') as f:f.write(buf.getvalue())
                        os.replace(tmp,target)
                    finally:Path(tmp).unlink(missing_ok=True)
                    return target
            im=im.resize((max(1,int(im.width*.8)),max(1,int(im.height*.8))),Image.Resampling.LANCZOS)
    raise ValueError('Image could not be optimized within upload limit')
