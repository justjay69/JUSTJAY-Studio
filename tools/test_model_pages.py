"""Offline provider links and right-click targeting."""
import os,sys
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication,QWidget,QComboBox,QDialog,QTreeWidget,QMenu
from PySide6.QtCore import QTimer,Qt
from PySide6.QtTest import QTest
import alpha_ui,studio
from picker import model_page

mid='venice/pixverse-c1-t2v'
url='https://martllm.com/models/'+mid
assert model_page('mart',dict(id=mid))[1]==url
assert model_page('mart',dict(id='alibaba/happy-wan-prime/image-to-video'))[1].endswith('/alibaba/happy-wan-prime/image-to-video')
assert model_page('kinovi',dict(id='kling-4.5/text-to-video'))[1]=='https://kinovi.ai/models/kling-4-5-text-to-video'
assert model_page('kinovi',dict(id='wan3.0-ref-to-video'))[1]=='https://kinovi.ai/docs/models/wan3.0-ref-to-video'
assert model_page('vivix',dict(id='vivix-w1.2'))[1]=='https://developers.vivix.ai/video-gen'
assert model_page('dreamina',dict(id='video',canonical='seedance_2_5_fast'))[1].endswith('/seedance-2-5')
for bad in ('//evil.example','../bad','a/b?secret','x/%2f','a/b#token'):
    assert model_page('mart',dict(id=bad))[1]=='https://martllm.com/models'

app=QApplication([])
o=QWidget()
o.resize(1400,900)
o.mode,o.audio_filter,o.model=QComboBox(),QComboBox(),QComboBox()
o.mode.addItem('All modes')
o.audio_filter.addItem('All audio')
o.provider='mart'
o.cfg={}
o.model_cache={}
o.models=o.mart_models=[dict(id='abc/first',type='video'),dict(id=mid,type='video')]
o.kinovi_models=[]
o.kinovi_save=lambda:None
o.model.addItem('first',o.models[0])
def exercise(dialog):
    dialog.show()
    app.processEvents()
    tree=dialog.findChild(QTreeWidget)
    row=next(tree.topLevelItem(i) for i in range(2) if tree.topLevelItem(i).model_key[1]==mid)
    pos=tree.visualItemRect(row).center()
    def choose():
        menu=app.activePopupWidget()
        if isinstance(menu,QMenu):
            QTest.mouseClick(menu,Qt.LeftButton,pos=menu.actionGeometry(menu.actions()[index]).center())
    with patch.object(alpha_ui.QDesktopServices,'openUrl',return_value=True) as browser:
        for index in range(3):
            QTimer.singleShot(40,choose)
            tree.customContextMenuRequested.emit(pos)
            if index==1:assert app.clipboard().text()==url
        assert app.clipboard().text()==mid
        assert browser.call_count==1 and browser.call_args.args[0].toString()==url
        assert o.model.currentData()['id']=='abc/first'
        assert dialog.isVisible()
    dialog.reject()
with patch.object(QDialog,'exec',exercise):
    alpha_ui.browse(o,{'w12':'W1.2'},studio.model_type,studio.rate,studio.model_mode,None)
print('PASS')
