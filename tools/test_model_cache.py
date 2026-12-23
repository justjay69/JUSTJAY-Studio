"""Exercise the real picker with offline providers and an isolated cache."""
import os,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication,QDialog,QPushButton,QTreeWidget
from PySide6.QtTest import QTest
import studio,kinovi,picker,alpha_ui
app=QApplication([])
calls=[]
def mart(self,method,path,**kwargs):
    calls.append(path)
    if path=='/v1/balance':return {'available_usd':9}
    if '?' in path:
        return {'data':[dict(id=mid,type='video',display_name=title,pricing=dict(usd=price,unit='second')) for mid in ids]}
    return dict(parameters={'properties':{'duration':{'type':'integer','minimum':5,'maximum':15}}},pricing={'usd':99,'unit':'second'})
def wait():
    for _ in range(300):
        QTest.qWait(10)
        if not w.jobs:return
    raise AssertionError(w.jobs)
def exercise(dialog):
    dialog.show()
    wait()
    QTest.qWait(900)
    tree=dialog.findChild(QTreeWidget)
    assert tree.topLevelItemCount()==1
    assert tree.topLevelItem(0).text(5)=='15 s',tree.topLevelItem(0).text(5)
    assert w.models[0]['display_name']=='old' and w.models[0]['pricing']['usd']==2
    assert w.catalogs['mart'].stamp==stamp
    assert w.prompt.toPlainText()=='Keep this draft'
    button=next(b for b in dialog.findChildren(QPushButton) if b.text()=='Refresh models')
    assert button.isEnabled()
    button.click()
    wait()
    QTest.qWait(500)
    assert tree.topLevelItemCount()==2
    assert w.models[0]['display_name']=='new'
    dialog.reject()
with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,MARTLLM_API_KEY='private-test-key',KINOVI_API_KEY='kinovi-test'),patch.object(studio,'ROOT',Path(tmp)),patch.object(studio,'load',side_effect=lambda:dict(provider='mart',model='one')),patch.object(studio,'save'),patch.object(studio.keyring,'get_password',return_value=''),patch.object(studio.studio_updates,'attach'),patch.object(studio.API,'call',mart):
    ids=['one']
    price,title=1,'old'
    w=studio.Window()
    wait()
    assert len(w.models)==1 and 'one' in w.model_cache,calls
    stamp=w.catalogs['mart'].stamp
    # Simulate the v0.10.6 database, which only had catalogs and details.
    with w.catalogs['mart'].connection() as db:
        db.execute('DROP TABLE durations')
    w.close()
    calls.clear()
    ids=['one','two']
    price,title=2,'new'
    w=studio.Window()
    wait()
    assert calls==['/v1/balance'],calls
    assert w.catalogs['mart'].limits['one']==15
    assert w.current['pricing']['usd']==1
    w.prompt.setPlainText('Keep this draft')
    with patch.object(QDialog,'exec',exercise):
        alpha_ui.browse(w,studio.VIVIX_MODELS,studio.model_type,studio.rate,studio.model_mode,studio.audio_match)
    wait()
    assert w.current['pricing']['usd']==2
    store=w.catalogs['mart']
    store.stamp=time.time()-store.week
    ids=['one','two','three']
    w.sync_catalog('mart',prices=True)
    wait()
    assert len(store.rows)==3 and store.fresh()
    assert not picker.ModelStore(Path(tmp),'mart','another-key').rows
    assert b'private-test-key' not in (Path(tmp)/'model-cache.sqlite3').read_bytes()
    with patch.object(kinovi.Kinovi,'connect',return_value=kinovi.Kinovi('test')),patch.object(kinovi.Kinovi,'catalog',return_value=[dict(id='video',type='video',display_name='Video')]) as catalog,patch.object(kinovi,'public_rates',return_value={'video':(.1,'second')}) as rates:
        w.sync_catalog('kinovi')
        wait()
        rates.return_value={'video':(.2,'second')}
        w.sync_catalog('kinovi',prices=True)
        wait()
        assert catalog.call_count==1 and rates.call_count==2
        assert w.kinovi_models[0]['_public_rate'][0]==.2
        catalog.side_effect=TimeoutError()
        w.sync_catalog('kinovi',force=True)
        wait()
        assert w.catalog_status['kinovi'] and w.kinovi_models[0]['_public_rate'][0]==.2
    # A provider connection backfills both catalogs without opening the picker.
    with patch.object(kinovi.Kinovi,'connect',return_value=kinovi.Kinovi('test')),patch.object(kinovi.Kinovi,'call',return_value={'maxDuration':45}) as params:
        w.schedule_duration_scan('kinovi')
        for _ in range(500):
            QTest.qWait(10)
            if 'video' in w.catalogs['kinovi'].limits and 'two' in w.catalogs['mart'].limits:break
        assert w.catalogs['kinovi'].limits.get('video')==45
        assert params.call_count==1
        assert w.catalogs['mart'].limits.get('two')==15
    for provider,key,mid,limit in [('mart','private-test-key','two',15),('kinovi','kinovi-test','video',45)]:
        disk=picker.ModelStore(Path(tmp),provider,key)
        assert disk.limits[mid]==limit
        assert disk.save(disk.rows,True,time.time())
        reloaded=picker.ModelStore(Path(tmp),provider,key)
        assert not reloaded.details and reloaded.limits[mid]==limit
        assert not picker.ModelStore(Path(tmp),provider,'other').limits
    ids=['one']+[f'model-{i}' for i in range(425)]
    w.sync_catalog('mart',force=True)
    wait()
    # Warm cache with actual limits plus one provider-confirmed unknown.
    with store.connection() as db:
        store.write_limits(db,{mid:12 for mid in ids[1:-1]})
        store.write_limits(db,{ids[-1]:None})
    w.close()
    w=studio.Window()
    wait()
    def large_picker(dialog):
        dialog.show()
        tree=dialog.findChild(QTreeWidget)
        rows=[tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
        assert len(rows)==426 and rows[0].text(5)=='15 s'
        assert rows[-1].text(5)=='—'
        wait()
        QTest.qWait(950)
        assert calls==['/v1/models?type=image,video'],calls
        assert all(tree.topLevelItem(i) is item for i,item in enumerate(rows))
        assert all(item.text(3)==f'${price}/second' for item in rows)
        dialog.reject()
    for price in (3,4):
        calls.clear()
        w.cfg['model_picker_views']={'mart':{'sort':'Longest max duration'}}
        with patch.object(QDialog,'exec',large_picker):
            alpha_ui.browse(w,studio.VIVIX_MODELS,studio.model_type,studio.rate,studio.model_mode,studio.audio_match)
    w.close()
print('PASS')
