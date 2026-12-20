"""Offline checks for the Story-only gate and local continuity scores."""
import unittest, sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
import continuation as st
from studio import Window

class Takes(unittest.TestCase):
    def test_scoring(self):
        frames=[Image.new('L',(16,16),n*15) for n in range(12)]
        def clip(images):return SimpleNamespace(path=Path('clip.mp4'),stamp=(1,2),frames=images)
        a=clip(frames)
        with patch.object(st,'analyze',return_value=(a,clip([frames[0]]*12),(0,0,4))):
            fade=st.check_take(None,None)
        with patch.object(st,'analyze',return_value=(a,a,(4,8))):
            match=st.check_take(None,None)
        self.assertEqual(fade.motion,0)
        self.assertEqual(match.motion,100)
        self.assertGreater(match.rank(),fade.rank())
        self.assertEqual(st.loss(match.edit),12)

    def test_only_active_story(self):
        anchor=('Video','Reference',Path('tail.mp4'))
        w=SimpleNamespace(finished=Mock(),take_reference=None,refs=[anchor],story_ready=Mock(return_value=False))
        self.assertIs(Window.take_callback(w,{}),w.finished)
        w.story_ready.assert_not_called()
        w.take_reference=anchor
        self.assertIs(Window.take_callback(w,{}),w.finished)
        w.story_ready.return_value=True
        w.take_clip=SimpleNamespace(path=Path('source.mp4'))
        w.take_list=[]
        done=Window.take_callback(w,{})
        self.assertIsNot(done,w.finished)
        w.take_list=[]
        done((['result.mp4'],{},False))
        w.finished.assert_called_once()
        w.refs=[]
        self.assertIs(Window.take_callback(w,{}),w.finished)

if __name__=='__main__':unittest.main()
