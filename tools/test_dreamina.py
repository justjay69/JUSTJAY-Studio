# Native Dreamina integration tests. All account and billing calls are mocked.
import sys,os
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kinovi_ui as d, studio, continuation
import tempfile,workspace,shutil
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QMessageBox
from PySide6.QtTest import QTest
app=QApplication([])
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 workspace.NUMBER_DB=root/'db'
 media=root/'sample.mp4'
 continuation.execute(['-loglevel','error','-f','lavfi','-i','color=blue:s=320x240:r=24:d=1','-c:v','libx264',str(media)])
 calls=[];price=80;lost=False
 def fake(*a):
    calls.append(a[:2])
    name=' '.join(a[:2])
    if '--dry-run' in a:return dict(dryRun=True)
    if name=='resource upload':return dict(resourceId='resource_123')
    if name=='auth account':return dict(availableCredits=120)
    if name=='model ls':return dict(items=[dict(model='example',displayName='Sample',modes=[dict(name=key,flags=[dict(flag='--ratio',values=['16:9','9:16']),dict(flag='--duration',min=5,max=15),dict(flag='--resolution',values=['720P','1080P'])]) for key in ('m2v','t2v','first_last_frame','i2i','t2i')])])
    if name=='auth status':return dict(loggedIn=True)
    if name=='canvas create':return dict(project=dict(webUrl='https://dreamina.capcut.com/test'))
    if name=='node create':return dict(node=dict(nodeId='node_1',type='video',generation=dict(model='example',durationSeconds=10)))
    if name=='node quote':return dict(totalMaxCredits=price,draftVersion=1,items=[dict(nodeId='node_1',maxCredits=price)])
    if name=='node confirm':
        assert a[-1]=='80'
        return dict(creditCeiling=80,creditConfirmationToken='secret')
    if name=='node run':
        if lost:raise TimeoutError()
        return dict(items=[dict(submitId=a[a.index('--submit-id')+1],state='accepted')])
    if name=='operation status':return dict(state='succeeded',resources=[dict(resourceId='resource_123',state='succeeded')])
    if name=='resource download':shutil.copy(media,a[-1]);return {}
    raise AssertionError(a)
 errors=[]
 with patch.object(d,'cli',fake),patch.object(studio,'ROOT',root),patch.object(studio,'load',return_value={'output':str(root/'Out'),'provider':'dreamina'}),patch.object(studio,'save'),patch.object(studio.keyring,'get_password',return_value=''),patch.object(studio.studio_updates,'attach'),patch.object(QMessageBox,'question',return_value=QMessageBox.Yes),patch.object(QMessageBox,'exec',lambda box:errors.append(box.text())):
    w=studio.Window()
    def wait():
        for i in range(500):
            QTest.qWait(10)
            if not w.jobs:break
        assert not w.jobs, w.jobs
    wait()
    assert w.provider=='dreamina' and len(w.models)==2 and w.current['type']=='video',errors
    assert '120' in w.balance.text()
    w.prompt.setPlainText('Test')
    assert set(w.fields)=={'resolution','duration','aspect_ratio'}
    assert w.fields['duration'].count()==12
    w.fields['resolution'].setCurrentIndex(1)
    w.get_quote();wait()
    assert w.dm_offer and w.gen.isEnabled(),errors
    w.fields['duration'].setCurrentIndex(1)
    assert not w.gen.isEnabled()
    w.get_quote();wait()
    price=81
    w.generate();wait()
    assert errors and 'changed' in errors.pop() and ('node','run') not in calls
    price=80
    w.refs=[('Video','Reference',media)]
    w.render_refs()
    assert w.dm_active_mode=='m2v'
    w.prompt.setPlainText('Move @Video1')
    w.get_quote();wait()
    assert w.dm_offer and w.gen.isEnabled(),errors
    w.generate();wait()
    assert not errors,errors
    assert w.last.read_bytes()==media.read_bytes()
    record=workspace.read_json(w.last.with_suffix('.json'))
    assert record['project']['provider']=='dreamina' and 'secret' not in str(record)
    assert w.library.items and calls.count(('node','run'))==1
    w.provider_select.setCurrentIndex(0)
    assert w.provider=='mart' and not w.gen.isEnabled()
    w.restore_project(w.last.with_suffix('.json'))
    wait()
    assert w.provider=='dreamina' and w.current['canonical']=='example'
    assert w.values()['resolution']=='720P'
    w.close()
 print('PASS')
