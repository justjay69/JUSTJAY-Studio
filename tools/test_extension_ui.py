"""Offline Premium reference and Story Studio color controls."""
import os, sys, tempfile
from pathlib import Path
import json
from unittest.mock import patch
from contextlib import ExitStack
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio
from PySide6.QtWidgets import QApplication, QLabel

app=QApplication([])
with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
    mock=stack.enter_context
    mock(patch.object(studio,'ROOT',Path(tmp)))
    mock(patch.object(studio,'load',return_value={'output':tmp}))
    mock(patch.object(studio,'save'))
    mock(patch.object(studio.studio_updates,'attach'))
    mock(patch.object(studio.keyring,'get_password',return_value=''))
    mock(patch.object(studio.requests.sessions.Session,'request',side_effect=AssertionError('Network')))
    mock(patch.object(studio.Window,'refresh'))
    mock(patch.object(studio.Window,'refresh_balance'))
    w=studio.Window()
    import workbench as wb
    from PySide6.QtWidgets import QCheckBox,QDialog,QComboBox,QPushButton
    from PySide6.QtTest import QTest
    root=Path(tmp)
    w.library=studio.Library(root/'Library')
    paths=[]
    for name,rgb in [('a','987040'),('b','907050')]:
        path=root/(name+'.mp4')
        wb.st.execute(['-f','lavfi','-i',f'color=0x{rgb}:s=160x90:r=24:d=3','-c:v','libx264',str(path)])
        paths.append(path)
    w.last=paths[0]
    w.provider_select.setCurrentIndex(w.provider_select.findData('vivix'))
    mock(patch.object(w,'task',side_effect=lambda fn,done:done(fn(lambda _:None))))
    mock(patch.object(wb,'run_media_task',side_effect=lambda parent,msg,fn:fn()))
    loop=mock(patch.object(wb,'play_join'))
    def modal(d):
        if isinstance(d,wb.TrimVideo):
            assert (d.start.value(),d.end.value())==(2.,3.)
            d.start.setValue(.5)
            d.end.setValue(2.)
            d.preview.click()
            loop.assert_called_once()
            d.export.click()
        else:
            combo=d.findChild(QComboBox)
            combo.setCurrentIndex(combo.findData('video'))
            next(x for x in d.findChildren(QPushButton) if x.text()=='Preview / set range').click()
        return QDialog.Accepted
    with patch.object(QDialog,'exec',modal):w.continue_video()
    assert w.refs[0][:2]==('Video','Reference')
    assert abs(wb.st.probe(w.refs[0][2])[0]-1.5)<.1
    page=wb.Story(w)
    page.clips=[wb.st.inspect(p,False) for p in paths]
    page.edits=[(0,0,4)]
    page.draw(1)
    def review(d):
        checks={c.text():c for c in d.findChildren(QCheckBox)}
        checks['Match color'].click()
        checks['Compare original frames'].click()
        checks['Compare original frames'].click()
        return QDialog.Accepted
    with patch.object(QDialog,'exec',review):page.join()
    saved=page.record()
    assert any(saved['colors'][1])
    story=root/'test.jjstory'
    story.write_text(json.dumps(saved))
    page.saved=saved
    with patch.object(wb.QFileDialog,'getOpenFileName',return_value=(str(story),'')):
        page.load()
    assert page.record()['colors']==saved['colors']
    print('Range preview, preparation and saved join controls passed')
