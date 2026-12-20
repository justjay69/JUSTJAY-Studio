"""Offline checks for profile persistence and reference numbering."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from unittest.mock import Mock
from workspace import Library
from workbench import Cameos,valid,handles

class Profiles(unittest.TestCase):
    def test_names(self):
        self.assertFalse(valid('Image1'))
        self.assertFalse(valid('audio12'))
        self.assertTrue(valid('Jay_2'))
        self.assertEqual(handles('a@jay.com @Jay @jay @Jay_2',{'jay':{},'jay_2':{}}),['jay','jay_2'])

    def test_restore(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            lib=Library(root/'Library')
            assets={}
            for slot,kind in [('primary','Image'),('voice','Audio'),('motion','Video')]:
                f=root/(slot+'.bin')
                f.write_bytes(slot.encode())
                assets[slot]=lib.add(f,kind)['id']
            w=Mock(library=lib,refs=[('Video','Reference',root/'tail.mp4')])
            w.prompt.toPlainText.return_value='@Jay walks. @jay waves.'
            c=Cameos(w)
            c.button=Mock()
            c.save('jay',dict(name='Jay',assets=assets,enabled=list(assets),description=''))
            self.assertEqual(len(w.refs),4)
            saved=c.state()
            c=Cameos(w)
            c.button=Mock()
            c.restore(saved,w.refs)
            prompt=c.compile()
            self.assertIn('@Video2',prompt)
            self.assertIn('@Audio1',prompt)
            self.assertIn('Jay walks. Jay waves.',prompt)
            self.assertEqual(len(w.refs),4)
            c.overrides['jay']=['primary']
            self.assertNotIn('@Audio1',c.compile())
            self.assertEqual(len(w.refs),2)
            w.prompt.toPlainText.return_value=''
            c.sync()
            self.assertEqual(len(w.refs),1)
            self.assertFalse(c.overrides)

if __name__=='__main__':unittest.main()
