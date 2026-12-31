"""Exercise automatic color decisions without media files."""
from test_smart_join import clip,frame
from PIL import Image
import continuation as st

base=frame(30).point(lambda n:40+n//2)
bright=st.corrected(base,(8,9,10))
a=clip([base]*20)
b=clip([bright]*20)
zero=(0,0,0)
edit,color=st.suggest_join(a,b)
assert st.mode(edit)=='Seamless' and color==(-7,-8,-9)
assert a.color==b.color==zero and b.frames[0] is bright
assert st.suggest_join(a,b,auto_color=False)[1]==zero
assert st.suggest_join(b,a)[1]==(8,9,10)
changed=bright.copy()
changed.paste((220,220,220),(0,0,12,12))
assert st.suggest_join(a,clip([changed]*20))[1]==zero
assert st.suggest_join(clip([Image.new('RGB',base.size,'gray')]*20),
                       clip([Image.new('RGB',base.size,'#909090')]*20))[1]==zero
b.color=color
assert st.suggest_join(b,clip([bright]*20))[1]==color
print('Color matching, prior correction, opt-out and mismatch checks passed')
