"""Check Take Manager overrides without submitting a generation."""
import os,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,Mock
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workbench as wb
from PySide6.QtWidgets import QApplication,QDialog,QComboBox,QPushButton,QTableWidget
app=QApplication([])
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    path=root/'take.mp4'
    path.touch()
    clip=SimpleNamespace(path=path,stamp=wb.st.stamp(path),frames=[None],count=36)
    page=QDialog()
    page.clips=[clip]
    page.edits=[]
    page.draw=Mock()
    page.root=root
    w=QDialog()
    w.story_ready=lambda:True
    w.active_job=False
    w.story_page=page
    w.player=Mock()
    w.take_clip=clip
    take=wb.st.Take(path,path,(clip.stamp,clip.stamp),wb.st.PICTURE_FADE,85,16,98)
    risky=wb.st.Take(path,path,(clip.stamp,clip.stamp),(7,1),96,18,96,True,(-7,-8,-9))
    w.take_list=[(take,{}),(risky,{})]
    def run(d):
        if d is page:return 0
        select=d.findChild(QComboBox)
        table=d.findChild(QTableWidget)
        buttons={b.text():b for b in d.findChildren(QPushButton)}
        assert table.item(0,5).text()=='Seamless'
        def warning():return any('may cut dialogue' in l.text() for l in d.findChildren(wb.QLabel))
        assert warning()
        assert any('Color matched' in l.text() for l in d.findChildren(wb.QLabel))
        buttons['Preview join'].click()
        assert render.call_args.args[0][-1].color==risky.color and not page.edits
        select.setCurrentText('Soft Fade')
        assert not warning() and table.item(0,4).text()=='0.17 s'
        table.selectRow(1)
        assert select.currentText()=='Suggested' and table.item(1,5).text()=='Picture Fade'
        table.selectRow(0)
        assert select.currentText()=='Soft Fade'
        select.setCurrentText('Hard Cut')
        assert table.item(0,5).text()=='Hard Cut'
        select.setCurrentText('Picture Fade')
        buttons['Preview join'].click()
        assert not page.edits and render.call_args.args[1]==[wb.st.PICTURE_FADE]
        assert render.call_args.args[0][-1].color==(0,0,0)
        select.setCurrentText('Suggested')
        buttons['Add to Story'].click()
        return d.result()
    with patch.object(QDialog,'exec',run),patch.object(wb.st,'inspect',return_value=clip), \
         patch.object(wb.st,'render',return_value=path) as render,patch.object(wb,'play_join'), \
         patch.object(wb,'run_media_task',side_effect=lambda parent,title,fn:fn()):
        wb.review_takes(w)
    assert page.edits==[risky.edit] and page.clips[-1].color==risky.color
    print('Take selection, preview and add passed')
