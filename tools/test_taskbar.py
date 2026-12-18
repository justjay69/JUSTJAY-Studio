"""Offline Windows shell checks, including direct updater launch."""
from pathlib import Path
import sys, unittest, runpy
from unittest.mock import patch, Mock

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import studio_caption as caption
from PySide6.QtWidgets import QApplication

class Taskbar(unittest.TestCase):
    def test_windows(self):
        log=Mock()
        with patch.object(caption.sys,'platform','win32'), patch.object(caption.ctypes,'WinDLL',create=True) as dll:
            setter=dll.return_value.SetCurrentProcessExplicitAppUserModelID
            setter.return_value=0
            caption.set_taskbar_identity(log)
            dll.assert_called_once_with('shell32')
            setter.assert_called_once_with('JustJay.Studio.Desktop')
            log.assert_not_called()
            setter.return_value=-1
            caption.set_taskbar_identity(log)
            log.assert_called_once()
            dll.side_effect=OSError('unavailable')
            caption.set_taskbar_identity(log)
            self.assertEqual(log.call_count,2)

    def test_direct_start(self):
        # Stop at the shell call so no application window or network job starts.
        class ReachedIdentity(Exception):pass
        def check(log):
            self.assertIsNone(QApplication.instance())
            raise ReachedIdentity
        with patch.object(caption,'set_taskbar_identity',check),self.assertRaises(ReachedIdentity):
            runpy.run_path(str(root/'studio.py'),run_name='__main__')

if __name__=='__main__':unittest.main()
