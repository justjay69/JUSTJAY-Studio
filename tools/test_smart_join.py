"""Run with python tools/test_smart_join.py."""
from pathlib import Path
import sys, unittest
from unittest.mock import patch
from array import array
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import continuation as c
from PIL import Image, ImageDraw

def frame(x):
    im=Image.new('RGB',(144,144),'black')
    ImageDraw.Draw(im).rectangle((x,0,x+45,143),fill='white')
    return im

def clip(frames,sound=False):
    return c.Clip(Path(__file__),(0,0),sound,(144,144),len(frames),frames,b'')

class SmartJoin(unittest.TestCase):
    def setUp(self):
        self.a=clip([frame(10)]*12+[frame(30)]*8)
        self.b=clip([frame(30)]*2+[frame(60)]*18)

    def test_hold(self):
        self.assertEqual(c.match(self.a,self.b),(7,1))
        self.assertEqual(c.match(self.a,self.b,strategy='Shared frame'),(0,1))
        self.assertEqual(c.match(self.a,self.b,strategy='Motion'),(0,0))

    def test_gesture(self):
        self.a.frames[-2]=frame(70)
        self.assertEqual(c.match(self.a,self.b)[0],0)

    def test_active_sound(self):
        for k in (0,19):
            samples=array('h',[0]*(4000*20))
            samples[k*4000+1]=2400
            self.a.sound=self.b.sound=True
            c._quiet_edge.cache_clear()
            with patch.object(c,'stamp',return_value=(0,0)),patch.object(c,'execute',return_value=samples.tobytes()):
                self.assertEqual(c.match(self.a,self.b)[int(k==0)],0)

    def test_unreadable(self):
        c._quiet_edge.cache_clear()
        self.a.sound=self.b.sound=True
        self.assertEqual(c.match(self.a,self.b),(0,0))

    def test_motion(self):
        seq=[frame(3*i) for i in range(30)]
        self.assertEqual(sum(c.match(clip(seq[:25]),clip(seq[10:]))),15)

    def test_different(self):
        self.assertEqual(c.match(self.a,clip([frame(80)]*15)),(0,0,4))
        self.assertEqual(c.match(self.a,clip([frame(80)]*15),strategy='Nearby'),(0,0))

if __name__=='__main__':unittest.main()
