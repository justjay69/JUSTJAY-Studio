"""Check file filtering and generation recovery with no provider connection."""
import json, os, sys, tempfile
from pathlib import Path
from unittest.mock import Mock, patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s
from PySide6.QtCore import QDir

class Harness(s.QWidget):
    creation_actions=s.Window.creation_actions
    open_creation=s.Window.open_creation
    load_project=s.Window.load_project

if __name__=='__main__':
    app=s.QApplication([])
    w=Harness()
    with tempfile.TemporaryDirectory() as folder, patch.object(s.QFileDialog,'getOpenFileName') as choose:
        root=Path(folder)
        w.output=lambda: root
        w.restore_project=Mock()
        media=root/'W1.2_633031.mp4'
        media.touch()
        manifest=media.with_suffix('.json')
        manifest.write_text(json.dumps({'request':{},'outputs':[media.name]}))
        def dialog(d):
            button=next(b for b in d.findChildren(s.QPushButton) if b.text()=='Restore original generation')
            assert button.isEnabled()==manifest.exists()
            if button.isEnabled():button.click()
            else:d.reject()
        choose.return_value=(str(media),'')
        with patch.object(s.QDialog,'exec',dialog):
            w.open_creation()
            w.restore_project.assert_called_once_with(manifest)
            flt=choose.call_args.args[3]
            assert ';;' not in flt
            patterns=flt.split('(')[1].rstrip(')').split()
            assert QDir(folder).entryList(patterns,QDir.Files)==[media.name]
            assert all(QDir.match(patterns,name) for name in ('clip.MP4','voice.wav','still.jpg'))
            w.restore_project.reset_mock()
            manifest.unlink()
            w.open_creation()
            w.restore_project.assert_not_called()
        choose.return_value=(str(manifest),'')
        with patch.object(s,'ROOT',root):
            w.load_project()
        assert choose.call_args.args[3]=='JSON (*.json)'
        w.restore_project.assert_called_once_with(manifest)
    print('PASS')
