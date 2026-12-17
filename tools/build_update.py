"""Run from a clean checkout after bumping VERSION and checking dependencies."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import studio_updates as u
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python tools/build_update.py "Release notes"')
    hashes={}
    for name in sorted(u.FILES):
        data=(root/name).read_bytes().replace(b'\r\n',b'\n')
        compile(data,name,'exec')
        hashes[name]=u.digest(data)
    meta=dict(format=1,version=u.VERSION,notes=sys.argv[1],files=hashes)
    (root/u.MANIFEST).write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
