"""Offline model visibility checks across providers and picker restarts."""
import os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication,QWidget,QDialog,QComboBox,QPushButton,QTreeWidget,QCheckBox
import alpha_ui,studio

class Visibility(unittest.TestCase):
    def test_picker(self):
        app=QApplication.instance() or QApplication([])
        o=QWidget()
        o.resize(1400,900)
        o.mode,o.audio_filter,o.model=QComboBox(),QComboBox(),QComboBox()
        o.mode.addItem('All modes')
        o.audio_filter.addItem('All audio')
        o.cfg={'favorites':['same'],'hidden_models':['older']}
        o.provider='mart'
        o.models=o.mart_models=[dict(id='same',type='video')]
        o.kinovi_models=[dict(id='same',type='video')]
        o.model.addItem('same',o.models[0])
        o.model_cache={}
        o.kinovi_save=lambda:studio.save(o.cfg)
        def exercise(d):
            d.show()
            app.processEvents()
            button=d.findChild(QPushButton,'visibilityToggle')
            check=d.findChild(QCheckBox)
            tree=d.findChild(QTreeWidget)
            combo=next(c for c in d.findChildren(QComboBox) if c.findData('mart')>=0)
            self.assertTrue(check.isVisible())
            if first:
                self.assertEqual(button.text(),'Hide model')
                button.click()
                self.assertEqual(tree.topLevelItemCount(),0)
                self.assertFalse(button.isVisible())
                self.assertEqual(o.model.currentData()['id'],'same')
                combo.setCurrentText('All loaded providers')
                self.assertEqual(tree.topLevelItemCount(),2)
                self.assertEqual({tree.topLevelItem(i).text(1) for i in range(2)},{'Vivix AI','Kinovi AI'})
                combo.setCurrentText('Vivix AI')
                button.click()
                self.assertEqual(tree.topLevelItemCount(),0)
                check.click()
                self.assertEqual(button.text(),'Unhide model')
                button.click()
            else:
                self.assertEqual(tree.topLevelItemCount(),0)
                check.click()
                self.assertIn('[Hidden]',tree.currentItem().text(0))
                self.assertEqual(button.text(),'Unhide model')
                button.click()
                check.click()
                self.assertEqual(tree.currentItem().text(0),'same')
                self.assertEqual(button.text(),'Hide model')
            d.reject()
        with tempfile.TemporaryDirectory() as tmp,patch.object(studio,'SET',Path(tmp)/'settings.json'),patch.object(QDialog,'exec',exercise):
            for first in (True,False):
                alpha_ui.browse(o,{'w':'W1.2'},studio.model_type,studio.rate,studio.model_mode,None)
                o.cfg=studio.load()
                self.assertEqual(o.cfg['favorites'],['same'])
                self.assertEqual(alpha_ui.hidden_models(o.cfg,'kinovi'),{'older'})
                self.assertEqual(alpha_ui.hidden_models(o.cfg,'mart'),{'older','same'} if first else {'older'})
                self.assertFalse(alpha_ui.hidden_models(o.cfg,'vivix'))
if __name__=='__main__':unittest.main()
