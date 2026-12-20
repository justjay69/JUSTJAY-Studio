"""Exercise export routing without starting the player."""
from datetime import date
from pathlib import Path
import sys, tempfile, unittest
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workbench as wb

class StoryOutput(unittest.TestCase):
    def test_destinations(self):
        with tempfile.TemporaryDirectory() as tmp:
            page=Mock(root=Path(tmp)/'Stories',cache=None)
            root=Path(tmp)/'Custom'
            page.w.output.return_value=root
            page.w.library.add.return_value={'category':'Generated Media'}
            page.run.side_effect=lambda message,work:work()
            for enabled,preview,folder in [(True,False,root/date.today().isoformat()),
                                           (False,False,root),(True,True,page.root/'Previews')]:
                page.w.date_folders.isChecked.return_value=enabled
                with patch.object(wb.st,'render',return_value=folder/'output.mp4') as render:
                    wb.Story.export(page,preview)
                    render.assert_called_once_with(page.clips,page.edits,folder,preview)
            self.assertEqual(page.w.library.add.call_count,2)

if __name__=='__main__':unittest.main()
