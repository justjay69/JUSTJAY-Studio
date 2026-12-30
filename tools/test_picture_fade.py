"""FFmpeg regression for continuation joins with sound at both edges."""
from pathlib import Path
import tempfile,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import continuation as st

def pcm(path):
    return st.execute(['-i',str(path),'-map','0:a:0','-f','s16le','-'])

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    clips=[]
    for color,hz in [('black',440),('white',880),('red',660)]:
        path=root/(color+'.mp4')
        st.execute(['-f','lavfi','-i',f'color={color}:s=192x108:r=24:d=1.5',
                    '-f','lavfi','-i',f'sine=frequency={hz}:duration=1.5:sample_rate=48000',
                    '-c:v','libx264','-c:a','aac',str(path)])
        clips.append(st.inspect(path,False))
    a,b,c=clips
    assert st.match(a,b)==(0,0)
    fade=st.PICTURE_FADE
    assert st.check_take(a.path,b.path).edit==fade
    assert st.valid(list(fade)) and st.loss(fade)==0 and not st.valid((0,0,0,9))
    assert st.continuation_join(a,b,strategy='Nearby')==(0,0)
    audio=pcm(st.render(clips,[(0,0),(0,0)],root))
    out=st.render(clips,[fade,fade],root)
    assert pcm(out)==audio
    movie=st.inspect(out,True)
    print('Frames',movie.count)
    assert movie.count==108
    samples=[f.getpixel((80,80))[0] for f in movie.frames[33:40]]
    print('Boundary pixels',samples)
    assert samples[0]<5 and samples[-1]>250 and 90<samples[3]<165
    for cuts in ([fade,(0,0,4)],[(0,0,4),fade]):
        assert st.inspect(st.render(clips,cuts,root),True).count==104
    preview=st.render(clips,[fade,fade],root,True,0)
    assert st.inspect(preview,False).count==72
    print('Picture fades preserve full audio, timing and mixed transitions.')
