"""Adding references must not grow the dialog or displace the timeline."""
import os,sys
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QPoint
from test_story_player import QApplication,QWidget,Prompt,MODERN,Story

if __name__=='__main__':
    app=QApplication([])
    app.setStyleSheet(MODERN)
    owner=QWidget()
    owner.library=SimpleNamespace(root=Path.cwd())
    owner.prompt=Prompt()
    owner.cameos=[]
    page=Story(owner)
    page.show()
    for width,height in [(1220,775),(1120,650),(1024,600),(1440,920)]:
        page.assets=[]
        page.refresh_refs()
        page.resize(width,height)
        app.processEvents()
        before=page.strip.geometry()
        for n in (1,36,0):
            page.assets=[('Image',str(i)) for i in range(n)]
            page.refresh_refs()
            app.processEvents()
            page.reveal_refs()
            app.processEvents()
            assert page.width()<=width and page.height()<=height and page.strip.geometry()==before
            assert before.bottom()<height
            for widget in (page.prepare_btn,page.output,page.slider):
                assert widget.mapTo(page,QPoint(0,widget.height())).y()<=before.top()
            assert page.scene_scroll.horizontalScrollBar().maximum()==0
            if n:
                assert page.tiles.mapTo(page.scene_scroll.viewport(),QPoint(0,page.tiles.height())).y()<=page.scene_scroll.viewport().height()
    print('PASS')
