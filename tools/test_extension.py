"""Offline Premium ranges, overlap analysis and color correction."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import continuation as st
from PIL import Image,ImageStat,ImageChops

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    def sample(name,source):
        path=root/name
        st.execute(['-f','lavfi','-i',source,'-f','lavfi','-i','sine=frequency=440',
                    '-shortest','-c:v','libx264','-crf','12','-c:a','aac',str(path)])
        return path
    original=sample('source.mp4','testsrc2=s=192x108:r=24:d=10')
    stamp=st.stamp(original)
    ref=st.extract(original,root,'video',2,end=6)
    assert abs(st.probe(ref)[0]-2)<.1 and st.probe(ref)[2]
    a=st.inspect(original,True)
    preview=st.inspect(ref,False)
    assert ImageStat.Stat(ImageChops.difference(preview.frames[0],a.frames[96])).mean[0]<4
    assert st.stamp(original)==stamp
    # Six seconds of moving replay followed by new material.
    b=st.inspect(original,False)
    b.frames=b.frames[96:]+b.frames[:96]
    # The fixture has a continuous tone. Keep the visual alignment and flag the audio.
    assert a.sound and b.sound and st.continuation_join(a,b)==(72,72)
    assert st.audio_risk((72,72),st.quiet_limits(a,b))
    a.sound=b.sound=False
    assert st.match(a,b)==(72,72)
    assert st.valid((72,72))
    assert not st.valid((0,361))
    left=sample('warm.mp4','color=c=0x907060:s=192x108:r=24:d=1')
    right=sample('cool.mp4','color=c=0x887474:s=192x108:r=24:d=1')
    x,y=st.inspect(left,True),st.inspect(right,False)
    y.color=st.match_color(x.frames[-1],y.frames[0])
    print('RGB correction',y.color)
    assert y.color[0]>0 and y.color[2]<0
    for edit in [(0,0),(0,0,4),(0,0,0,8,120,50,50)]:
        path=st.render([x,y],[edit],root)
        output=st.inspect(path,True)
        assert output.sound and output.count==48-st.loss(edit)
        err=ImageStat.Stat(ImageChops.difference(output.frames[0],output.frames[-1])).mean
        print(edit,err)
        assert max(err)<6
    assert st.match_color(Image.new('RGB',(144,144)),x.frames[-1])==(0,0,0)
    print('Premium range, long replay, color and audio passed')
