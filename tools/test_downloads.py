"""Offline Downloader checks using generated media and mocked HTTP only."""
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch,Mock
from threading import Event
import os,sys,tempfile,json
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import requests,studio,continuation,export_media as api
from PySide6.QtWidgets import QApplication,QPushButton,QMessageBox
from PySide6.QtTest import QTest

def response(data,status=200):
    r=requests.Response()
    r.status_code=status
    r._content=data if isinstance(data,bytes) else json.dumps(data).encode()
    r._content_consumed=True
    r.headers['Content-Length']=str(len(r._content))
    return r

source='https://www.youtube.com/watch?v=example'
poll='https://p.savenow.to/ajax/progress.php?id=123'
job={'success':True,'id':'123','progress_url':poll,'url':None}
ready={'progress':1000,'success':1,'download_url':'https://cdn.example.org/file','title':'../clip'}
secret='offline-secret'
app=QApplication([])
with tempfile.TemporaryDirectory() as tmp,ExitStack() as stack:
    root=Path(tmp)
    mock=stack.enter_context
    mock(patch.object(api.socket,'getaddrinfo',return_value=[(0,0,0,0,('8.8.8.8',443))]))
    http=mock(patch.object(requests.Session,'request'))
    def transfer(fmt,replies,resume=None,link=source):
        http.reset_mock()
        http.side_effect=replies
        return api.download_media(link,fmt,secret,root,resume,Mock(is_set=lambda:False),lambda *a:None)
    def sample(ext):
        p=root/('sample.'+ext)
        if not p.exists():
            args=['-f','lavfi','-i','sine=duration=0.5']
            if ext in ('mp4','mov','webm'):
                args=['-f','lavfi','-i','color=s=64x64:d=0.5']
            continuation.run(args+[str(p)])
        return p.read_bytes()
    mp3=sample('mp3')
    video=sample('mp4')
    assert len(set(api.VIDEO_FORMATS.values())|set(api.AUDIO_FORMATS.values()))==25
    path,token,msg=transfer('mp3',[response(job),response({'success':0,'progress':300}),response(ready),response(mp3)])
    assert path and path.parent==root and path.read_bytes()==mp3 and not token,msg
    assert http.call_args_list[0].kwargs['params']==dict(format='mp3',apikey=secret,url=source)
    assert all(secret not in str(c) for c in http.call_args_list[1:])
    assert all(c.kwargs['allow_redirects'] is False for c in http.call_args_list)
    path,token,msg=transfer('720',[response({'id':'123'}),requests.Timeout(secret)])
    assert not path and token==poll and secret not in msg
    path,token,msg=transfer('720',[response(ready),response(video)],token)
    assert path and path.read_bytes()==video and http.call_count==2,msg
    assert http.call_args_list[0].args[1]==poll
    for fmt in ('aac','flac','opus','wav','m4a','ogg','vorbis','MOV720','8k'):
        path,_,msg=transfer(fmt,[response(ready),response(sample(api.download_extension(fmt)))],poll)
        assert path,(fmt,msg)
    audio_webm=root/'sound.webm'
    continuation.run(['-f','lavfi','-i','sine=duration=0.5',str(audio_webm)])
    assert transfer('webm',[response(ready),response(audio_webm.read_bytes())],poll)[0]
    stop=Event()
    http.side_effect=[response(job),response({'progress':100,'success':0})]
    path,token,_=api.download_media(source,'720',secret,root,None,stop,lambda n,t:stop.set() if n==10 else None)
    assert token==poll and not path
    for replies in ([response(job),response(dict(ready,success=0))],
                    [response(job),response(ready),response(b'<html>error</html>')],
                    [response({'error_code':'invalid_api_key'},401)],
                    [response({'message':'Not enough balance'},400)],
                    [requests.Timeout(secret)]):
        path,_,msg=transfer('720',replies)
        assert not path and secret not in msg and not list(root.glob('*.part'))
    with patch.object(api.socket,'getaddrinfo',return_value=[(0,0,0,0,('127.0.0.1',443))]):
        assert not transfer('720',[response(job)])[0] and http.call_count==1
    tiktok='https://www.tiktok.com/@example/video/1234'
    reel='https://www.instagram.com/reel/example/'
    facebook='https://fb.watch/example/'
    assert api.source_platform('https://instagram.com.example.org/')==''
    assert api.source_platform('https://example.org/?url=https://tiktok.com')==''
    assert api.source_platform('https://vm.tiktok.com/example')=='TikTok'
    assert api.source_platform('https://youtube.com/shorts/example')=='YouTube'
    assert api.source_platform('https://www.facebook.com/reel/123')=='Facebook'
    for link,fmt,body in [(tiktok,'mp3',mp3),(tiktok,'720',video),(reel,'720',video),(facebook,'720',video)]:
        path,_,msg=transfer(fmt,[response({'id':'123'}),response(ready),response(body)],link=link)
        assert path and path.read_bytes()==body,msg
        first=http.call_args_list[0]
        assert first.args[1]==(api.DOWNLOAD_API if link==facebook else api.CLASSIC_API)
        assert first.kwargs['params']['format']==fmt
        assert http.call_args_list[1].args[1]==poll
    assert not transfer('1080',[],link=tiktok)[0] and not http.called
    mixed=root/'mixed.mp4'
    continuation.run(['-i',str(root/'sample.mp4'),'-i',str(root/'sample.mp3'),
                      '-c:v','copy','-c:a','aac',str(mixed)])
    before=set(root.iterdir())
    path,_,msg=transfer('mp3',[response(job),response(ready),response(mixed.read_bytes())],link=reel)
    assert path and path.suffix=='.mp3' and continuation.probe(path)[1:]==(False,True),msg
    assert http.call_args_list[0].kwargs['params']['format']=='720' and http.call_count==3
    assert set(root.iterdir())-before=={path}
    path,_,msg=transfer('mp3',[response(ready),response(video)],poll,link=reel)
    assert not path and 'extraction failed' in msg and not list(root.glob('.reel-*'))
    for env in ('MARTLLM_API_KEY','VIVIX_API_KEY','KINOVI_API_KEY'):
        mock(patch.dict(os.environ,{env:''}))
    mock(patch.object(studio,'ROOT',root))
    mock(patch.object(studio,'load',return_value={'output':tmp}))
    mock(patch.object(studio,'save'))
    mock(patch.object(studio.studio_updates,'attach'))
    mock(patch.object(studio.keyring,'get_password',return_value=''))
    mock(patch.object(studio.Window,'refresh'))
    mock(patch.object(studio.Window,'refresh_balance'))
    question=mock(patch.object(QMessageBox,'question',return_value=QMessageBox.No))
    w=studio.Window()
    # Headless CI has no sound device. Let the playback clock run without an audio sink.
    w.player.setAudioOutput(None)
    w.show()
    w.prompt.setPlainText('Keep this draft')
    next(b for b in w.findChildren(QPushButton) if b.text()=='Downloader').click()
    d=w.downloads
    assert d.windowTitle().endswith('Downloader')
    d.player.setAudioOutput(None)
    QTest.qWait(100)
    assert d.engine.currentData()=='auto' and d.quality.currentData()=='best'
    d.source.setText(source)
    http.reset_mock()
    def settle():
        for _ in range(400):
            QTest.qWait(10)
            if not w.jobs:return
        raise AssertionError('Download task did not finish')
    with patch.object(api,'local_command',return_value=[]),patch.object(api,'run_local') as run:
        d.submit.click()
        assert not run.called and not http.called
    with patch.object(api,'local_command',return_value=['test']),patch.object(api,'run_local') as run:
        run.return_value=(([480,1080],True),'Checked')
        d.check_formats.click()
        settle()
        assert d.quality.count()==3 and d.quality.itemData(2)=='1080'
        d.source.setText(reel)
        assert d.quality.count()>3
        d.engine.setCurrentIndex(d.engine.findData('local'))
        run.return_value=(None,'Unavailable')
        d.submit.click()
        settle()
        assert not d.fallback.isVisible() and not http.called
        d.engine.setCurrentIndex(d.engine.findData('auto'))
        def canceled(action,src,fmt,folder,stop,report):
            stop.wait(2)
            return None,'Stopped locally.'
        run.side_effect=canceled
        d.submit.click()
        d.submit.click()
        settle()
        assert not d.fallback.isVisible() and not http.called
        run.side_effect=None
        d.submit.click()
        settle()
        assert d.fallback.isVisible() and not http.called
        d.fallback.click()
        assert d.engine.currentData()=='api' and not http.called
    assert d.submit.text()=='Connect API key' and d.quality.currentData()=='720'
    d.key=secret
    d.sync()
    d.kind.setCurrentText('Audio')
    assert d.quality.currentData()=='mp3'
    d.source.setText(reel)
    assert d.quality.count()==1 and 'locally' in d.hint.text()
    d.source.setText(facebook)
    assert 'Experimental' in d.platform_label.text()
    d.source.setText(tiktok)
    d.kind.setCurrentText('Video')
    assert d.quality.count()==1 and d.quality.currentData()=='720'
    d.source.setText(source)
    assert d.quality.count()==16
    d.kind.setCurrentText('Audio')
    assert d.quality.count()==9
    http.reset_mock()
    d.submit.click()
    assert not http.called
    question.return_value=QMessageBox.Yes
    http.side_effect=[response(job),response(ready),response(mp3)]
    d.submit.click()
    for _ in range(400):
        QTest.qWait(10)
        if not w.jobs:break
    assert d.path and d.path.parent==root/'Downloads' and d.stack.currentIndex()==2,d.status.text()
    d.archive.click()
    assert w.library.items[-1]['kind']=='Audio'
    d.preview.click()
    assert w.last==d.path and w.prompt.toPlainText()=='Keep this draft'
    d.show()
    d.kind.setCurrentText('Video')
    http.side_effect=[response(job),response(ready),response(video)]
    d.submit.click()
    for _ in range(400):
        QTest.qWait(10)
        if not w.jobs:break
    assert d.path.suffix=='.mp4' and d.player.source().isEmpty() and d.play.isEnabled()
    d.play.click()
    assert d.player.source().toLocalFile()==str(d.path.resolve())
    QTest.qWait(200)
    d.archive.click()
    assert w.library.items[-1]['kind']=='Video'
    d.hide()
    w.close()
print('Download checks passed')
