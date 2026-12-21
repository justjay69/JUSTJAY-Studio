"""Exercise the expanded grid without a live account or library."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio as s
from PySide6.QtCore import QPoint,QItemSelectionModel

if __name__=='__main__':
    app=s.QApplication([])
    with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s,'load',return_value={}),patch.object(s,'save'),patch.object(s.keyring,'get_password',return_value=''):
        w=s.Window()
        for i in range(36):
            path=Path(tmp)/f'asset{i}.png'
            pix=s.QPixmap(480,320)
            pix.fill(s.QColor.fromHsv(i*10,190,195))
            assert pix.save(str(path))
            w.refs.append(('Image','Reference',path))
        w.render_refs()
        w.show()
        app.processEvents()
        def check(d):
            grid=d.findChild(s.QListView)
            sizes=d.findChild(s.QComboBox)
            assert grid.model().rowCount()==36 and grid.indexAt(QPoint(70,60)).isValid()
            assert sizes.currentText()=='Medium'
            for i in range(4):
                sizes.setCurrentIndex(i)
                assert grid.iconSize().width()==sizes.currentData()
            assert grid.verticalScrollBar().maximum()>0
            assert w.list.item(0).icon().availableSizes()[0].width()==352
            grid.setCurrentIndex(grid.model().index(33,0))
            assert w.selected_reference()==33
            grid.selectionModel().select(grid.model().index(34,0),QItemSelectionModel.Select)
            assert len(w.list.selectedIndexes())==2
            next(b for b in d.findChildren(s.QPushButton) if b.text()=='Remove').click()
            assert len(w.refs)==34 and w.refs[-1][2].name=='asset35.png'
            grid.setCurrentIndex(grid.model().index(33,0))
            next(b for b in d.findChildren(s.QPushButton) if b.text()=='Insert tag').click()
        def reopen(d):
            assert d.findChild(s.QComboBox).currentText()=='Extra large'
            assert d.findChild(s.QListView).currentIndex().row()==33
            d.reject()
        def run(d):
            d.show()
            app.processEvents()
            actions.pop(0)(d)
        actions=[check,reopen]
        with patch.object(s.QDialog,'exec',run):
            w.expand_references()
            assert '@Image34' in w.prompt.toPlainText()
            assert w.list.iconSize().width()==68
            w.expand_references()
        w.hide()
        print('PASS')
