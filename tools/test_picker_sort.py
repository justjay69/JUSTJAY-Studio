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
    def test_limits(self):
        from duration_settings import max_duration
        m={'id':'sample'}
        self.assertEqual(max_duration('vivix',m),15)
        self.assertEqual(max_duration('dreamina',{'modes':{'t2v':{'flags':[{'flag':'--duration','values':['5','15']}]},'m2v':{'flags':[{'flag':'--duration','max':12}]}}}),15)
        prop={'duration':{'minimum':2,'maximum':20,'step':5}}
        self.assertEqual(max_duration('kinovi',m,{'jsonSchema':{'properties':prop}}),17)
        prop['duration']={'default':10}
        self.assertIsNone(max_duration('mart',m,{'parameters':{'properties':prop}}))
        prop['duration']={'enum':['4s','12s','9s']}
        self.assertEqual(max_duration('mart',m,{'parameters':{'properties':prop}}),12)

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
        o.key='test'
        requests=[]
        o.fetch_duration_limit=lambda p,m,key:requests.append(m['id']) or 9
        o.model_cache['Bravo']['parameters']={'properties':{'duration_seconds':{'enum':[5,15,45]}}}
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
            self.assertEqual(h.visualIndex(5),2)
            self.assertEqual(click(5),['Bravo','Alpha','Charlie'])
            QTest.qWait(850)
            self.assertEqual(requests,[])
            d.findChild(QPushButton,'loadMissingDurations').click()
            for _ in range(40):
                QTest.qWait(50)
                if tree.topLevelItem(0).text(5)=='9 s':break
            self.assertEqual(rows(),['Alpha','Bravo','Charlie'])
            self.assertEqual(click(5),['Bravo','Alpha','Charlie'])
            self.assertEqual([tree.topLevelItem(i).text(5) for i in range(3)],['45 s','9 s','—'])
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
            star=tree.visualItemRect(tree.topLevelItem(4)).center()
            star.setX(h.sectionViewportPosition(4)+10)
            QTest.mouseClick(tree.viewport(),Qt.LeftButton,Qt.NoModifier,star)
            d.findChild(QPushButton,'favoritesOnly').click()
            self.assertEqual(rows(),['Bravo','Echo'])
            d.findChild(QLineEdit).setText('echo')
            self.assertEqual(rows(),['Echo'])
            self.assertEqual(o.model.currentData()['id'],'Alpha')
            d.close()
        with patch.object(QDialog,'exec',exercise):
            alpha_ui.browse(o,{'w12':'W1.2'},studio.model_type,studio.rate,studio.model_mode,None)
    def test_remember_filters(self):
        from tempfile import TemporaryDirectory
        app=QApplication.instance() or QApplication([])
        o=QWidget()
        o.resize(1400,900)
        o.mode,o.audio_filter,o.model=QComboBox(),QComboBox(),QComboBox()
        o.mode.addItem('All modes')
        o.audio_filter.addItem('All audio')
        o.hidden_ids=lambda:set()
        o.mart_models=[dict(id='one',type='image'),dict(id='two',type='video')]
        o.kinovi_models=[dict(id='three',type='video')]
        o.model_cache={}
        o.provider='mart'
        o.models=o.mart_models
        o.kinovi_save=lambda:studio.save(o.cfg)
        o.model.addItem('two',o.models[1])
        o.jobs={}
        def run(expected,change=None):
            o.cfg=studio.load()
            def exercise(d):
                combos=d.findChildren(QComboBox)
                kind=next(w for w in combos if w.findText('All types')>=0)
                provider=next(w for w in combos if w.findData('kinovi')>=0)
                fav=d.findChild(QPushButton,'favoritesOnly')
                sort=next(w for w in combos if w.findText('Lowest rate')>=0)
                self.assertEqual((kind.currentText(),fav.isChecked(),sort.currentText()),expected)
                self.assertEqual(provider.currentData(),o.provider)
                self.assertEqual(d.findChild(QLineEdit).text(),'')
                if change=='Video':
                    kind.setCurrentText(change)
                    fav.click()
                    sort.setCurrentText('Lowest rate')
                    provider.setCurrentText('Kinovi AI')
                    self.assertEqual(kind.currentText(),'Video')
                    self.assertFalse(fav.isChecked())
                    provider.setCurrentText('MartLLM')
                    self.assertTrue(fav.isChecked())
                    fav.click()
                    o.cfg['favorites']=['two']
                    d.findChild(QLineEdit).setText('two')
                    next(w for w in d.findChildren(QPushButton) if w.text()=='Select model').click()
                    self.assertEqual(d.result(),QDialog.Accepted)
                    return
                if change=='star':fav.click()
                elif change:kind.setCurrentText(change)
                d.reject()
            with patch.object(QDialog,'exec',exercise):
                alpha_ui.browse(o,{},studio.model_type,studio.rate,studio.model_mode,None)
        with TemporaryDirectory() as temp,patch.object(studio,'SET',Path(temp)/'settings.json'):
            run(('All types',False,'Name A–Z'),'Video')
            run(('Video',False,'Lowest rate'),'star')
            run(('Video',True,'Lowest rate'))
            o.provider='kinovi'
            o.models=o.kinovi_models
            o.model.clear()
            run(('Video',False,'Name A–Z'),'Image')
            o.provider='mart'
            o.models=o.mart_models
            run(('Image',True,'Lowest rate'),'All types')
            run(('All types',True,'Lowest rate'))
if __name__=='__main__':unittest.main()
