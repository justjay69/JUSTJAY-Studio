"""Run with an optional local 12-second MP4 to exercise real playback."""
import os,sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication,QWidget,QPlainTextEdit
from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from modern_ui import MODERN
from workbench import Story

class Prompt(QPlainTextEdit):
    def set_cameos(self,cameos):pass

if __name__=='__main__':
    app=QApplication([])
    app.setStyleSheet(MODERN)
    owner=QWidget()
    owner.library=SimpleNamespace(root=Path.cwd())
    owner.prompt=Prompt()
    owner.cameos=[]
    story=Story(owner)
    story.show()
    app.processEvents()
    assert not story.full.isEnabled()
    story.transport.setEnabled(True)
    story.loop.click()
    assert story.player.loops()==-1
    story.loop.click()
    assert story.player.loops()==1
    story.mute.click()
    assert story.sound.isMuted()
    story.mute.click()
    story.volume.setValue(35)
    assert abs(story.sound.volume()-.35)<.001 and not story.sound.isMuted()
    story.speed.setCurrentIndex(1)
    assert story.player.playbackRate()==.5
    if len(sys.argv)>1:
        for title in ('Scene 1   /   Original','Story preview'):
            story.show_clip(Path(sys.argv[1]).resolve(),title)
            QTest.qWait(400)
            assert story.clock.text()=='0:00 / 0:12',story.clock.text()
            story.full.click()
            QTest.qWait(100)
            assert story.viewer.window() is story.full_dialog and story.video.isVisible()
            QTest.mouseClick(story.slider,Qt.LeftButton,pos=story.slider.rect().center())
            QTest.qWait(400)
            assert story.player.isPlaying() and 5700<story.player.position()<6800
            story.toggle.click()
            pos=story.player.position()
            QTest.keyClick(story.full_dialog,Qt.Key_Escape)
            QTest.qWait(100)
            assert story.viewer.window() is story and story.video.isVisible()
            assert story.player.position()==pos and not story.player.isPlaying()
            QTest.mouseDClick(story.video,Qt.LeftButton)
            assert story.full_dialog
            story.full.click()
            assert story.full_dialog is None
    story.player.stop()
    print('PASS')
