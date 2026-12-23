"""Offline tests with simulated Windows shell folders and COM calls."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import install_shortcuts as setup


class Shortcuts(unittest.TestCase):
    def test_install(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(setup.c, 'windll', create=True) as shell, \
                patch.object(setup, 'shortcut_folder') as folder, patch.object(setup, 'invoke') as invoke:
            root = Path(tmp) / 'Jay Studio'
            root.mkdir()
            target = root / 'pythonw.exe'
            target.touch()
            desktop, programs = root / 'Desktop', root / 'Programs'
            desktop.mkdir()
            programs.mkdir()
            folder.side_effect = {16: desktop, 2: programs}.__getitem__
            shell.ole32.CoInitializeEx.return_value = 0
            shell.ole32.CoCreateInstance.return_value = 0
            with patch.object(setup, 'TARGET', target):
                self.assertEqual(setup.install(), 0)
                args = [call.args[3] for call in invoke.call_args_list if len(call.args)>3]
                for path in (desktop, programs):
                    link = path / 'JUSTJAY Studio.lnk'
                    self.assertIn(str(link), args)
                    link.touch()
                for value in (str(target), str(setup.ICON), str(setup.ROOT), f'"{setup.SCRIPT}"'):
                    self.assertEqual(args.count(value), 2)
                invoke.reset_mock()
                self.assertEqual(setup.install(), 0)
                invoke.assert_not_called()
                folder.side_effect = [PermissionError('blocked'), programs]
                link.unlink()
                self.assertEqual(setup.install(), 1)
                self.assertTrue(invoke.called)
                self.assertEqual(shell.ole32.CoUninitialize.call_count, 3)

    def test_setup_order(self):
        batch = (setup.ROOT / 'Install.bat').read_text()
        launch = batch.split('\n:launch\n')[1].split('call Start.bat')[0]
        self.assertIn('tools\\install_shortcuts.py', launch)
        self.assertNotIn('exit /b', launch)
        self.assertNotIn('install_shortcuts', (setup.ROOT / 'Start.bat').read_text())


if __name__ == '__main__':
    unittest.main()
