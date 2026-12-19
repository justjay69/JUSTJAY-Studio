"""Exercise actual header clicks with offline catalogs."""
import os,sys,unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QPoint,Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QWidget,QDialog,QTreeWidget,QComboBox,QPushButton,QLineEdit
import alpha_ui,studio

class Sorting(unittest.TestCase):
    def test_headers(self):
        app=QApplication.instance() or QApplication([])
        o=QWidget()
        o.resize(1400,900)
        o.mode,o.audio_filter,o.model=QComboBox(),QComboBox(),QComboBox()
        o.mode.addItem('All modes')
        o.audio_filter.addItem('All audio')
        o.hidden_ids=lambda:set()
        o.kinovi_save=lambda:None
        o.cfg={'favorites':['Bravo'],'recent':['Bravo','Alpha'],
               'vivix_pricing':{'rates':{'w12':{'720p':5}}}}
        o.model_cache={'Bravo':{'pricing':{'usd':2,'unit':'second'}}}
        o.mart_models=[dict(id='Alpha',type='video',pricing=dict(usd=10,unit='second')),
                       dict(id='Bravo',type='video'),dict(id='Charlie',type='image')]
        o.kinovi_models=[dict(id='Delta',creditsPerSecond=12),dict(id='Echo',pricing=dict(credits=3,unit='second')),
                         dict(id='Foxtrot'),dict(id='Golf',credits=1,unit='image')]
        o.provider='mart'
        o.models=o.mart_models
        o.model.addItem('Alpha',o.models[0])
        def exercise(d):
            d.show()
            app.processEvents()
            tree=d.findChild(QTreeWidget)
            h=tree.header()
            def rows():
                return [tree.topLevelItem(i).text(0) for i in range(tree.topLevelItemCount())]
            def click(col):
                QTest.mouseClick(h.viewport(),Qt.LeftButton,Qt.NoModifier,QPoint(h.sectionViewportPosition(col)+10,10))
                app.processEvents()
                self.assertEqual(h.sortIndicatorSection(),col)
                return rows()
            self.assertEqual(click(3),['Bravo','Alpha','Charlie'])
            self.assertEqual(tree.currentItem().text(0),'Alpha')
            self.assertEqual(click(3),['Alpha','Bravo','Charlie'])
            self.assertEqual(click(4)[0],'Bravo')
            self.assertEqual(click(4)[-1],'Bravo')
            self.assertEqual(click(2)[0],'Charlie')
            self.assertEqual(click(2)[-1],'Charlie')
            self.assertEqual(click(0),sorted(rows()))
            self.assertEqual(click(0),sorted(rows(),reverse=True))
            provider=next(w for w in d.findChildren(QComboBox) if w.findData('kinovi')>=0)
            provider.setCurrentText('Kinovi AI')
            self.assertEqual(click(3),['Golf','Echo','Delta','Foxtrot'])
            self.assertEqual(click(3),['Golf','Delta','Echo','Foxtrot'])
            provider.setCurrentText('All loaded providers')
            self.assertEqual(click(1)[0],'Delta')
            self.assertEqual(click(1)[0],'W1.2')
            self.assertEqual(click(3),['Bravo','W1.2','Alpha','Golf','Echo','Delta','Charlie','Foxtrot'])
            tree.itemWidget(tree.topLevelItem(4),4).click()
            d.findChild(QPushButton,'favoritesOnly').click()
            self.assertEqual(rows(),['Bravo','Echo'])
            d.findChild(QLineEdit).setText('echo')
            self.assertEqual(rows(),['Echo'])
            self.assertEqual(o.model.currentData()['id'],'Alpha')
            d.close()
        with patch.object(QDialog,'exec',exercise):
            alpha_ui.browse(o,{'w12':'W1.2'},studio.model_type,studio.rate,studio.model_mode,None)
if __name__=='__main__':unittest.main()
