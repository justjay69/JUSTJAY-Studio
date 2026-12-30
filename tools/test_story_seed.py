"""Exercise the Story Studio retry button and Vivix submission offline."""
import os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio, workbench
from PySide6.QtWidgets import QApplication, QDialog, QPushButton, QMessageBox

app=QApplication([])
def prepare(dialog):
    button=next(b for b in dialog.findChildren(QPushButton) if b.text()=='Prepare another take')
    assert button.isEnabled()
    button.click()
    return dialog.result()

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
    mock(patch.object(QMessageBox,'question',return_value=QMessageBox.Yes))
    mock(patch.object(QDialog,'exec',prepare))
    api=mock(patch.object(studio,'Vivix')).return_value
    api.submit.return_value={'job_id':'offline'}
    w=studio.Window()
    w.provider_select.setCurrentIndex(w.provider_select.findData('vivix'))
    w.vkey='offline'
    w.prompt.setPlainText('Continue the scene')
    source=Path(tmp)/'source.mp4'
    source.touch()
    w.take_clip=SimpleNamespace(path=source,stamp=workbench.st.stamp(source))
    w.story_page=QDialog(w)
    w.story_page.clips=[w.take_clip]
    take=SimpleNamespace(path=source,current=lambda:True,rank=lambda:1,
                         similarity=90,motion=90,light=90,edit=(0,0))
    mock(patch.object(w,'finish_vivix'))
    mock(patch.object(w,'task',side_effect=lambda fn,*a,**kw:fn(lambda msg:None)))
    for value in ('12345','0',''):
        w.fields['seed'].setText(value)
        w.take_list=[(take,w.project_data())]
        for i in range(2):
            workbench.review_takes(w)
            assert w.fields['seed'].text()==value
            assert w.cfg['vivix_settings'].get('seed','')==value
            api.submit.reset_mock()
            w.generate_vivix()
            api.submit.assert_called_once()
            body=api.submit.call_args.args[0]
            assert body['seed']==int(value) if value else 'seed' not in body
    print('Story retries and Vivix submissions passed for fixed, zero and random seeds.')
