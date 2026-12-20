"""Mouse tests for Studio's shared playback slider."""
import os,sys
from pathlib import Path
from unittest.mock import Mock
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from modern_ui import MODERN
from workbench import PlaybackSlider

if __name__=='__main__':
    app=QApplication([])
    app.setStyle('Fusion')
    app.setStyleSheet(MODERN)
    player=Mock()
    player.duration.return_value=12000
    player.position.return_value=0
    player.isSeekable.return_value=True
    bar=PlaybackSlider(player)
    bar.resize(600,32)
    bar.show()
    app.processEvents()
    def click(x):
        QTest.mouseClick(bar,Qt.LeftButton,pos=QPoint(x,16))
    click(300)
    assert abs(bar.value()-6000)<40,bar.value()
    player.setPosition.assert_called_with(bar.value())
    player.play.assert_called_once()
    player.reset_mock()
    QTest.mousePress(bar,Qt.LeftButton,pos=QPoint(300,16))
    QTest.mouseMove(bar,QPoint(450,16))
    bar.follow(500)
    QTest.mouseRelease(bar,Qt.LeftButton,pos=QPoint(450,16))
    assert 8900<bar.value()<9200,bar.value()
    player.play.assert_not_called()
    click(1)
    assert bar.value()==0
    click(599)
    assert bar.value()==12000
    click(150)
    assert 2800<bar.value()<3100
    player.reset_mock()
    player.isSeekable.return_value=False
    click(300)
    bar.setRange(0,0)
    click(300)
    player.play.assert_not_called()
    player.setPosition.assert_not_called()
    print('PASS')
