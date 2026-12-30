"""Check Economy extraction and Story joins locally without provider requests."""
from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import continuation as st
from PIL import Image,ImageChops
from vivix import attach_references

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    left,right=root/'left.mp4',root/'right.mp4'
    def clip(path,start):
        st.execute(['-f','lavfi','-i','testsrc2=size=320x180:rate=24:duration=3',
                    '-vf',f'trim=start_frame={start}:end_frame={start+24},setpts=PTS-STARTPTS',
                    '-c:v','libx264','-crf','0',str(path)])
    clip(left,0)
    clip(right,23)
    frame=st.extract(left,root,'frame')
    first=st.execute(['-i',str(right),'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
    assert Image.open(frame).convert('RGB').tobytes()==first
    job={}
    attach_references(job,[('Image','First frame',frame)],lambda p,k:p.name)
    assert job=={'first_frame_image':frame.name}
    a,b,cut=st.analyze(left,right)
    print('Economy join:',cut)
    assert cut==(0,1)
    take=st.check_take(left,right)
    assert take.edit==cut and take.similarity==100
    assert st.sequence([left,right])[1]==[cut]
    assert st.sequence([left,right],{(str(left),str(right)):(0,0,4)})[1]==[(0,0,4)]
    output=st.render([a,b],[cut],root)
    assert st.inspect(output,True).count==47
    def check(x,y):
        a.frames[-1]=x
        b.frames[0]=y
        return st.match(a,b)
    x=a.frames[-1]
    assert check(x,ImageChops.add(x,Image.new('RGB',x.size,(1,1,1))))==(0,1)
    assert st.overlap(st.match(a,b,100))==4
    changed=x.copy()
    changed.paste('white',(48,48,65,65))
    assert st.overlap(check(x,changed))==4
    assert st.overlap(check(x,ImageChops.offset(x,6,0)))==4
    blank=Image.new('RGB',x.size)
    assert st.overlap(check(blank,blank))==4
    print('Extraction, keyframe, matching, fallback and export passed')
