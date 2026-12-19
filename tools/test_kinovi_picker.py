"""Offline picker integration with delayed catalog responses."""
import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication,QDialog,QWidget,QComboBox,QPushButton,QTreeWidget,QLabel
from PySide6.QtTest import QTest
from kinovi_ui import KinoviUI
import alpha_ui,studio

class Workspace(QWidget,KinoviUI):
    def task(self,fn,done,kind):
        self.jobs[fn]=(done,kind)
    def complete(self):
        fn=next(iter(self.jobs))
        done,kind=self.jobs.pop(fn)
        done(fn(None))
        QTest.qWait(450)

class Catalog(unittest.TestCase):
    def test_background(self):
        app=QApplication.instance() or QApplication([])
        o=Workspace()
        o.resize(1400,900)
        o.mode,o.audio_filter,o.model=QComboBox(),QComboBox(),QComboBox()
        o.mode.addItem('All modes')
        o.audio_filter.addItem('All audio')
        o.provider='mart'
        o.models=o.mart_models=[dict(id='one',type='image')]
        o.kinovi_models=[]
        o.hidden_ids=lambda:set()
        o.cfg={'model_picker_type':'Video'}
        o.jobs={}
        o.model_cache={}
        o.kkey=''
        def exercise(d):
            d.show()
            app.processEvents()
            scope=next(w for w in d.findChildren(QComboBox) if w.findData('kinovi')>=0)
            tree=d.findChild(QTreeWidget)
            retry=next(w for w in d.findChildren(QPushButton) if w.text()=='Retry Kinovi')
            scope.setCurrentText('Kinovi AI')
            self.assertFalse(o.jobs)
            self.assertTrue(any('API key' in label.text() for label in d.findChildren(QLabel)))
            o.kkey='fake'
            scope.setCurrentText('All loaded providers')
            scope.setCurrentText('Kinovi AI')
            self.assertEqual(len(o.jobs),1)
            self.assertTrue(any('Loading Kinovi' in label.text() for label in d.findChildren(QLabel)))
            o.complete()
            self.assertTrue(retry.isVisible())
            retry.click()
            o.complete()
            self.assertFalse(retry.isVisible())
            self.assertEqual(tree.topLevelItemCount(),1)
            self.assertEqual(tree.currentItem().text(0),'Demo')
            self.assertEqual(tree.currentItem().text(3),'From $0.01/s')
            self.assertEqual(o.provider,'mart')
            self.assertIs(o.models,o.mart_models)
            d.reject()
        with patch.object(QDialog,'exec',exercise),patch('kinovi_ui.Kinovi') as api,patch('kinovi_ui.public_rates',return_value={'demo':(.01,'second')}):
            client=api.return_value.connect.return_value
            client.catalog.side_effect=[RuntimeError('offline'),[dict(id='demo',display_name='Demo',type='video'),dict(id='pic',type='image')]]
            alpha_ui.browse(o,{},studio.model_type,studio.rate,studio.model_mode,None)
            self.assertEqual(client.catalog.call_count,2)
            client.call.assert_not_called()
if __name__=='__main__':unittest.main()
