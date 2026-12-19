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
    def test_from_kinovi_to_mart(self):
        from PySide6.QtWidgets import QLineEdit
        from unittest.mock import Mock
        app=QApplication.instance() or QApplication([])
        o=Workspace()
        o.resize(1400,900)
        o.provider='kinovi'
        o.models=o.kinovi_models=[dict(id='wan',type='video')]
        o.mart_models=[]
        o.hidden_ids=lambda:set()
        o.cfg={}
        o.jobs={}
        o.model_cache={}
        o.key='test'
        o.kkey='other'
        o.load_mart_picker=lambda:studio.Window.load_mart_picker(o)
        o.model=QComboBox()
        o.model.addItem('wan',o.models[0])
        o.provider_select=QComboBox()
        o.provider_select.addItem('Kinovi AI','kinovi')
        o.provider_select.addItem('MartLLM','mart')
        o.search=QLineEdit()
        for attr,label in [('mode','All modes'),('kind','All'),('audio_filter','All audio'),('sort','Name')]:
            combo=QComboBox()
            combo.addItem(label)
            setattr(o,attr,combo)
        for attr in ('info','form','budget_panel','qbtn','balance','show_hidden','model_count','hide_model_button'):
            setattr(o,attr,Mock())
        o.provider_widgets=[]
        o.fields={}
        o.show_hidden.isChecked.return_value=False
        o.remember_creative_settings=Mock()
        o.values=lambda:{}
        o.invalidate=Mock()
        o.refresh=Mock()
        o.detail=Mock()
        o.filter_models=lambda:studio.Window.filter_models(o)
        o.provider_select.currentIndexChanged.connect(lambda *_:studio.Window.switch_provider(o))
        def exercise(d):
            d.show()
            app.processEvents()
            scope=next(w for w in d.findChildren(QComboBox) if w.findData('mart')>=0)
            tree=d.findChild(QTreeWidget)
            scope.setCurrentText('MartLLM')
            scope.setCurrentText('All loaded providers')
            scope.setCurrentText('MartLLM')
            self.assertEqual(len(o.jobs),1)
            o.complete()
            self.assertEqual(tree.topLevelItemCount(),2)
            self.assertEqual(o.provider,'kinovi')
            self.assertEqual(o.model.currentData()['id'],'wan')
            tree.setCurrentItem(tree.topLevelItem(1))
            next(b for b in d.findChildren(QPushButton) if b.text()=='Select model').click()
            self.assertEqual(d.result(),QDialog.Accepted)
            self.assertEqual(o.provider,'mart')
            self.assertEqual(o.model.currentData()['id'],'selected')
        with patch.object(QDialog,'exec',exercise),patch.object(studio,'save'),patch.object(studio.API,'call') as api:
            api.return_value={'data':[dict(id='first',type='image'),dict(id='selected',type='video')]}
            alpha_ui.browse(o,{},studio.model_type,studio.rate,studio.model_mode,None)
            api.assert_called_once_with('GET','/v1/models?type=image,video')
if __name__=='__main__':unittest.main()
