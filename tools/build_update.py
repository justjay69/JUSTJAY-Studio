"""Build an app release or refresh just the guide revision on a clean checkout."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import studio_updates as u

def build_docs(revision):
    u.version(revision)
    docs=u.docs_root()
    names=u.DOC_FILES|{p.relative_to(docs).as_posix() for p in (docs/'Images').glob('*.png')}
    files={}
    for name in sorted(names):
        data=u.doc_path(name).read_bytes()
        if name.endswith('.html'):data=data.replace(b'\r\n',b'\n')
        files[name]={'size':len(data),'sha256':u.doc_hash(name,data)}
    return dict(format=1,version=revision,files=files)

if __name__=='__main__':
    manifest=root/u.MANIFEST
    if len(sys.argv)==3 and sys.argv[1]=='--docs-only':
        meta=json.loads(manifest.read_bytes())
        rev=sys.argv[2]
        if meta.get('docs') and u.version(rev)<=u.version(meta['docs']['version']):
            raise SystemExit('Increase the documentation revision.')
    elif len(sys.argv)==2:
        hashes={}
        for name in sorted(u.FILES):
            data=(root/name).read_bytes().replace(b'\r\n',b'\n')
            compile(data,name,'exec')
            hashes[name]=u.digest(data)
        meta=dict(format=1,version=u.VERSION,notes=sys.argv[1],files=hashes)
        rev=json.loads(manifest.read_bytes()).get('docs',{}).get('version',u.VERSION) if manifest.exists() else u.VERSION
    else:raise SystemExit('Usage: python tools/build_update.py "Release notes" or --docs-only 0.10.12')
    meta['docs']=build_docs(rev)
    raw=(json.dumps(meta,indent=2)+'\n').encode()
    if len(raw)>32768:raise SystemExit('Manifest too large for existing clients.')
    manifest.write_bytes(raw)
