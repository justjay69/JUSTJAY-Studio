"""Offline MartLLM upscaler UI, restore, quote and submission regression."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio
from PySide6.QtWidgets import QApplication,QMessageBox,QComboBox
from PySide6.QtTest import QTest
app=QApplication([])
ids=['bytedance/video-upscaler','bria/fibo-video-upscaler','lightricks/ltx-2-19b-video-upscaler','topaz-labs/topaz-video-upscale']
pair={'resolution','upscale_factor'}
posts=[]
class Captured(Exception):pass
def fake(self,method,path,**kw):
    if path=='/v1/balance':return {'available_usd':100}
    if '?' in path:return [dict(id=m,type='video') for m in ids]
    if method=='GET':
        return {'parameters':dict(type='object',required=['video_url'],properties={
            'video_url':dict(type='string'),'resolution':dict(type='string',enum=['1080p','4k']),
            'upscale_factor':dict(type='integer',default=2,enum=[2,4,1])})}
    posts.append(kw['json'])
    if not posts[-1].get('validate'):raise Captured()
    return dict(valid=True,within_max_cost=True,cost_usd=.1,max_cost_usd=.2)
def wait():
    for _ in range(500):
        QTest.qWait(10)
        if not w.jobs:return
    raise AssertionError('worker timeout')
def capture(fn,done,kind):
    assert kind=='generation'
    try:fn(lambda msg:None)
    except Captured:return
    raise AssertionError('Missing submission')
with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,MARTLLM_API_KEY='test'),patch.object(studio,'ROOT',Path(tmp)),patch.object(studio,'load',return_value=dict(provider='mart',model=ids[0],output=tmp)),patch.object(studio,'save'),patch.object(studio.keyring,'get_password',return_value=''),patch.object(studio.studio_updates,'attach'),patch.object(studio.API,'call',fake),patch.object(studio.API,'upload',return_value='file_stub'),patch.object(QMessageBox,'question',return_value=QMessageBox.Yes),patch.object(QMessageBox,'exec',return_value=0):
    w=studio.Window()
    wait()
    source=Path(tmp)/'input.mp4'
    source.touch()
    w.refs=[('Video','Reference',source)]
    for mid in ids:
        w.model.setCurrentIndex(next(i for i in range(w.model.count()) if w.model.itemData(i)['id']==mid))
        wait()
        mode=w.fields['resolution'].size_mode
        assert w.values()=={'upscale_factor':2},w.values()
        for field,value in [('upscale_factor',4),('resolution','4k')]:
            mode.setCurrentIndex(mode.findData(field))
            assert w.quoted is None
            w.fields[field].setCurrentIndex(1)
            assert w.project_data()['settings']=={field:value}
            posts.clear()
            with patch.object(w,'budget_value',return_value=5):
                w.get_quote()
                wait()
                assert w.quoted and w.gen.isEnabled(),posts
                with patch.object(w,'task',capture):w.generate()
            assert len(posts)==3,posts
            assert all(set(p)&pair=={field} and p[field]==value and p['video_url']=='file_stub' for p in posts)
        w.restore_values({'upscale_factor':4,'resolution':'4k'})
        assert w.values()=={'upscale_factor':4}
        w.restore_values({'resolution':'1080p'})
        assert w.values()=={'resolution':'1080p'}
    try:studio.build_payload(mid,w.schema,'',dict(upscale_factor=2,resolution='4k'),[],False)
    except ValueError:pass
    else:raise AssertionError('Accepted conflicting settings')
    assert not studio.mart_size_pair({'properties':{'resolution':{},'scale':{}}})
    # Exercise the real generation worker without a provider request.
    import threading
    w.show()
    QTest.qWait(100)
    previous=w.stack.currentWidget()
    for outcome in ('success','error','stop'):
        gate=threading.Event()
        def work(status):
            status('Generation status: Processing')
            if not gate.wait(5):raise TimeoutError()
            if outcome=='error':raise RuntimeError('Offline test failure')
            if outcome=='stop':raise RuntimeError('Stopped waiting')
            return True
        if outcome=='error':
            w.last=source
            w.filename.setText(source.name)
        results=[]
        w.active_status='Submitting'
        w.task(work,results.append,'generation')
        try:
            QTest.qWait(150)
            w.tick()
            assert w.comet.isVisible() and w.comet.frames.isActive()
            assert 'Upscaling' in w.activity.text() and 'Processing' in w.activity.text()
            assert '1080p' in w.activity.text()
            assert w.filename.text()==(source.name if outcome=='error' else 'Generation in progress')
            frame=w.comet.grab().toImage()
            QTest.qWait(100)
            assert frame!=w.comet.grab().toImage()
            w.activity.click()
            assert w.stack.currentWidget() is previous and not w.comet.frames.isActive()
            w.activity.click()
            if outcome=='stop':
                w.clear_preview()
                assert w.filename.text()=='Generation in progress'
                w.stop_polling()
        finally:
            gate.set()
            wait()
        assert w.filename.text()==(source.name if outcome=='error' else 'No media loaded')
        if outcome=='error':w.clear_preview()
        assert results==([True] if outcome=='success' else [])
        assert not w.comet.frames.isActive() and w.activity.isHidden()
        assert w.stack.currentWidget() is previous
    w.close()
print('PASS')
