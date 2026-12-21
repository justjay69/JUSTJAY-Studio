"""Local Story References UI, persistence, and continuation tag tests."""
import os,sys,tempfile,json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s
from workbench import Story,merge_story
import continuation as st

if __name__=='__main__':
    app=s.QApplication([])
    with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s,'load',return_value={}),patch.object(s,'save'),patch.object(s.keyring,'get_password',return_value=''):
        root=Path(tmp)
        w=s.Window()
        page=w.story_page=Story(w)
        items=[]
        for i in range(3):
            p=root/f'{i}.png'
            pix=s.QPixmap(80,80)
            pix.fill(s.QColor(120,i*70,90))
            assert pix.save(str(p))
            items.append(w.library.add(p,'Image'))
        with patch.object(s.QFileDialog,'getOpenFileNames',return_value=([str(root/'0.png')],'')):
            page.pick_files('Image')
        def choose(d):
            grid=d.findChild(s.QListWidget,'mediaGrid')
            grid.selectAll()
            next(b for b in d.findChildren(s.QPushButton) if b.text()=='Add to references').click()
        with patch.object(s.QDialog,'exec',choose):page.pick_library()
        assert len(page.assets)==3 and not w.refs
        w.cameos.profiles['guest']=dict(name='Guest',enabled=['primary'],assets={'primary':items[0]['id']},description='')
        w.cameos.changed()
        for editor in (page.notes,page.action):
            assert {'@Guest','@Image1','@Image2','@Image3'}<={tag for tag,_,_ in editor.choices()}
        page.notes.setPlainText('C1=@Image2 @Guest')
        page.action.setPlainText('Follow @Image3')
        page.tiles.setCurrentRow(0)
        page.remove_refs()
        assert page.notes.toPlainText()=='C1=@Image1 @Guest' and page.action.toPlainText()=='Follow @Image2'
        page.show()
        app.processEvents()
        assert page.tiles.isVisible() and page.notes.height()>35
        src=root/'clip.mp4'
        audio=root/'voice.wav'
        st.execute(['-f','lavfi','-i','color=red:s=320x180:d=2','-c:v','libx264',str(src)])
        st.execute(['-f','lavfi','-i','sine=duration=1',str(audio)])
        page.attach([w.library.add(src,'Video'),w.library.add(audio,'Audio')])
        page.action.setPlainText('Follow @Image2 @Video1 @Audio1')
        story=str(root/'new.jjstory')
        with patch.object(s.QFileDialog,'getSaveFileName',return_value=(story,'')):assert page.save()
        page.new()
        assert not page.assets
        with patch.object(s.QFileDialog,'getOpenFileName',return_value=(story,'')):page.load()
        assert len(page.assets)==4
        page.prepare()
        assert len(w.refs)==5 and w.refs[0][2]==w.library.path(items[1])
        assert '@Guest' in w.prompt.toPlainText()
        base=[w.refs[0],('Video','Reference',root/'tail.mp4')]
        refs,text=merge_story(base,list(page.references()),page.action.toPlainText())
        assert len(refs)==5 and text=='Follow @Image2 @Video2 @Audio1'
        refs,text=merge_story([('Image','First frame',root/'start.png')],list(page.references()),'@Image1 @Image2 @Guest')
        assert text=='@Image2 @Image3 @Guest'
        page.clips=[SimpleNamespace(path=src)]
        w.provider='vivix'
        w.fields={"aspect_ratio":s.QLineEdit()}
        def inspect(d):
            method=d.findChild(s.QComboBox)
            assert method.currentData()=='video' and not method.model().item(0).isEnabled()
            return 1
        w.task=lambda work,done:done(work(lambda status:None))
        with patch.object(s.QDialog,'exec',inspect),patch.object(s,'ROOT',root):
            w.continue_video(story_action=page.notes.toPlainText()+'\n'+page.action.toPlainText())
        assert 'final frame of @Video1' in w.prompt.toPlainText()
        assert 'Follow @Image2 @Video2 @Audio1' in w.prompt.toPlainText()
        assert [p for k,_,p in w.refs if k=='Video'][1]==w.library.path(w.library.add(src,'Video'))
        assert '@Video1' in page.action.toPlainText()
        for loader in reversed(page.tile_media):loader.close()
        w.player.stop()
        print('PASS')
