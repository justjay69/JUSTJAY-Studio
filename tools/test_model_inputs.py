"""Offline provider contracts and picker checks."""
import os,sys
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio, picker, alpha_ui
from PySide6.QtWidgets import QApplication,QWidget,QDialog,QTreeWidget,QComboBox,QPushButton,QLabel
from PySide6.QtTest import QTest
from types import SimpleNamespace

def model(mid,**props):
    data=dict(id=mid,type='image')
    if props:data['parameters']=dict(type='object',properties=props)
    return data

single={'type':'string'}
many={'type':'array','maxItems':5,'items':single}
for field in ['input_images','reference_images','reference_image_urls','image_urls','image_url']:
    m=model('many',**{field:many})
    assert picker.reference_info('mart',m,None,False)[0]==5
    assert len(studio.build_payload('many',m['parameters'],'',{},[('Image','Reference','url')]*3)[field])==3
video=model('v',video_url=single,reference_audio_urls=many,image_url=single,end_image_url=single)
summary=picker.reference_info('mart',video,None,True)[2]
assert all(t in summary for t in ['First + Last','Video refs · Up to 1','Audio refs · Up to 5'])
assert picker.reference_info('mart',model('x',input_images={'type':'array'}),None,False)[0]==-1
assert picker.reference_info('kinovi',{'id':'k'},{'jsonSchema':{'properties':{'imageUrls':many}}},False)[0]==5
assert picker.reference_info('dreamina',{'modes':{'m2v':{'references':{'max':8,'types':[{'mediaType':'image','max':4}]}}}},None,True)[0]==4
assert picker.reference_info('vivix',{},None,True)[0]==8

app=QApplication([])
w=QWidget()
w.resize(1350,850)
w.provider='mart'
w.cfg={'model_picker_type':'Image'}
w.key='stub'
w.kkey=''
w.jobs={}
w.mode,w.audio_filter,w.model=QComboBox(),QComboBox(),QComboBox()
w.mode.addItem('All modes')
w.audio_filter.addItem('All audio')
w.models=w.mart_models=[model('a',prompt=single),model('b',image_url=single),model('c',input_images=many),model('d')]
w.kinovi_models=[]
w.kinovi_save=lambda:None
w.model_cache={}
w.catalogs={'mart':SimpleNamespace(stamp=1,details=w.model_cache,limits={})}
calls=[]
def fetch(p,m,key,store,stamp):
    calls.append(m['id'])
    return None,model('d',input_images=many),stamp
w.fetch_duration_limit=fetch
w.info=QLabel()
w.refs=[('Image','Reference',None)]*3
for w.current in w.models[:3]:
    w.schema=w.current['parameters']
    studio.Window.show_input_limits(w)
    assert ('⚠' in w.info.text())==(w.current['id']!='c')
def run(d):
    d.show()
    app.processEvents()
    tree=d.findChild(QTreeWidget)
    def column():
        return [tree.topLevelItem(i).text(6) for i in range(tree.topLevelItemCount())]
    assert column()==['No','Up to 1','Up to 5','Check'],column()
    assert not calls
    tree.setCurrentItem(tree.topLevelItem(3))
    next(b for b in d.findChildren(QPushButton) if b.text()=='Check model inputs').click()
    QTest.qWait(800)
    assert calls==['d'] and column()[-1]=='Up to 5',column()
    tree.header().sectionClicked.emit(6)
    tree.header().sectionClicked.emit(6)
    assert column()==['Up to 5','Up to 5','Up to 1','No'],column()
    next(c for c in d.findChildren(QComboBox) if c.findText('3+ image refs')>=0).setCurrentText('3+ image refs')
    assert column()==['Up to 5','Up to 5']
    d.reject()
with patch.object(QDialog,'exec',run):
    alpha_ui.browse(w,{},studio.model_type,studio.rate,studio.model_mode,studio.audio_match)
print('Model input checks passed')

# Use the same database through a weekly refresh, restart and explicit recheck.
from tempfile import TemporaryDirectory
import time
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    for provider,field in [('kinovi','jsonSchema'),('mart','parameters')]:
        def reopen():return picker.ModelStore(root,provider,'stub')
        store=reopen()
        assert not store.details
        old=time.time()-8*86400
        assert store.save(w.models,True,old)
        store=reopen()
        assert not store.fresh()
        detail={field:model('d',input_images=many)['parameters']}
        store.save_detail('d',detail,old)
        assert store.details['d']==detail
        now=time.time()
        assert store.save(w.models,True,now)
        store.save_detail('d',{},old)
        store=reopen()
        assert store.fresh() and store.details['d']==detail
        assert not picker.ModelStore(root,provider,'other').details
    w.catalogs['mart']=store
    w.model_cache=store.details
    calls.clear()
    def recheck(p,m,key,store,stamp):
        calls.append(m['id'])
        if len(calls)==1:raise OSError('offline')
        data=model('d',image_url=single)
        store.save_detail('d',data,stamp)
        return None,data,stamp
    w.fetch_duration_limit=recheck
    def again(d):
        d.show()
        app.processEvents()
        tree=d.findChild(QTreeWidget)
        row=next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                 if tree.topLevelItem(i).model_key==('mart','d'))
        tree.setCurrentItem(row)
        assert row.text(6)=='Up to 5' and not calls
        for count,expected in enumerate(['Up to 5','Up to 1'],1):
            next(b for b in d.findChildren(QPushButton) if b.text()=='Recheck model inputs').click()
            for _ in range(100):
                time.sleep(.025)
                app.processEvents()
                if tree.currentItem().text(6)!="…":break
            assert calls==['d']*count
            assert tree.currentItem().text(6)==expected,(count,tree.currentItem().model_key,tree.currentItem().text(6),store.details)
            assert picker.reference_info('mart',model('d'),reopen().details['d'],False)[1]==expected
        d.reject()
    w.cfg={'model_picker_type':'Image'}
    with patch.object(QDialog,'exec',again):
        alpha_ui.browse(w,{},studio.model_type,studio.rate,studio.model_mode,studio.audio_match)
print('Model persistence, isolation and manual recheck passed')
