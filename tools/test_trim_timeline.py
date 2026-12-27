"""Exercise Trim without a codec, media file or provider account."""
import os
import sys
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import workbench as wb
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest


class Player(wb.QMediaPlayer):
    def setSource(self, url):
        self.ms = 0

    def isSeekable(self):
        return True

    def setPosition(self, ms):
        self.ms = ms
        self.positionChanged.emit(ms)

    def position(self):
        return getattr(self, 'ms', 0)


def check(window, seconds, position):
    with patch.object(wb.st, 'probe', return_value=(seconds, True, True)), \
            patch.object(wb, 'QMediaPlayer', Player):
        dialog = wb.TrimVideo(window, Path(__file__))
    dialog.show()
    app.processEvents()
    slider = dialog.seek
    full = round(seconds * 1000)
    for reported in (None, 0, full * 1000, full):
        if reported is not None:
            dialog.player.durationChanged.emit(reported)
        dialog.player.setPosition(position)
        assert dialog.clock.text() == f'{position/1000:.3f} s'
        assert slider.maximum() == full and slider.value() == position
    dialog.mark(dialog.start)
    assert dialog.start.value() == position / 1000
    dialog.player.durationChanged.emit(0)
    QTest.mouseClick(slider, Qt.LeftButton, Qt.NoModifier,
                     QPoint(slider.width() // 2, slider.height() // 2))
    assert abs(dialog.player.position() - full / 2) < full * .01
    dialog.reset()
    assert slider.value() == 0 and slider.maximum() == full
    assert dialog.end.value() == seconds
    dialog.reject()


if __name__ == '__main__':
    app = wb.QApplication([])
    window = wb.QWidget()
    window.audio = wb.QAudioOutput(window)
    window.player = wb.QMediaPlayer(window)
    window.preview_filename = lambda path: path.name
    for case in [(35.930, 5368), (12.870, 3429), (40, 33000)]:
        check(window, *case)
    print('Trim timeline checks passed')
