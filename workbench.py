from PySide6.QtWidgets import (QLabel, QPushButton,QMenu,QApplication,QFrame,
    QVBoxLayout,QHBoxLayout,QSizePolicy,QWidget)
from PySide6.QtGui import QPainter,QLinearGradient,QColor,QPolygonF,QFont,QPen,QPixmap
from PySide6.QtCore import Qt,QPointF,QRectF
import random,math

class Screen(QLabel):
    def paintEvent(self,event):
        if self.text()!='Your creations appear here':
            return super().paintEvent(event)
        w,h=self.width(),self.height()
        if w<2 or h<2:return
        p=QPainter(self)
        landscape(p,w,h)
        p.setPen(QColor('#f3efff'))
        font=QFont('Segoe UI')
        font.setPixelSize(21)
        font.setBold(True)
        p.setFont(font)
        p.drawText(QRectF(0,h*.29,w,34),Qt.AlignCenter,'Your preview will appear here')
        font.setPixelSize(13)
        font.setBold(False)
        p.setFont(font)
        p.setPen(QColor('#d7d2ef'))
        p.drawText(QRectF(0,h*.29+34,w,23),Qt.AlignCenter,'Open a creation or generate a new one')
        p.end()

def landscape(p,w,h):
    p.setRenderHint(QPainter.Antialiasing)
    sky=QLinearGradient(0,0,w*.045,h)
    for t,col in [(0,'#0c1028'),(.45,'#22204b'),(.57,'#533876'),(.72,'#c87598'),(.81,'#ffc99e'),(1,'#30294b')]:
        sky.setColorAt(t,QColor(col))
    p.fillRect(QRectF(0,0,w,h),sky)
    rng=random.Random(82)
    p.setPen(Qt.NoPen)
    for _ in range(220):
        p.setBrush(QColor(216,220,255,rng.randint(40,200)))
        rad=rng.uniform(.25,1.1)
        p.drawEllipse(QPointF(rng.random()*w,rng.random()*h*.59),rad,rad)
    p.setBrush(QColor('#ffddc3'))
    p.drawEllipse(QPointF(.69*w,.68*h),.087*h,.087*h)
    for j,color in enumerate(['#694778','#463462','#312651','#201e3e','#111429','#0a0e20']):
        pts=[QPointF(0,h)]
        for i in range(301):
            x=i/300
            y=.73+j*.063-abs(x-.64)*.45
            y+=sum(.065*math.sin(x*10*2**k+3.9*j+2*k)/2**k for k in range(6))
            pts.append(QPointF(x*w,y*h))
        pts.append(QPointF(w,h))
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF(pts))

class Comet(QWidget):
    """Paint the landscape once per size. Animate only while visible."""
    def __init__(self):
        super().__init__()
        from PySide6.QtCore import QTimer
        self.frames=QTimer(self)
        self.frames.timeout.connect(self.update)
        self.sky=QPixmap()
        self.action='Generating'

    def showEvent(self,event):
        self.frames.start(40)

    def hideEvent(self,event):
        self.frames.stop()
        self.sky=QPixmap()

    def paintEvent(self,event):
        import time
        from PySide6.QtGui import QRadialGradient
        w,h=self.width(),self.height()
        if self.sky.size()!=self.size():
            self.sky=QPixmap(self.size())
            painter=QPainter(self.sky)
            landscape(painter,w,h)
            painter.end()
        p=QPainter(self)
        p.drawPixmap(0,0,self.sky)
        p.setRenderHint(QPainter.Antialiasing)
        t=time.monotonic()
        x=(t/5%1*1.5-.12)*w
        y=h*(.13+.08*math.sin(x/w*3))
        tail=QLinearGradient(x-w*.32,y-23,x,y)
        tail.setColorAt(0,QColor(145,108,255,0))
        tail.setColorAt(.68,QColor('#b791ff'))
        tail.setColorAt(1,QColor('#82ffec'))
        p.setPen(QPen(tail,2.5))
        p.drawLine(QPointF(x-w*.32,y-23),QPointF(x,y))
        glow=QRadialGradient(x,y,22)
        glow.setColorAt(0,QColor('white'))
        glow.setColorAt(.16,QColor('#78ffef'))
        glow.setColorAt(1,QColor(81,222,255,0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(x,y),22,22)
        p.fillRect(0,0,w,3,QColor('#453963'))
        p.fillRect(QRectF((w*.36)*(1+math.sin(t*2)),0,w*.28,3),QColor('#82ffec'))
        for offset,size,label in [(0,20,self.action+'…'),(29,13,'Your result will appear here when ready')]:
            font=QFont('Segoe UI')
            font.setPixelSize(size)
            font.setBold(offset==0)
            p.setFont(font)
            area=QRectF(0,h*.30+offset,w,27)
            p.setPen(QColor('#221837'))
            p.drawText(area.translated(0,1),Qt.AlignCenter,label)
            p.setPen(QColor('#faf7ff'))
            p.drawText(area,Qt.AlignCenter,label)
        p.end()

DIALOG_THEME="""
QDialog {background:#272d43; color:#f4f5ff; border:2px solid #ad9fe8;}
QDialog QLabel, QDialog QCheckBox, QDialog QRadioButton, QDialog QDialogButtonBox {background:transparent;}
QDialog QGroupBox {background:#1c2236; border:1px solid #545d7b; border-radius:9px; margin-top:10px; padding:8px;}
QDialog QGroupBox::title {subcontrol-origin:margin; left:9px; color:#e1dbff; padding:0 4px;}
QDialog QPushButton {background:#363d59; border:1px solid #596580; color:#f5f6ff;}
QDialog QPushButton:hover {background:#49446b; border-color:#b9a7ff;}
QDialog QPushButton:focus {border-color:#c3adff;}
QDialog QPushButton:disabled {background:#242b40; color:#97a1bd; border-color:#434c66;}
QDialog QLineEdit, QDialog QComboBox, QDialog QSpinBox, QDialog QDoubleSpinBox,
QDialog QPlainTextEdit, QDialog QTextEdit, QDialog QListWidget, QDialog QTreeWidget, QDialog QTableWidget {
background:#151b2d; border-color:#59627f; selection-background-color:#59438d;}
QDialog QLineEdit:focus, QDialog QPlainTextEdit:focus, QDialog QComboBox:focus {border-color:#b5a5fa;}
QComboBox QAbstractItemView {background:#292f46; color:#f4f5ff; border:1px solid #b5a5fa; selection-background-color:#62499b;}
"""

THEME="""
QWidget#desk {background:#0a0c14;}
QWidget#compose,QWidget#monitor,QFrame#dock,QFrame#mast {
background:#171927;border:1px solid #303449;border-radius:16px;}
QWidget#compose QWidget,QWidget#monitor QWidget,QFrame#dock QWidget,QFrame#mast QWidget {background-color:transparent;}
QWidget#compose QPlainTextEdit { background:#0e101c;border:1px solid #423659;border-radius:12px;padding:14px;font-size:16px; }
QWidget#compose QPlainTextEdit:focus {border-color:#aa83ff;}
QWidget#compose QPushButton,QWidget#monitor QPushButton,QFrame#mast QPushButton,QFrame#dock QPushButton,QToolButton {
background:#23263a;color:#e6e5fc;border:1px solid #363c55;border-radius:8px;padding:7px 12px;}
QWidget#compose QPushButton:hover,QWidget#monitor QPushButton:hover,QFrame#mast QPushButton:hover,QFrame#dock QPushButton:hover,QToolButton:hover {background:#383058;border-color:#9570f4;}
QWidget#compose QPushButton:checked {background:#493284;}
QWidget#monitor QPushButton:disabled,QFrame#dock QPushButton:disabled {background:#1b1e2b;color:#777e9b;border-color:#2b3044;}
QFrame#mast QPushButton#action,QFrame#dock QPushButton#generate:enabled {
background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #693ee0,stop:1 #a057f3);
border:1px solid #a17aff;font-weight:bold;color:white;}
QFrame#mast QPushButton#action:hover,QFrame#dock QPushButton#generate:hover:enabled {background:#a373ff;}
QFrame#dock QPushButton#generate {font-size:17px;padding:11px 32px;}
QFrame#dock QPushButton#generate:disabled {background:#392f58;color:#b7a6db;}
QWidget#compose QComboBox,QWidget#compose QLineEdit,QWidget#compose QSpinBox,QWidget#monitor QPlainTextEdit,QFrame#mast QComboBox,QFrame#dock QLineEdit,QFrame#dock QComboBox,QFrame#dock QSpinBox {background:#101320;border:1px solid #393d55;padding:7px 9px;}
QWidget#compose QLabel#sectionHeading,QWidget#monitor QLabel#sectionHeading {font-size:17px;color:#f6f3ff;font-weight:700;padding:4px 0;}
QWidget#monitor QLabel#stage {background:#080911;border-radius:9px;}
QMenu {background:#292f46;border:1px solid #b5a5fa;padding:6px;}
QMenu::item {padding:9px 28px 9px 15px;border-radius:5px;}
QMenu::item:selected {background:#62499b;}
QSplitter::handle {background:#0a0c14;}
QSplitter::handle:hover {background:#584879;}
"""
def dropdown_theme(app):
    # Qt's native arrow button paints square corners over the rounded field.
    # Keep one transparent high-resolution chevron for this app session.
    from PySide6.QtCore import QTemporaryDir
    if not hasattr(app,'_dropdown_assets'):
        app._dropdown_assets=QTemporaryDir()
    folder=app._dropdown_assets
    if not folder.isValid():return ''
    path=folder.filePath('chevron.png')
    icon=QPixmap(48,32)
    icon.fill(Qt.transparent)
    painter=QPainter(icon)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor('#c7cbe4'),7,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
    painter.drawPolyline(QPolygonF([QPointF(6,7),QPointF(24,25),QPointF(42,7)]))
    painter.end()
    if not icon.save(path):return ''
    return """
    QComboBox::drop-down {background:transparent; border:none; width:21px;}
    QComboBox::down-arrow {image:url("%s"); width:12px; height:8px;}
    """ % path

def arrange(o,outer,top,tools,split,left,right,l,r,prompt_header,toggle):
    o.setWindowTitle('JUSTJAY Studio   /   0.10.28 Alpha')
    o.centralWidget().setObjectName('desk')
    outer.setContentsMargins(14,10,14,8)
    outer.setSpacing(10)
    o.shell.nav_scroll.hide()
    o.shell.collapse.hide()
    o.shell.body.setSpacing(0)
    split.setSizes([640,760])
    split.setHandleWidth(14)
    left.setObjectName('compose')
    right.setObjectName('monitor')
    for panel,layout in [(left,l),(right,r)]:
        panel.setAttribute(Qt.WA_StyledBackground)
        layout.setContentsMargins(18,15,18,16)
        layout.setSpacing(10)
    # The model filter controls remain reachable from their original toggle.
    o.filter_toggle.setChecked(False)
    o.filter_panel.hide()
    o.model.setPlaceholderText('Choose a model…')
    o.model.setMinimumContentsLength(10)
    o.prompt.setPlaceholderText('Describe the shot, action and dialogue…\n\nType @ to insert a reference.')
    o.counter.setStyleSheet('color:#969dbb;')
    o.info.setStyleSheet('color:#afa9cc;')
    o.picture.setObjectName('stage')
    o.filename.setStyleSheet('color:#b2b6ce;')
    o.filename.setText('No media loaded')
    # Compose first, with the reference tray immediately beneath the editor.
    l.removeItem(prompt_header)
    l.removeWidget(o.prompt)
    l.removeWidget(o.naming_panel)
    k=l.indexOf(o.info)+1
    l.insertLayout(k,prompt_header)
    l.insertWidget(k+1,o.naming_panel)
    l.insertWidget(k+2,o.prompt,1)
    o.prompt.setMinimumHeight(135)
    o.prompt.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored)
    l.setSpacing(7)
    o.settings_panel.setStyleSheet('QWidget {background:#131522;} QLabel {background:transparent;}')
    o.settings_panel.layout().setContentsMargins(14,8,14,10)
    buttons={b.text():b for b in o.shell.sidebar.findChildren(QPushButton)}
    def menu(title,entries):
        b=QPushButton(title)
        m=QMenu(b)
        b.setMenu(m)
        for key in entries:
            target=buttons[key]
            action=m.addAction(key)
            action.triggered.connect(target.click)
            m.aboutToShow.connect(lambda a=action,t=target:(a.setVisible(not t.isHidden()),a.setEnabled(t.isEnabled())))
        return b
    # Keep original button slots and provider-specific visibility.
    brand=top.itemAt(0).widget()
    brand.setText('◢  JUSTJAY  STUDIO')
    brand.setStyleSheet('font-size:19px;font-weight:800;color:#e1d7ff;padding-right:12px;')
    mast=QFrame()
    mast.setObjectName('mast')
    outer.removeItem(top)
    mast.setLayout(top)
    top.setContentsMargins(14,9,14,9)
    outer.insertWidget(0,mast)
    for i,key in enumerate(['Media library','History']):
        b=buttons[key]
        b.setIcon(QPixmap())
        top.insertWidget(1+i,b)
        b.show()
    top.insertWidget(3,menu('Project',['Save Project','Load Project','Open creation','Output folder']))
    studio_menu=menu('Studio',['Model info','Compare prices','Refresh balance','Vivix rates','API key','Open logs','User guide'])
    o.dm_button=QPushButton('Setup')
    o.dm_button.setAccessibleName('Dreamina account')
    o.dm_button.clicked.connect(o.dm_account_action)
    o.dm_button.hide()
    o.provider_select.currentIndexChanged.connect(lambda _:o.dm_button.setVisible(o.provider_select.currentData()=='dreamina'))
    top.insertWidget(top.indexOf(o.provider_select)+1,o.dm_button)
    top.addWidget(studio_menu)
    import studio_updates
    studio_menu.menu().addAction('Dreamina setup…',o.dm_setup)
    studio_menu.menu().addAction('Open Dreamina canvas',o.dm_open_canvas)
    studio_updates.attach(o,studio_menu.menu())
    o.balance.setStyleSheet('color:#7ddcc7;font-weight:600;')
    o.balance.setSizePolicy(QSizePolicy.Preferred,QSizePolicy.Preferred)
    o.balance.setWordWrap(True)
    o.compact_actions.setStyleSheet("QPushButton,QToolButton {padding:7px 7px;}")
    o.optimize_images.setText('Auto-optimize')
    o.compact_actions.layout().addWidget(o.optimize_images)
    outer.removeItem(tools)
    o.shell.tools=tools
    # Group playback actions and remove the empty third row.
    grid=r.itemAt(r.count()-3).layout()
    grid.removeWidget(o.stop_wait)
    grid.addWidget(o.stop_wait,2,1)
    r.removeWidget(toggle)
    grid.addWidget(toggle,2,2)
    grid.setSpacing(7)
    o.stack.setMinimumHeight(180)
    o.job_label.setStyleSheet('color:#acb1c8;')
    o.statusBar().setSizeGripEnabled(False)
    o.job_label.clear()
    o.statusBar().addPermanentWidget(o.job_label)
    o.job_label.setMaximumWidth(600)
    dock=QFrame()
    dock.setObjectName('dock')
    bottom=QVBoxLayout(dock)
    bottom.setContentsMargins(16,10,16,10)
    outer.insertWidget(outer.indexOf(o.budget_panel),dock)
    bottom.addWidget(o.budget_panel)
    dock.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Maximum)
    actions=QHBoxLayout()
    bottom.addLayout(actions)
    actions.addWidget(o.price,1)
    actions.addWidget(o.qbtn)
    o.connect_provider=QPushButton('Connect Provider')
    o.connect_provider.setObjectName('generate')
    o.connect_provider.setMinimumHeight(46)
    o.connect_provider.setAutoDefault(False)
    o.connect_provider.clicked.connect(o.settings)
    actions.addWidget(o.connect_provider)
    actions.addWidget(o.gen)
    o.gen.setMinimumWidth(180)
    o.gen.setMaximumWidth(250)
    o.qbtn.setMinimumHeight(42)
    o.gen.setText('Generate')
    o.qbtn.setAutoDefault(False)
    app=QApplication.instance()
    app.setStyleSheet(app.styleSheet()+THEME+DIALOG_THEME+dropdown_theme(app))


# Story Studio workspace
"""Story Studio. A local edit list, with generation delegated to Create."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,uuid
from datetime import date
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt,QUrl,QTimer,QSize,QEvent
from PySide6.QtGui import QImage,QPixmap,QIcon
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from PySide6.QtMultimedia import QVideoSink
from PySide6.QtGui import QPainter,QColor

class PlaybackSlider(QSlider):
    """Optionally start playback on track clicks. Handle drags always seek."""
    def __init__(self,player,*,play_on_click=True):
        self.play_on_click=play_on_click
        super().__init__(Qt.Horizontal)
        self.player=player
        self.track_press=False
        self.setRange(0,player.duration())
        self.setValue(player.position())
        self.sliderMoved.connect(player.setPosition)
        self.setToolTip('Click to play from here or drag the playhead to seek.'
                        if play_on_click else 'Click or drag to seek. Paused video stays paused.')

    def follow(self,position):
        if not self.isSliderDown():self.setValue(position)

    def mousePressEvent(self,event):
        if event.button()!=Qt.LeftButton:
            return super().mousePressEvent(event)
        if self.maximum()<=0 or not self.player.isSeekable():
            event.ignore()
            return
        opt=QStyleOptionSlider()
        self.initStyleOption(opt)
        handle=self.style().subControlRect(QStyle.CC_Slider,opt,QStyle.SC_SliderHandle,self)
        if handle.contains(event.position().toPoint()):
            return super().mousePressEvent(event)
        groove=self.style().subControlRect(QStyle.CC_Slider,opt,QStyle.SC_SliderGroove,self)
        self.origin=groove.left()+handle.width()//2
        self.span=max(1,groove.width()-handle.width())
        self.reverse=opt.upsideDown
        self.track_press=True
        self.setSliderDown(True)
        self.seek_at(event)

    def seek_at(self,event):
        offset=round(event.position().x())-self.origin
        target=QStyle.sliderValueFromPosition(self.minimum(),self.maximum(),offset,self.span,self.reverse)
        self.setSliderPosition(target)
        event.accept()

    def mouseMoveEvent(self,event):
        if self.track_press:self.seek_at(event)
        else:super().mouseMoveEvent(event)

    def mouseReleaseEvent(self,event):
        if not self.track_press or event.button()!=Qt.LeftButton:
            return super().mouseReleaseEvent(event)
        self.track_press=False
        self.seek_at(event)
        self.setSliderDown(False)
        if self.play_on_click and self.maximum()>0 and self.player.isSeekable():
            self.player.play()


class Monitor(QWidget):
    def __init__(self):
        super().__init__()
        self.image=QImage()
        self.sink=QVideoSink(self)
        self.sink.videoFrameChanged.connect(self.frame)
    def frame(self,f):
        if f.isValid():
            self.image=f.toImage()
            self.update()
    def paintEvent(self,event):
        painter=QPainter(self)
        painter.fillRect(self.rect(),QColor('#0c0e18'))
        if not self.image.isNull():
            rect=self.image.rect()
            rect.setSize(self.image.size().scaled(self.size(),Qt.KeepAspectRatio))
            rect.moveCenter(self.rect().center())
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawImage(rect,self.image)
        painter.end()

from workspace import write_json
import continuation as st

def picture(c,k=0,width=108,height=74):
    data=st.corrected(c.frames[k],c.color).tobytes()
    img=QImage(data,144,144,432,QImage.Format_RGB888)
    factor=min(width/c.size[0],height/c.size[1])
    return QPixmap.fromImage(img).scaled(*(max(1,int(v*factor)) for v in c.size),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)

def button(layout,text,fn,primary=False):
    b=QPushButton(text)
    if primary:b.setObjectName('primary')
    b.clicked.connect(lambda:fn())
    layout.addWidget(b)
    return b

def row(layout):
    r=QHBoxLayout()
    layout.addLayout(r)
    return r

def label(layout,text,style=''):
    l=QLabel(text)
    l.setTextFormat(Qt.PlainText)
    if style:l.setStyleSheet(style)
    layout.addWidget(l)
    return l

def open_story(w,send=False):
    w.player.pause()
    if not hasattr(w,'story_page'):w.story_page=Story(w)
    page=w.story_page
    if send:
        p=getattr(w,'last',None)
        if not p or not p.is_file() or p.suffix.lower() not in ('.mp4','.mov','.webm'):
            return QMessageBox.information(w,'Story Studio','Preview a video first.')
        page.add([p])
    page.refresh_refs()
    page.exec()

def run_media_task(parent,message,fn):
    class Wait(QDialog):
        def reject(self):pass
    box=Wait(parent);box.setWindowTitle(parent.windowTitle())
    col=QVBoxLayout(box);label(col,message)
    bar=QProgressBar();bar.setRange(0,0);bar.setMinimumWidth(340);col.addWidget(bar)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result=pool.submit(fn)
        clock=QTimer(box);clock.timeout.connect(lambda:box.accept() if result.done() else None)
        clock.start(60);box.exec();clock.stop();box.deleteLater()
        try:return result.result()
        except Exception as exc:QMessageBox.warning(parent,parent.windowTitle(),str(exc))

def remap_story(text,mapping):
    return TOKEN.sub(lambda m:mapping.get(m[0].lower(),m[0]),text)

def merge_story(base,entries,text):
    refs=list(base)
    mapping={}
    for tag,kind,path in entries:
        ref=(kind,'Reference',path)
        if ref not in refs:refs.append(ref)
        number=sum(k==kind for k,_,_ in refs[:refs.index(ref)+1])
        mapping[tag.lower()]=f'@{kind}{number}'
    return refs,remap_story(text,mapping)

class Story(QDialog):
    def __init__(self,w):
        super().__init__(w)
        self.w=w
        self.setWindowTitle('JUSTJAY Studio   /   Story Studio')
        self.setWindowFlags(self.windowFlags()|Qt.WindowMaximizeButtonHint)
        area=w.screen().availableGeometry()
        self.resize(min(1220,area.width()-32),min(775,area.height()-56))
        self.setStyleSheet(DIALOG_THEME+"""
        QDialog QGroupBox {background:#191b2b;border:1px solid #33374d;border-radius:14px;margin:0;padding:8px}
        QLabel {background:transparent;color:#d6d9ef}
        QPushButton {background:#25283d;color:#f2f0ff;border:1px solid #424762;border-radius:8px;padding:8px 12px}
        QPushButton:hover {background:#393057;border-color:#aa89fd}
        QPushButton:disabled {color:#777d95;background:#1b1d2b}
        QPushButton#primary:enabled {background:#7545dd;color:white;border-color:#9974ed;font-weight:600}
        QListWidget {background:#11131f;border-radius:10px;padding:4px;border:1px solid #30334a}
        QListWidget::item {background:#202338;border:1px solid #333957;border-radius:8px;padding:8px;margin:2px}
        QListWidget::item:selected {background:#403168;border-color:#b096ff;color:white}
        QPlainTextEdit,QLineEdit {background:#10121e;color:#f6f5ff;padding:8px;border:1px solid #393c57;border-radius:8px}
        """)
        self.root=w.library.root.parent/'Stories'
        self.clips=[];self.edits=[];self.cache=None;self.saved=None
        main=QVBoxLayout(self);main.setContentsMargins(18,16,18,16);main.setSpacing(12)
        top=row(main)
        label(top,'◢   STORY STUDIO','font-size:20px;font-weight:800;color:#e9e1ff;padding-right:16px')
        self.title=QLineEdit('Untitled story');top.addWidget(self.title,1)
        button(top,'New',self.new)
        button(top,'Open',self.load)
        button(top,'Save',self.save)
        button(top,'Back to Create',self.reject)
        mid=row(main)
        def panel(weight):
            group=QGroupBox()
            mid.addWidget(group,weight)
            return QVBoxLayout(group)
        # Keep the preview and timeline independent of the editor's content height.
        sidebar=panel(4)
        self.scene_scroll=QScrollArea()
        self.scene_scroll.setFrameShape(QFrame.NoFrame)
        self.scene_scroll.setWidgetResizable(True)
        self.scene_scroll.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored)
        self.scene_scroll.setMinimumWidth(328)
        self.scene_scroll.setStyleSheet('QScrollArea, QWidget#sceneContent {background:transparent;border:none}')
        content=QWidget()
        content.setObjectName('sceneContent')
        left=QVBoxLayout(content)
        left.setContentsMargins(0,0,4,0)
        left.setSpacing(5)
        self.scene_scroll.setWidget(content)
        sidebar.addWidget(self.scene_scroll,1)
        headline='font-size:17px;font-weight:700;color:white'
        label(left,'Next scene',headline)
        def section(title,hint):
            heading=label(left,title,'color:#bbb0ee;font-weight:600')
            label(left,hint,'color:#b8bfd8').setWordWrap(True)
            return heading

        def editor(title,hint,placeholder,weight):
            heading=section(title,hint)
            field=type(w.prompt)()
            field.set_cameos(w.cameos)
            field.setMinimumHeight(72)
            field.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Ignored)
            field.setAccessibleName(title)
            field.setAccessibleDescription(hint)
            heading.setBuddy(field)
            field.setPlaceholderText(placeholder)
            left.addWidget(field,weight)
            return field

        self.notes=editor('Master Prompt','Included in each scene prompt you prepare in Create.',
                          'Define the cast, location, style and continuity rules…',2)
        self.action=editor('Scene Prompt','Describe this scene only. Update it for the next scene.',
                           'What happens next?',3)
        self.build_story_refs(left)
        self.prepare_btn=button(sidebar,'Prepare in Create  →',self.prepare,True)
        center=panel(7)
        title=row(center)
        self.now=label(title,'Preview',headline)
        title.addStretch()
        self.total=label(title,'','color:#81e1c9;font-weight:600')
        self.video=Monitor()
        self.video.setMinimumSize(240,110)
        self.video.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Expanding)
        self.stack=QStackedWidget()
        empty=QLabel('Start with a video from your library\nor prepare your first scene in Create.')
        empty.setAlignment(Qt.AlignCenter)
        empty.setStyleSheet('background:#111321;color:#c4bfdd;font-size:15px;border-radius:12px')
        self.stack.addWidget(empty);self.stack.addWidget(self.video)
        self.viewer=QWidget()
        self.viewer_layout=center
        self.full_dialog=None
        center.addWidget(self.viewer,1)
        view=QVBoxLayout(self.viewer)
        view.setContentsMargins(0,0,0,0)
        view.addWidget(self.stack,1)
        self.video.installEventFilter(self)
        self.player=QMediaPlayer(self);self.sound=QAudioOutput(self)
        self.player.setAudioOutput(self.sound);self.player.setVideoSink(self.video.sink)
        self.slider=PlaybackSlider(self.player)
        seek=row(view)
        seek.addWidget(self.slider,1)
        self.clock=label(seek,'0:00 / 0:00')
        self.player.durationChanged.connect(self.update_clock)
        self.player.positionChanged.connect(self.update_clock)
        self.player.durationChanged.connect(lambda n:self.slider.setRange(0,n))
        self.player.positionChanged.connect(self.slider.follow)
        self.player.errorOccurred.connect(lambda *_:self.status.setText('Playback failed. Check the source file.'))
        self.transport=QWidget()
        view.addWidget(self.transport)
        controls=QHBoxLayout(self.transport)
        controls.setContentsMargins(0,0,0,0)
        self.toggle=button(controls,'Play',self.play)
        self.player.playbackStateChanged.connect(
            lambda state:self.toggle.setText('Pause' if state==QMediaPlayer.PlayingState else 'Play'))
        self.loop=QCheckBox('Loop')
        controls.addWidget(self.loop)
        self.loop.toggled.connect(lambda on:self.player.setLoops(-1 if on else 1))
        self.mute=button(controls,'Mute',lambda:self.sound.setMuted(not self.sound.isMuted()))
        self.sound.mutedChanged.connect(lambda on:self.mute.setText('Unmute' if on else 'Mute'))
        self.volume=QSlider(Qt.Horizontal)
        self.volume.setRange(0,100)
        self.volume.setValue(round(self.sound.volume()*100))
        self.volume.setAccessibleName('Volume')
        self.volume.setMaximumWidth(120)
        self.volume.valueChanged.connect(lambda v:self.sound.setVolume(v/100))
        controls.addWidget(self.volume,1)
        self.speed=QComboBox()
        self.speed.setAccessibleName('Playback speed')
        self.speed.setToolTip('Playback speed (preview only)')
        for rate in (.25,.5,.75,1,1.25,1.5,2):
            self.speed.addItem(f'{rate}×',rate)
        self.speed.setCurrentIndex(3)
        self.speed.currentIndexChanged.connect(lambda i:self.player.setPlaybackRate(self.speed.itemData(i)))
        controls.addWidget(self.speed)
        controls.addStretch()
        self.full=button(controls,'Full screen',self.fullscreen)
        buttons=row(center)
        self.preview=button(buttons,'Preview story',lambda:self.export(True))
        buttons.addStretch()
        self.output=button(buttons,'Export MP4',lambda:self.export(False),True)
        bar=row(main)
        label(bar,'Timeline',headline)
        self.status=label(bar,'','color:#b4b8d3')
        self.status.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        bar.setStretchFactor(self.status,1)
        button(bar,'+ Library',self.library)
        button(bar,'+ Files',self.files)
        self.review=button(bar,'Review join',self.join)
        self.prev=button(bar,'←',lambda:self.move(-1))
        self.next=button(bar,'→',lambda:self.move(1))
        self.remove=button(bar,'Remove',self.drop)
        self.strip=QListWidget()
        self.strip.setFlow(QListView.LeftToRight)
        self.strip.setWrapping(False)
        self.strip.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.strip.setIconSize(QSize(100,74))
        self.strip.setFixedHeight(126)
        self.strip.currentRowChanged.connect(self.select)
        self.strip.itemDoubleClicked.connect(lambda _:self.join())
        main.addWidget(self.strip)
        self.finished.connect(lambda _:self.player.stop())
        self.saved=self.record()
        self.draw()

    def run(self,message,fn):
        return run_media_task(self,message,fn)

    def update_clock(self,*_):
        def stamp(ms):
            return f'{ms//60000}:{ms//1000%60:02d}'
        self.clock.setText(f'{stamp(self.player.position())} / {stamp(self.player.duration())}')

    def eventFilter(self,obj,event):
        if (obj is self.video and event.type()==QEvent.MouseButtonDblClick
                and event.button()==Qt.LeftButton):
            self.fullscreen()
            return True
        return super().eventFilter(obj,event)

    def fullscreen(self):
        if self.full_dialog:
            self.full_dialog.reject()
            return
        if self.player.source().isEmpty():return
        dialog=QDialog(self,Qt.Window|Qt.FramelessWindowHint)
        self.full_dialog=dialog
        dialog.setStyleSheet('QDialog {background:black;border:none}')
        layout=QVBoxLayout(dialog)
        layout.setContentsMargins(0,0,0,0)
        index=self.viewer_layout.indexOf(self.viewer)
        layout.addWidget(self.viewer)
        self.full.setText('Exit fullscreen (Esc)')
        def restore(_):
            self.viewer_layout.insertWidget(index,self.viewer,1)
            self.viewer.show()
            self.full.setText('Full screen')
            self.full_dialog=None
            dialog.deleteLater()
        dialog.finished.connect(restore)
        dialog.setModal(True)
        dialog.showFullScreen()
        self.viewer.show()

    def play(self):
        if self.player.playbackState()==QMediaPlayer.PlayingState:self.player.pause()
        else:self.player.play()
    def show_clip(self,path,title):
        self.video.image=QImage();self.video.update()
        self.now.setText(title)
        self.player.stop()
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.stack.setCurrentIndex(1)
    def select(self,i):
        n=len(self.clips)
        self.review.setEnabled(i>0)
        self.prev.setEnabled(i>0)
        self.next.setEnabled(0<=i<n-1)
        self.remove.setEnabled(i>=0)
        if 0<=i<n:
            self.show_clip(self.clips[i].path,f'Scene {i+1}   /   Original')
            self.video.image=QImage.fromData(self.clips[i].poster,"PNG")
            self.video.update()
            self.status.setText('Opening scene' if not i else f'Join {i} → {i+1}   •   {st.loss(self.edits[i-1])/24:.2f} s shorter')
    def draw(self,index=0):
        if getattr(self.w,"take_clip",None) and not self.w.story_ready():self.w.end_takes()
        self.player.stop();self.player.setSource(QUrl())
        if self.cache:
            try:self.cache.unlink(missing_ok=True)
            except OSError:pass
            self.cache=None
        self.strip.blockSignals(True);self.strip.clear()
        ranges=st.spans(self.clips,self.edits)
        for i,(clip,(start,end)) in enumerate(zip(self.clips,ranges)):
            detail='Opening' if i==0 else st.mode(self.edits[i-1])
            if i and clip.check_audio:detail+=' · Check audio'
            if any(clip.color):detail+=' · Color'
            item=QListWidgetItem(QIcon(picture(clip)),f'Scene {i+1:02}   ·   {(end-start)/24:.2f}s\n{detail}')
            item.setToolTip(str(clip.path));self.strip.addItem(item)
        self.strip.blockSignals(False)
        for b in (self.preview,self.transport,self.output):b.setEnabled(bool(self.clips))
        loss=sum(map(st.loss,self.edits))
        self.total.setText(f'{len(ranges)} scenes   •   {(sum(c.count for c in self.clips)-loss)/24:.3f} s   •   −{loss/24:.3f} s')
        if self.clips:
            self.strip.setCurrentRow(index);self.strip.scrollToItem(self.strip.currentItem())
        else:
            self.select(-1);self.now.setText('Preview');self.stack.setCurrentIndex(0);self.status.clear()
    def replace(self,paths,index,lookup=None):
        if lookup is None:
            lookup={(str(a.path),str(b.path)):edit for a,b,edit in zip(self.clips,self.clips[1:],self.edits)}
        colors={(str(a.path),str(b.path)):b.color for a,b in zip(self.clips,self.clips[1:])}
        data=self.run('Finding matching frames between scenes…',lambda:st.sequence(paths,lookup,colors))
        if data is None:return
        self.clips,self.edits=data
        self.draw(index)
        return True
    def add(self,paths):
        if paths:
            all_paths=[c.path for c in self.clips]+list(map(Path,paths))
            self.replace(all_paths,len(all_paths)-1)
    def files(self):
        self.add(QFileDialog.getOpenFileNames(self,'Add scenes',str(self.w.output()),'Videos (*.mp4 *.mov *.webm)')[0])
    def library(self):
        d=QDialog(self);d.setWindowTitle('Add videos in list order');d.resize(520,500)
        col=QVBoxLayout(d);search=QLineEdit();search.setPlaceholderText('Search library videos');col.addWidget(search)
        box=QListWidget();box.setSelectionMode(QAbstractItemView.ExtendedSelection);col.addWidget(box)
        for a in reversed(self.w.library.items):
            if a.get('kind')=='Video' and not a.get('trashed') and not a.get('hidden'):
                p=self.w.library.path(a)
                if p.is_file():
                    entry=QListWidgetItem(a['name']);entry.setData(Qt.UserRole,str(p));box.addItem(entry)
        search.textChanged.connect(lambda q:[box.item(i).setHidden(q.lower() not in box.item(i).text().lower()) for i in range(box.count())])
        button(col,'Add selected videos',d.accept,True)
        if d.exec():self.add([box.item(i).data(Qt.UserRole) for i in range(box.count()) if box.item(i).isSelected() and not box.item(i).isHidden()])
    def move(self,delta):
        i=self.strip.currentRow();j=i+delta
        paths=[c.path for c in self.clips];paths[i],paths[j]=paths[j],paths[i]
        self.replace(paths,j)
    def drop(self):
        i=self.strip.currentRow()
        paths=[c.path for c in self.clips];paths.pop(i)
        self.replace(paths,min(i,len(paths)-1))
    def join(self):
        i=self.strip.currentRow()
        if i<1:return
        self.player.pause()
        a,b=self.clips[i-1:i+1]
        def load_pair():
            if any(st.stamp(c.path)!=c.stamp for c in (a,b)):
                raise ValueError('A source changed. Reopen the story.')
            left,right=st.inspect(a.path,True),st.inspect(b.path,False)
            return left,right,st.quiet_limits(left,right)
        data=self.run('Loading frames…',load_pair)
        if not data:return
        a,b,limits=data
        a.color=self.clips[i-1].color
        b.color=self.clips[i].color
        dialog=QDialog(self);dialog.setWindowTitle(f'Review join   /   Scene {i} → {i+1}')
        body=QVBoxLayout(dialog)
        dialog.setMinimumWidth(620)
        original=self.edits[i-1]
        methods=row(body)
        group=QButtonGroup(dialog)
        choices={}
        for title in ('Seamless','Soft Fade','Cinematic Cut','Hard Cut','Picture Fade'):
            item=QPushButton(title)
            item.setCheckable(True);group.addButton(item);methods.addWidget(item)
            item.setStyleSheet('QPushButton:checked {background:#6342b6;border:1px solid #b398ff;font-weight:bold}')
            choices[title]=item
        choices[st.mode(original)].setChecked(True)
        note=label(body,'','color:#c6b8ff')
        note.setWordWrap(True)
        pair=row(body);controls=[]
        for clip,value,title in zip((a,b),original,('Trim end','Skip start')):
            col=QVBoxLayout();pair.addLayout(col)
            view=label(col,'');view.setAlignment(Qt.AlignCenter);view.setFixedHeight(184)
            time=label(col,'');spin=QSpinBox();spin.setPrefix(title+'   ');spin.setSuffix(' frames')
            spin.setRange(0,len(clip.frames)-1);spin.setValue(value);col.addWidget(spin)
            controls.append((clip,view,time,spin))
        options=row(body)
        color=QCheckBox('Match color')
        color.setChecked(any(b.color))
        color.setToolTip('Adjust the entire incoming scene in previews and exports. Original files stay unchanged.')
        options.addWidget(color)
        color_info=label(options,'')
        options.addStretch()
        original_frames=QCheckBox('Compare original frames')
        original_frames.setToolTip('Show the untrimmed ending and opening without color adjustment.')
        options.addWidget(original_frames)
        settings=QStackedWidget();settings.setFixedHeight(88);body.addWidget(settings)
        def panel():
            widget=QWidget();settings.addWidget(widget)
            return QHBoxLayout(widget)
        auto=panel()
        strategy=QComboBox()
        strategy.addItems(['Auto','Motion','Nearby','Shared frame'])
        strategy.setToolTip('Auto tries repeated motion, nearby still frames and a shared endpoint. Audio warnings do not block a visual match. Nearby trims at most eight frames total.')
        auto.addWidget(strategy)
        label(auto,'Similarity')
        threshold=QDoubleSpinBox();threshold.setRange(90,100);threshold.setDecimals(1)
        threshold.setValue(96.5);threshold.setSuffix('%');auto.addWidget(threshold)
        threshold.setToolTip('Nearby compares up to 12 frames per side. Shared frame checks just the two endpoints.')
        button(auto,'Find match',lambda:choose('Seamless'))
        soft=panel()
        label(soft,'Video and audio overlap')
        fade=QSpinBox();fade.setRange(1,min(24,a.count-1,b.count-1));fade.setSuffix(' frames')
        fade.setValue(st.overlap(original) or 4);soft.addWidget(fade)
        camera=panel()
        zooms=[]
        defaults=original[3:] if len(original)==7 else (min(27,b.count-1),150,50,50)
        for title,limits,value in zip(('Close-up frames','Zoom','Horizontal','Vertical'),((1,72),(110,250),(0,100),(0,100)),defaults):
            sub=QVBoxLayout();camera.addLayout(sub)
            label(sub,title)
            n=QSpinBox();n.setRange(*limits);n.setValue(value)
            if zooms:n.setSuffix('%')
            sub.addWidget(n);zooms.append(n)
        label(panel(),'Both clips keep every frame. Use Seamless to trim manually.')
        label(panel(),'Blend four video frames while keeping both audio tracks in sequence at full length.')
        decision=label(body,'','color:#bcabff')
        summary=label(body,'','color:#84e0cf;font-weight:bold')
        actions=row(body)
        preview=button(actions,'Preview transition',lambda:loop())
        actions.addStretch()
        button(actions,'Cancel',dialog.reject)
        ok=button(actions,'Accept join',dialog.accept,True)
        edits=list(self.edits)
        # Preserve the accepted correction when reopening a saved join.
        fixed_color=b.color
        auto_color=True
        def update():
            mode=group.checkedButton().text()
            settings.setCurrentIndex(list(choices).index(mode))
            for entry in controls:entry[-1].setEnabled(mode not in ('Hard Cut','Picture Fade'))
            cut=tuple(entry[-1].value() for entry in controls)
            if mode=='Picture Fade':cut=st.PICTURE_FADE
            if mode=='Soft Fade':cut+=(fade.value(),)
            if mode=='Cinematic Cut':cut+=(0,)+tuple(n.value() for n in zooms)
            edits[i-1]=cut
            if color.isChecked():
                b.color=fixed_color if any(fixed_color) else st.match_color(a.frames[-1-cut[0]],b.frames[cut[1]],a.color)
                color_info.setText('RGB  '+'  '.join(f'{v:+d}' for v in b.color) if any(b.color) else 'No reliable shift detected')
            else:
                b.color=(0,0,0)
                color_info.clear()
            for j,(c,v,t,n) in enumerate(controls):
                k=n.value() if j else -1-n.value()
                if original_frames.isChecked():
                    from dataclasses import replace
                    k=0 if j else -1
                    c=replace(c,color=(0,0,0))
                pix=picture(c,k,282,192)
                if j and len(cut)==7 and not original_frames.isChecked():
                    cw,ch,x,y=st.crop_rect((pix.width(),pix.height()),cut)
                    pix=pix.copy(x,y,cw,ch).scaled(pix.size(),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
                v.setPixmap(pix)
                caption=('Original opening' if j else 'Original ending') if original_frames.isChecked() else ('First kept' if j else 'Last kept')
                t.setText(caption+f'   {(k if j else c.count+k)/24:.3f} s')
            total=sum(c.count for c in self.clips)-sum(map(st.loss,edits))
            motion=st.join_motion(a,b,cut)
            hint='Check motion' if motion is not None and motion<35 else ''
            decision.setText('4 frames blended   •   Full audio timing' if st.picture_pad(cut) else f'{sum(cut[:2])} frames trimmed    •    {st.overlap(cut)} frames overlapped    {hint}')
            if st.audio_risk(cut,limits):
                decision.setText(decision.text()+'   •   Check dialogue')
            decision.setToolTip('Motion compares frame changes across the cut. Preview the transition to check movement.')
            summary.setText(f'Join reduction    {st.loss(cut)/24:.3f} s     /     Story length    {total/24:.3f} s')
            try:st.spans(self.clips,edits);valid=True
            except ValueError as exc:valid=False;summary.setText(str(exc))
            ok.setEnabled(valid);preview.setEnabled(valid)
        def choose(mode):
            nonlocal fixed_color
            choices[mode].setChecked(True)
            cut=(0,0)
            message={'Soft Fade':'Blend picture and sound. Four frames is about 0.17 seconds.',
                     'Picture Fade':'Blend the picture only. Preview movement and listen for a change in room tone.',
                     'Hard Cut':'Switch directly to the next shot.',
                     'Cinematic Cut':'Open on a detail, then return wide. Position runs from left to right and top to bottom.'}
            if mode=='Seamless':
                limit,method=threshold.value(),strategy.currentText()
                result=self.run('Checking color, motion and sound…',lambda:st.suggest_join(a,b,limit,method,auto_color=auto_color))
                if result is None:
                    choices[st.mode(edits[i-1])].setChecked(True)
                    update()
                    return
                cut,fixed_color=result
                color.blockSignals(True)
                color.setChecked(any(fixed_color))
                color.blockSignals(False)
                if st.picture_pad(cut):
                    choices['Picture Fade'].setChecked(True)
                    note.setText('No visual trim found. Picture Fade keeps both clips at full length.')
                elif st.overlap(cut):
                    choices['Soft Fade'].setChecked(True)
                    fade.setValue(st.overlap(cut))
                    note.setText('No reliable match. Soft Fade suggested. Choose Hard Cut to keep the full duration.')
                elif not any(cut):
                    choices['Hard Cut'].setChecked(True)
                    note.setText('No matching trim found. Keeping both clips in full. Select Seamless to try another search.')
                elif cut==(0,1):
                    note.setText('Opening frame matches the previous ending. Skipping one frame. Preview motion and dialogue.')
                else:note.setText(f'{method} trims {cut[0]} ending and {cut[1]} opening frames. Preview the action and dialogue.')
            else:note.setText(message[mode])
            for entry,value in zip(controls,cut):entry[-1].setValue(value)
            update()
        def loop():
            from dataclasses import replace
            clips=list(self.clips)
            clips[i]=replace(clips[i],color=b.color)
            path=self.run('Rendering the transition…',lambda:st.render(clips,edits,self.root/'Previews',True,i-1))
            if not path:return
            play_join(dialog,path,st.mode(edits[i-1]))
        def toggle_color(enabled):
            nonlocal auto_color,fixed_color
            auto_color=enabled
            fixed_color=(0,0,0)
            update()
        color.toggled.connect(toggle_color)
        original_frames.toggled.connect(update)
        for name,item in choices.items():item.clicked.connect(lambda checked=False,title=name:choose(title))
        for n in zooms+[fade]+[entry[-1] for entry in controls]:n.valueChanged.connect(update)
        note.setText('Review the current join or choose another transition. Preview loops until you close it.')
        update()
        if dialog.exec():
            self.clips[i].check_audio=st.audio_risk(edits[i-1],limits)
            self.clips[i].color=b.color
            self.edits=edits
            self.draw(i)
        dialog.deleteLater()
    def export(self,preview):
        if preview and self.cache and self.cache.is_file():
            self.show_clip(self.cache,'Story preview');self.player.play();return
        folder=self.root/'Previews' if preview else self.w.output()
        if not preview and self.w.date_folders.isChecked():
            folder=folder/date.today().isoformat()
        path=self.run('Rendering preview…' if preview else 'Exporting from original clips…',
                      lambda:st.render(self.clips,self.edits,folder,preview))
        if not path:return
        if preview:self.cache=path
        else:
            try:
                item=self.w.library.add(path,'Video')
                if item['category']=='Uncategorized':
                    item['category']='Generated Media';self.w.library.save()
            except Exception as e:QMessageBox.warning(self,'Export saved',f'{path}\nLibrary import failed. {e}')
            self.status.setText('Saved '+path.name)
            self.status.setToolTip(str(path))
        self.show_clip(path,'Story preview' if preview else 'Exported story')
        self.player.play()
    def build_story_refs(self,left):
        self.assets=[]
        bar=row(left)
        self.ref_title=label(bar,'Story References','color:#bbb0ee;font-weight:600')
        bar.addStretch()
        self.detach=button(bar,'Remove',self.remove_refs)
        self.detach.setToolTip('Detach selected files from this story only')
        button(bar,'Expand',self.expand_refs)
        self.tiles=QListWidget()
        self.tiles.setViewMode(QListView.IconMode)
        self.tiles.setMovement(QListView.Static)
        self.tiles.setWrapping(False)
        self.tiles.setIconSize(QSize(84,46))
        self.tiles.setGridSize(QSize(108,74))
        self.tiles.setFixedHeight(104)
        self.tiles.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tiles.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tiles.itemSelectionChanged.connect(lambda:self.detach.setEnabled(bool(self.tiles.selectedItems())))
        left.addWidget(self.tiles)
        self.tile_media=None
        self.ref_toolbar(left)
        label(left,'Type @ in either prompt to insert a reference or Cameo.','color:#b8bfd8').setWordWrap(True)
        self.refresh_refs()

    def ref_toolbar(self,layout):
        bar=row(layout)
        for kind in ('Image','Video','Audio'):
            button(bar,'+ '+kind,lambda k=kind:self.pick_files(k)).setStyleSheet('padding:5px')
        button(bar,'+ Library',self.pick_library).setStyleSheet('padding:5px')

    def pick_files(self,kind):
        filters={'Image':'*.png *.jpg *.jpeg *.webp *.heic *.avif','Video':'*.mp4 *.mov *.webm *.mkv',
                 'Audio':'*.mp3 *.wav *.m4a *.aac *.ogg *.flac *.opus *.webm'}
        parent=QApplication.activeModalWidget() or self
        paths=QFileDialog.getOpenFileNames(parent,'Add story references','',f'{kind} ({filters[kind]})')[0]
        items=[]
        for path in paths:
            try:
                if self.w.story_media_kind(Path(path))!=kind:raise ValueError('Unexpected file type')
                items.append(self.w.library.add(Path(path),kind))
            except Exception as exc:QMessageBox.warning(parent,'Story References',f'{Path(path).name}: {exc}')
        self.attach(items)

    def pick_library(self):
        self.w.library_dialog(story_add=self.attach)
        self.refresh_refs()

    def attach(self,items):
        for item in items:
            pair=(item['kind'],item['id'])
            if not item.get('trashed') and pair not in self.assets:self.assets.append(pair)
        self.refresh_refs()
        if items:QTimer.singleShot(0,self.reveal_refs)

    def reveal_refs(self):
        if self.tiles.isVisible():
            scroll=self.scene_scroll.verticalScrollBar()
            scroll.setValue(scroll.maximum())
            self.tiles.horizontalScrollBar().setValue(self.tiles.horizontalScrollBar().maximum())

    def references(self):
        available={a['id']:a for a in getattr(self.w.library,'items',[]) if not a.get('trashed')}
        counts={}
        for kind,key in self.assets:
            counts[kind]=counts.get(kind,0)+1
            a=available.get(key)
            path=self.w.library.path(a) if a and a['kind']==kind else None
            yield f'@{kind}{counts[kind]}',kind,path if path and path.is_file() else None

    def refresh_refs(self):
        self.tiles.clear()
        self.detach.setEnabled(False)
        self.tiles.setVisible(bool(self.assets))
        self.ref_title.setText(f'Story References ({len(self.assets)})')
        entries=[]
        for tag,kind,path in self.references():
            item=QListWidgetItem(tag)
            self.tiles.addItem(item)
            if not path:
                item.setText(tag+' missing')
                item.setForeground(QColor('#ff929c'))
                continue
            entries.append((tag,'Reference',path))
            item.setToolTip(tag+' · '+self.w.preview_filename(path))
            if kind=='Image':
                reader=QImageReader(str(path));reader.setAutoTransform(True)
                if reader.size().isValid():reader.setScaledSize(reader.size().scaled(QSize(352,254),Qt.KeepAspectRatio))
                item.setIcon(QIcon(QPixmap.fromImage(reader.read())))
            else:
                if self.tile_media is None:
                    from thumbnails import VideoThumbnails,AudioThumbnails
                    video=VideoThumbnails(self.w.library.root/'Thumbnails',self)
                    audio=AudioThumbnails(video,self)
                    self.tile_media=(video,audio)
                    for loader in self.tile_media:loader.ready.connect(self.media_ready)
                self.media_tile(item,kind,path)
        for editor in (self.notes,self.action):
            if hasattr(editor,'set_references'):editor.set_references(entries)

    def media_tile(self,item,kind,path):
        video,audio=self.tile_media
        if kind=='Audio':item.setIcon(QIcon(audio.tile(path)))
        elif cached:=video.cached(path):item.setIcon(QIcon(str(cached[0])))
        else:
            item.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            video.request(path)

    def media_ready(self,name):
        for i,(_,kind,path) in enumerate(self.references()):
            if path and str(path)==name:self.media_tile(self.tiles.item(i),kind,path)

    def remove_refs(self):
        removed={idx.row() for idx in self.tiles.selectedIndexes()}
        if not removed:return
        tags=list(self.references())
        for i in removed:
            tag=tags[i][0]
            if any(tag.lower()==m[0].lower() for field in (self.notes,self.action)
                   for m in TOKEN.finditer(field.toPlainText())):
                return QMessageBox.information(QApplication.activeModalWidget() or self,'Story References',
                    f'Remove {tag} from the prompt before detaching it.')
        self.assets=[a for i,a in enumerate(self.assets) if i not in removed]
        mapping={old[0].lower():new[0] for old,new in zip(
            (entry for i,entry in enumerate(tags) if i not in removed),self.references())}
        for field in (self.notes,self.action):
            text=field.toPlainText()
            updated=remap_story(text,mapping)
            if updated!=text:field.setPlainText(updated)
        self.refresh_refs()

    def expand_refs(self):
        d=QDialog(self)
        d.setWindowTitle('Story References')
        d.setWindowFlag(Qt.WindowMaximizeButtonHint,True)
        area=self.screen().availableGeometry()
        d.resize(min(1060,int(area.width()*.9)),min(740,int(area.height()*.85)))
        layout=QVBoxLayout(d)
        self.ref_toolbar(layout)
        grid=QListView()
        grid.setModel(self.tiles.model())
        grid.setSelectionModel(self.tiles.selectionModel())
        grid.setViewMode(QListView.IconMode)
        grid.setMovement(QListView.Static)
        grid.setWrapping(True)
        grid.setResizeMode(QListView.Adjust)
        grid.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(grid,1)
        bar=row(layout)
        sizes=QComboBox()
        for name,width in [('Small',128),('Medium',184),('Large',256),('Extra large',352)]:
            sizes.addItem(name,width)
        sizes.setCurrentIndex(max(0,sizes.findData(self.w.cfg.get('story_thumb_width',184))))
        def resize_tiles():
            width=sizes.currentData()
            height=round(width*.72)
            grid.setIconSize(QSize(width,height))
            grid.setGridSize(QSize(width+32,height+grid.fontMetrics().height()+38))
        sizes.currentIndexChanged.connect(resize_tiles)
        resize_tiles()
        bar.addWidget(sizes)
        bar.addStretch()
        button(bar,'Remove selected',self.remove_refs)
        button(bar,'Done',d.accept,True)
        d.exec()
        self.w.cfg['story_thumb_width']=sizes.currentData()
        d.deleteLater()
        self.w.kinovi_save()

    def record(self):
        return dict(format='justjay-story-1',references=[list(a) for a in self.assets],title=self.title.text(),notes=self.notes.toPlainText(),
                    action=self.action.toPlainText(),paths=[str(c.path) for c in self.clips],cuts=[list(e) for e in self.edits],colors=[list(c.color) for c in self.clips])
    def save(self):
        try:
            self.root.mkdir(parents=True,exist_ok=True)
            name=QFileDialog.getSaveFileName(self,'Save story',str(self.root/'My story.jjstory'),'Story (*.jjstory)')[0]
            if not name:return False
            if not name.lower().endswith('.jjstory'):name+='.jjstory'
            self.saved=self.record();write_json(Path(name),self.saved)
            self.status.setText('Saved '+Path(name).name)
            return True
        except Exception as e:self.saved=None;QMessageBox.warning(self,'Save story',str(e));return False
    def confirm(self):
        if self.record()==self.saved:return True
        result=QMessageBox.question(self,'Story Studio','Save the current story first?',QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel)
        return result==QMessageBox.Discard or (result==QMessageBox.Save and self.save())
    def new(self):
        if not self.confirm():return
        self.clips=[];self.edits=[];self.title.setText('Untitled story')
        self.notes.clear();self.action.clear();self.assets=[];self.refresh_refs();self.draw();self.saved=self.record()
    def load(self):
        name=QFileDialog.getOpenFileName(self,'Open story',str(self.root),'Story (*.jjstory)')[0]
        if not name or not self.confirm():return
        try:
            data=json.loads(Path(name).read_text(encoding='utf8'))
            if data['format']!='justjay-story-1':raise ValueError('Unknown story format.')
            assets=data.get('references',[])
            if not isinstance(assets,list) or not all(isinstance(a,list) and len(a)==2 and
                    a[0] in ('Image','Video','Audio') and isinstance(a[1],str) for a in assets):
                raise ValueError('Invalid story references.')
            paths=data['paths'];cuts=data['cuts']
            colors=data.get('colors',[[0,0,0] for _ in paths])
            if not isinstance(colors,list) or len(colors)!=len(paths):raise ValueError('Invalid scene colors.')
            if not all(isinstance(data[k],str) for k in ['title','notes','action']):raise ValueError('Invalid text.')
            if len(cuts)!=max(0,len(paths)-1) or not all(st.valid(c) for c in cuts):raise ValueError('Invalid cuts.')
            if not all(Path(p).is_absolute() and Path(p).suffix.lower() in ('.mp4','.mov','.webm') and Path(p).is_file() for p in paths):raise ValueError('Missing source clip. Restore it to its original path.')
            def read():
                clips=[]
                for path,values in zip(paths,colors):
                    c=st.inspect(path,False,window=1)
                    c.color=st.checked_color(values)
                    c.frames=[c.frames[min(8,len(c.frames)-1)]]
                    clips.append(c)
                for a,b,edit in zip(clips,clips[1:],cuts):
                    if any(edit[:2]):b.check_audio=st.audio_risk(edit,st.quiet_limits(a,b))
                st.spans(clips,cuts)
                return clips
            clips=self.run('Restoring scenes…',read)
            if clips is None:return
            self.assets=list(map(tuple,assets));self.refresh_refs()
            self.clips=clips;self.edits=cuts;self.draw()
            self.title.setText(data['title']);self.notes.setPlainText(data['notes']);self.action.setPlainText(data['action'])
            self.saved=self.record()
        except Exception as e:QMessageBox.warning(self,'Open story',str(e))
    def prepare(self):
        text='\n\n'.join(v.strip() for v in [self.notes.toPlainText(),self.action.toPlainText()] if v.strip())
        entries=list(self.references())
        missing=[tag for tag,_,path in entries if not path]
        if missing:
            self.refresh_refs()
            return QMessageBox.warning(self,'Story References','Restore or remove missing files: '+', '.join(missing))
        if entries:
            known={tag.lower() for tag,_,_ in entries}
            for m in TOKEN.finditer(text):
                if re.fullmatch(r'(image|audio|video)[0-9]+',m[1],re.I) and m[0].lower() not in known:
                    return QMessageBox.warning(self,'Story References',f'Attach or correct {m[0]} before preparing this scene.')
        if self.w.active_job:return QMessageBox.information(self,'Create','Wait for the current generation to finish.')
        if not self.clips and not text:return QMessageBox.information(self,'First scene','Enter a scene description first.')
        if self.w.prompt.toPlainText().strip() and QMessageBox.question(self,'Create','Replace the current Create prompt? Save any edits first.')!=QMessageBox.Yes:return
        if entries and not self.clips and self.w.refs:
            if QMessageBox.question(self,'Story References','Replace the current Create references with this story’s files?')!=QMessageBox.Yes:return
        self.accept()
        if self.clips:
            self.w.show_media(self.clips[-1].path)
            self.w.continue_video(story_action=text)
        else:
            if entries:
                self.w.cameos.restore({},[])
                self.w.refs,text=merge_story([],entries,text)
                self.w.render_refs()
            self.w.prompt.setPlainText(text)
            if entries:self.w.cameos.sync()
            self.w.invalidate()


def play_join(dialog,path,title):
    box=QDialog(dialog);box.setWindowTitle(f'Transition loop   /   {title}')
    box.resize(720,480)
    col=QVBoxLayout(box)
    screen=Monitor();screen.setMinimumSize(320,200);col.addWidget(screen,1)
    player=QMediaPlayer(box);audio=QAudioOutput(box)
    player.setAudioOutput(audio);player.setVideoSink(screen.sink)
    player.setLoops(QMediaPlayer.Infinite)
    player.setSource(QUrl.fromLocalFile(str(path)))
    bottom=row(col)
    button(bottom,'Play / pause',lambda:player.pause() if player.playbackState()==QMediaPlayer.PlayingState else player.play())
    bottom.addStretch()
    button(bottom,'Back to review',box.accept,True)
    player.errorOccurred.connect(lambda *_:box.setWindowTitle('Preview playback failed'))
    player.play();box.exec();player.stop();player.setSource(QUrl());box.deleteLater()
    try:path.unlink(missing_ok=True)
    except OSError:pass


def review_takes(w):
    if not w.story_ready():
        w.end_takes()
        return QMessageBox.information(w,'Story Studio','Prepare the last scene again. The source has changed.')
    w.player.pause()
    page=w.story_page
    group=w.take_list
    box=QDialog(w)
    box.setWindowTitle('Story Studio   /   Take Manager')
    box.setStyleSheet(page.styleSheet())
    box.resize(850,390)
    col=QVBoxLayout(box)
    label(col,f'Continue scene {len(page.clips)}   ·   {w.take_clip.path.name}','font-size:17px;font-weight:bold')
    label(col,'Scores describe the suggested cut. Choose a join below and preview it before adding the take.')
    table=QTableWidget(len(group),6)
    col.addWidget(table,1)
    table.setHorizontalHeaderLabels(['Take','Visual','Motion','Light','Time lost','Join'])
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(42)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
    ranked=sorted(enumerate(group,1),key=lambda entry:entry[1][0].rank(),reverse=True)
    best=next((i for i,(_, (t,_)) in enumerate(ranked) if t.current()),None)
    for i,(number,(take,_)) in enumerate(ranked):
        name=f'{number:02}   {take.path.name}'
        if i==best:name='★  '+name
        values=[name,f'{take.similarity:.1f}%',f'{take.motion:.1f}%',f'{take.light:.1f}%',
                f'{st.loss(take.edit)/st.FPS:.2f} s',st.mode(take.edit) if take.current() else 'Unavailable']
        for j,value in enumerate(values):
            item=QTableWidgetItem(value)
            item.setToolTip(str(take.path))
            if i==best:item.setForeground(QColor('#8ce6d3'))
            table.setItem(i,j,item)
    label(col,'★  Suggested take   ·   Other videos stay in your library.' if group else
          'Ready for your next scene. Generate in Create to compare takes here.')
    options=row(col)
    label(options,'Join')
    selector=QComboBox()
    selector.addItems(['Suggested','Picture Fade','Soft Fade','Hard Cut'])
    options.addWidget(selector)
    reason=label(options,'')
    reason.setWordWrap(True)
    options.setStretchFactor(reason,1)
    overrides={}
    def chosen(index):
        take=ranked[index][1][0]
        return (take.edit,st.PICTURE_FADE,(0,0,4),(0,0))[overrides.get(index,0)]
    def change_join(choice):
        index=table.currentRow()
        if index<0:return
        overrides[index]=choice
        edit=chosen(index)
        table.item(index,4).setText(f'{st.loss(edit)/st.FPS:.2f} s')
        table.item(index,5).setText(st.mode(edit))
        reasons={'Picture Fade':'Blend the picture only. Keep full audio timing.',
                 'Soft Fade':'Overlap picture and sound. Listen for clipped dialogue.',
                 'Hard Cut':'Keep both clips in full with an immediate switch.',
                 'Seamless':'Trim matching footage. Check motion and dialogue.'}
        hint=reasons.get(st.mode(edit),'')
        if choice==0 and st.picture_pad(edit):hint='No visual trim found. '+hint
        if choice==0 and getattr(ranked[index][1][0],'check_audio',False):
            hint='This trim may cut dialogue. Preview it or choose Picture Fade to keep full audio.'
        if choice==0 and any(getattr(ranked[index][1][0],'color',())):
            hint='Color matched. '+hint
        reason.setText(hint)
    selector.currentIndexChanged.connect(change_join)
    bar=row(col)
    def stop():
        if group is w.take_list:w.end_takes()
        box.reject()
    def apply(preview):
        if table.currentRow()<0:return
        take=ranked[table.currentRow()][1][0]
        edit=chosen(table.currentRow())
        adjustment=take.color if selector.currentIndex()==0 else (0,0,0)
        if group is not w.take_list or not w.story_ready() or not take.current():
            return QMessageBox.warning(box,'Story Studio','The source or take changed. Prepare the scene again.')
        def prepare():
            clip=st.inspect(take.path,False,window=1)
            if clip.stamp!=take.signatures[1]:raise ValueError('Take changed. Check the file again.')
            clip.frames=[clip.frames[min(8,len(clip.frames)-1)]]
            clip.color=adjustment
            clip.check_audio=bool(any(edit[:2]) and take.check_audio)
            clips=page.clips+[clip]
            edits=page.edits+[edit]
            st.spans(clips,edits)
            if preview:return st.render(clips,edits,page.root/'Previews',True,len(edits)-1)
            return clips,edits
        result=Story.run(box,'Preparing join…',prepare)
        if result is None:return
        if preview:return play_join(box,result,st.mode(edit))
        page.clips,page.edits=result
        page.draw(len(page.clips)-1)
        box.accept()
    def retry():
        if not w.story_ready() or group is not w.take_list or w.active_job:return
        project=ranked[table.currentRow()][1][1]
        now=w.project_data()
        if any(now[k]!=project[k] for k in ('provider','model','prompt','references')):
            return QMessageBox.information(box,'Create changed','Your prompt, model or references changed. Review them in Create before generating.')
        seed=w.fields.get('seed')
        if isinstance(seed,QSpinBox) and seed.minimum()<seed.maximum():
            value=random.randint(seed.minimum(),seed.maximum()-1)
            seed.setValue(value+(value>=seed.value()))
        w.invalidate()
        box.reject()
        w.statusBar().showMessage('Review the next take in Create. No generation submitted.',10000)
    button(bar,'End comparison',stop)
    bar.addStretch()
    retry_button=button(bar,'Prepare another take',retry)
    view=button(bar,'Preview join',lambda:apply(True))
    add=button(bar,'Add to Story',lambda:apply(False),True)
    def selection():
        i=table.currentRow()
        valid=i>=0 and ranked[i][1][0].current()
        selector.blockSignals(True)
        selector.setCurrentIndex(overrides.get(i,0))
        selector.blockSignals(False)
        if valid:change_join(selector.currentIndex())
        else:reason.clear()
        for b in (view,add,retry_button,selector):b.setEnabled(valid and not w.active_job)
    table.currentCellChanged.connect(lambda *_:selection())
    if best is not None:table.selectRow(best)
    selection()
    button(col,'Back to Create',box.reject)
    accepted=box.exec()
    box.deleteLater()
    if accepted:page.exec()


# Cameo profiles and prompt resolution
"""Local Cameo profiles. Only library IDs are stored, never copied media or credentials."""
import re
from pathlib import Path
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QImageReader,QPixmap,QIcon
from workspace import write_json,read_json

SLOTS={'primary':('Primary image','Image'),'extra':('Second image','Image'),
       'voice':('Voice','Audio'),'motion':('Video','Video')}
PRESETS={'Basic':['primary'],'Enhanced':['primary','voice'],'Full consistency':list(SLOTS)}
TOKEN=re.compile(r'(?<![\w@])@([A-Za-z][A-Za-z0-9_]*)(?!\w)')
def valid(name):
    return bool(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,31}',name) and not re.fullmatch('(image|audio|video)[0-9]+',name,re.I))

def handles(text,profiles):
    return list(dict.fromkeys(m[1].lower() for m in TOKEN.finditer(text) if m[1].lower() in profiles))

def icon(path):
    reader=QImageReader(str(path));reader.setAutoTransform(True)
    size=reader.size()
    if size.isValid():reader.setScaledSize(size.scaled(QSize(54,54),Qt.KeepAspectRatio))
    return QIcon(QPixmap.fromImage(reader.read()))

class Cameos:
    def __init__(self,w):
        self.w=w
        self.path=w.library.root/'cameos.json'
        self.profiles={}
        self.auto=set()
        self.overrides={}
        self.busy=False
        self.error=''
        try:
            data=read_json(self.path) if self.path.exists() else {}
            if not isinstance(data,dict):raise ValueError()
            for k,p in data.items():
                if not valid(p['name']) or k!=p['name'].lower() or not isinstance(p.get('description'),str):raise ValueError()
                if not isinstance(p['assets'],dict) or not all(s in SLOTS and isinstance(v,str) for s,v in p['assets'].items()):raise ValueError()
                if not isinstance(p['enabled'],list) or not all(s in SLOTS for s in p['enabled']):raise ValueError()
            self.profiles=data
        except Exception:
            self.error='Cannot read Library/cameos.json. Restore the file before editing profiles.'
    def assets(self):
        return {a['id']:a for a in self.w.library.items if not a.get('trashed') and not a.get('hidden')}
    def entries(self):
        available=self.assets()
        for k,p in sorted(self.profiles.items()):
            a=available.get(p['assets'].get('primary'))
            yield '@'+p['name'],'Cameo',self.w.library.path(a) if a else None
    def active(self):
        return handles(self.w.prompt.toPlainText(),self.profiles)
    def slots(self,k):
        p=self.profiles[k]
        return [s for s in SLOTS if s in p['assets'] and s in self.overrides.get(k,p['enabled'])]
    def resolve(self):
        available=self.assets()
        rows={};errors=[]
        for k in self.active():
            p=self.profiles[k]
            rows[k]={}
            for s in self.slots(k):
                a=available.get(p['assets'][s])
                kind=SLOTS[s][1]
                if not a or a['kind']!=kind or not self.w.library.path(a).is_file():
                    errors.append('@'+p['name']+' — '+SLOTS[s][0]+' unavailable. Check the library or disable it.')
                else:rows[k][s]=(kind,'Reference',self.w.library.path(a))
            if not rows[k] and not p['description']:errors.append('@'+p['name']+' has no enabled resources or description.')
        return rows,errors
    def sync(self,*args):
        if self.busy:return
        self.busy=True
        try:
            w=self.w
            rows,errors=self.resolve()
            desired=list(dict.fromkeys(r for d in rows.values() for r in d.values()))
            if not w.prompt.toPlainText().strip():self.overrides.clear()
            old=list(w.refs)
            # Keep manual attachments, including explicit numbered tags.
            counts={};text=w.prompt.toPlainText()
            kept=[]
            for kind,role,path in old:
                r=(kind,role,path)
                counts[kind]=counts.get(kind,0)+1
                if r in self.auto and r not in desired:
                    if not any(int(n)>=counts[kind] for n in re.findall(r'(?i)@'+kind+r'([0-9]{1,6})\b',text)):continue
                    if not rows:self.auto.discard(r)
                    w.statusBar().showMessage('Kept a numbered reference to preserve your prompt tags. Review the attachment list.',7000)
                kept.append(r)
            self.auto.intersection_update(kept)
            for r in desired:
                if r not in kept:kept.append(r);self.auto.add(r)
            if kept!=old:
                w.refs=kept
                w.render_refs()
                w.invalidate()
            self.button.setText('Cameos'+(f' ({len(rows)})' if rows else ''))
            if errors:w.statusBar().showMessage(errors[0],5000)
        finally:self.busy=False
    def compile(self):
        self.sync()
        w=self.w
        text=w.prompt.toPlainText()
        rows,errors=self.resolve()
        if errors:raise ValueError('\n'.join(errors))
        if not rows:return text
        if any(r not in [v for slots in rows.values() for v in slots.values()] for r in self.auto):
            raise ValueError('An explicit numbered tag still uses a disabled reference. Remove the numbered tag or re-enable the resource.')
        counts={};tags={}
        for r in w.refs:
            kind,role,path=r
            if role!='Reference':raise ValueError('Cameos use reference mode. Remove keyframes or use a plain prompt.')
            counts[kind]=counts.get(kind,0)+1
            tags.setdefault(r,f'@{kind}{counts[kind]}')
        header=['CHARACTER REFERENCES']
        for k,slots in rows.items():
            p=self.profiles[k]
            parts=[p['name']]
            for s,r in slots.items():
                parts.append({'primary':'Visual identity','extra':'Additional likeness','voice':'Voice reference','motion':'Movement and appearance'}[s]+' '+tags[r])
            if p['description']:parts.append(p['description'])
            header.append(' · '.join(parts))
        header.append('Preserve each identity. Follow the scene wardrobe unless clothing is explicitly locked.')
        if any('voice' in v for v in rows.values()):
            header.append('Use voice references for fresh dialogue in the indicated voice. Do not replay the recording.')
        if any('motion' in v for v in rows.values()):
            header.append('Use character videos for mannerisms only. Do not repeat their action or audio.')
        return '\n'.join(header)+'\n\n'+TOKEN.sub(lambda m:self.profiles[m[1].lower()]['name'] if m[1].lower() in rows else m[0],text)
    def changed(self):
        w=self.w
        w.prompt.set_references(w.prompt.entries)
        if hasattr(w,'story_page'):
            w.story_page.refresh_refs()
        self.sync();w.invalidate()
    def save(self,key,profile):
        if self.error:raise ValueError(self.error)
        data=dict(self.profiles)
        if profile is None:data.pop(key)
        else:data[key]=profile
        write_json(self.path,data)
        self.profiles=data
        self.overrides.pop(key,None)
        self.changed()
    def state(self):
        return {'modes':{k:self.slots(k) for k in self.active()},
                'auto':[i for i,r in enumerate(self.w.refs) if r in self.auto]}
    def restore(self,data,refs):
        self.overrides={}
        self.auto=set()
        if not isinstance(data,dict):return
        for k,slots in data.get('modes',{}).items():
            if k in self.profiles and isinstance(slots,list):self.overrides[k]=[s for s in slots if s in SLOTS]
        self.auto={r for i,r in enumerate(refs) if i in data.get('auto',[])}
    def edit(self,parent,key=None,selected=()):
        if self.error:return QMessageBox.warning(parent,'Cameos',self.error)
        p=self.profiles.get(key,{})
        d=QDialog(parent);d.setWindowTitle('Edit Cameo' if key else 'New Cameo');d.resize(590,425)
        col=QVBoxLayout(d);form=QFormLayout();col.addLayout(form)
        handle=QLineEdit(p.get('name',''));handle.setReadOnly(bool(key))
        handle.setPlaceholderText('Letters, numbers and underscores, e.g. Jay')
        form.addRow('@ Handle',handle)
        available=self.assets()
        assigned=dict(p.get('assets',{}))
        for a in selected:
            for slot,(_,kind) in SLOTS.items():
                if a['id'] in available and a['kind']==kind and not assigned.get(slot):
                    assigned[slot]=a['id'];break
        fields={}
        for slot,(title,kind) in SLOTS.items():
            combo=QComboBox();combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(27);combo.setMaxVisibleItems(12)
            combo.addItem('None',None)
            for aid,a in sorted(available.items(),key=lambda pair:pair[1]['name'].lower()):
                if a['kind']==kind:combo.addItem(a['name']+'   ·   '+aid[:7],aid)
            if assigned.get(slot):
                if combo.findData(assigned[slot])<0:combo.addItem('Unavailable — replace or clear',assigned[slot])
                combo.setCurrentIndex(combo.findData(assigned[slot]))
            check=QCheckBox('Include');check.setChecked(slot in p.get('enabled',SLOTS))
            row=QHBoxLayout();row.addWidget(combo,1);row.addWidget(check);form.addRow(title,row)
            fields[slot]=(combo,check)
        preset=QComboBox();preset.addItems(['Custom',*PRESETS])
        def apply(text):
            if text in PRESETS:
                for s,(_,c) in fields.items():c.setChecked(s in PRESETS[text])
        preset.activated.connect(lambda i:apply(preset.itemText(i)))
        for _,c in fields.values():c.clicked.connect(lambda:preset.setCurrentIndex(0))
        form.addRow('Default',preset)
        desc=QPlainTextEdit();desc.setPlainText(p.get('description',''));desc.setPlaceholderText('Optional identity details. Specify clothing only if you want it locked.')
        form.addRow('Description',desc)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        buttons.rejected.connect(d.reject);col.addWidget(buttons)
        def save():
            name=handle.text().strip().lstrip('@')
            assets={s:b.currentData() for s,(b,c) in fields.items() if b.currentData()}
            enabled=[s for s,(b,c) in fields.items() if c.isChecked() and s in assets]
            try:
                if not valid(name):raise ValueError('Use 1–32 letters, digits or underscores starting with a letter. Numbered media tags are reserved.')
                if not key and name.lower() in self.profiles:raise ValueError('That handle already exists.')
                if not enabled and not desc.toPlainText().strip():raise ValueError('Include a resource or enter a description.')
                if any(v not in available for v in assets.values()):raise ValueError('Clear or replace unavailable resources first.')
                if TOKEN.search(desc.toPlainText()):raise ValueError('Use plain text in descriptions. Assign media above.')
                self.save(name.lower(),dict(name=name,assets=assets,enabled=enabled,description=desc.toPlainText().strip()))
            except Exception as e:return QMessageBox.warning(d,'Cameos',str(e))
            d.accept()
        buttons.accepted.connect(save)
        return d.exec()
    def manage(self,parent=None):
        if self.error:return QMessageBox.warning(parent or self.w,'Cameos',self.error)
        d=QDialog(parent or self.w);d.setWindowTitle('JUSTJAY Studio   /   Cameos');d.resize(690,510)
        col=QVBoxLayout(d)
        col.addWidget(QLabel('Saved Cameos   ·   Type @ in a prompt to attach a profile'))
        table=QListWidget();table.setIconSize(QSize(46,46));col.addWidget(table,1)
        bar=QHBoxLayout();col.addLayout(bar)
        def button(layout,text,fn):
            b=QPushButton(text);b.clicked.connect(lambda:fn());layout.addWidget(b);return b
        def key():return table.currentItem().data(Qt.UserRole) if table.currentItem() else None
        def refresh():
            old=key() or next(iter(self.active()),None);table.clear()
            for tag,_,path in self.entries():
                k=tag[1:].lower()
                item=QListWidgetItem(tag+'   ·   '+(', '.join(SLOTS[s][0] for s in self.slots(k)) or 'Description'))
                if path:item.setIcon(icon(path))
                item.setData(Qt.UserRole,k);table.addItem(item)
                if k==old:table.setCurrentItem(item)
            if not key():table.setCurrentRow(0)
        def remove():
            k=key()
            if not k:return
            if k in self.active():return QMessageBox.information(d,'Cameos','Remove this handle from the current prompt first.')
            if QMessageBox.question(d,'Remove profile',f'Remove @{self.profiles[k]["name"]}? Library files will stay. Older prompts will lose this link.')==QMessageBox.Yes:
                try:self.save(k,None)
                except Exception as e:return QMessageBox.warning(d,'Cameos',str(e))
                refresh()
        def insert():
            if key():
                self.w.prompt.insert_reference('@'+self.profiles[key()]['name'])
                d.accept()
        button(bar,'New Cameo',lambda:self.edit(d) and refresh())
        button(bar,'Edit',lambda:key() and self.edit(d,key()) and refresh())
        button(bar,'Remove profile',remove)
        if parent is None:button(bar,'Insert @handle',insert)
        box=QGroupBox('This prompt only   ·   Saved defaults stay unchanged')
        temp=QHBoxLayout(box);col.addWidget(box)
        mode=QComboBox();mode.addItems(['Saved default',*PRESETS,'Custom']);temp.addWidget(mode)
        toggles={s:QCheckBox(title) for s,(title,kind) in SLOTS.items()}
        for c in toggles.values():temp.addWidget(c)
        def update():
            k=key();box.setEnabled(k in self.active())
            for s,c in toggles.items():
                c.setEnabled(bool(k and s in self.profiles[k]['assets']))
                c.setChecked(bool(k and s in self.slots(k)))
            mode.setCurrentIndex(0 if k not in self.overrides else next((i for i,v in enumerate(PRESETS.values(),1) if v==self.overrides[k]),4))
        def change(choice):
            k=key()
            if not k:return
            if choice=='Saved default':self.overrides.pop(k,None)
            elif choice in PRESETS:self.overrides[k]=PRESETS[choice]
            else:self.overrides[k]=[s for s,c in toggles.items() if c.isChecked()]
            self.changed()
            refresh()
        for c in toggles.values():c.clicked.connect(lambda:change('Custom'))
        mode.activated.connect(lambda i:change(mode.itemText(i)))
        table.currentRowChanged.connect(lambda *_:update())
        table.itemDoubleClicked.connect(lambda *_:self.edit(d,key()) and refresh())
        refresh();update()
        if parent is None:button(col,'Review provider prompt and files',lambda:self.review(d))
        button(col,'Done',d.accept)
        d.exec()
    def review(self,parent,confirm=False):
        try:text=self.compile()
        except ValueError as e:
            QMessageBox.warning(parent,'Check Cameos',str(e));return False
        d=QDialog(parent);d.setWindowTitle('Cameos   /   Review references');d.resize(660,490)
        col=QVBoxLayout(d)
        names={self.w.library.path(a):a['name'] for a in self.assets().values()}
        files='\n'.join(f'{tag}   {names.get(p,p.name)}' for tag,_,p in self.w.prompt.entries)
        view=QPlainTextEdit();view.setReadOnly(True)
        view.setPlainText(files+'\n\n'+text);col.addWidget(view)
        msg=QLabel('References can add charges. Only continue with permission to share these files and voices with the provider.')
        msg.setWordWrap(True);col.addWidget(msg)
        actions=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel if confirm else QDialogButtonBox.Close)
        if confirm:actions.button(QDialogButtonBox.Ok).setText('Use these references')
        actions.accepted.connect(d.accept);actions.rejected.connect(d.reject);col.addWidget(actions)
        return d.exec()==QDialog.Accepted

class TrimVideo(QDialog):
    def __init__(self,w,path,*,tail_range=None):
        super().__init__(w)
        self.tail_range=tail_range
        self.w=w
        self.path=path
        self.signature=st.stamp(path)
        self.name=Path(w.preview_filename(path)).stem
        self.result_path=None
        duration,video,_=st.probe(path)
        if not video or duration<=0:raise ValueError('Cannot read this video.')
        self.setWindowTitle('JUSTJAY Studio   /   Trim video')
        self.setWindowFlag(Qt.WindowMaximizeButtonHint,True)
        area=w.screen().availableGeometry()
        self.resize(min(940,int(area.width()*.9)),min(690,int(area.height()*.9)))
        layout=QVBoxLayout(self)
        header=row(layout)
        label(header,'Select up to 15 seconds for the video reference. This does not trim your timeline.' if tail_range else 'Choose the range to keep. The original stays unchanged.').setWordWrap(True)
        header.addStretch()
        self.add_trim=QCheckBox('Add copy to Media Library')
        self.add_trim.setChecked(True)
        header.addWidget(self.add_trim)
        self.monitor=Monitor()
        self.monitor.setMinimumSize(260,140)
        layout.addWidget(self.monitor,1)
        self.player=QMediaPlayer(self)
        self.sound=QAudioOutput(self)
        self.sound.setVolume(w.audio.volume())
        self.sound.setMuted(w.audio.isMuted())
        self.player.setAudioOutput(self.sound)
        self.player.setVideoSink(self.monitor.sink)
        timeline=row(layout)
        self.seek=PlaybackSlider(self.player,play_on_click=False)
        timeline.addWidget(self.seek,1)
        self.clock=label(timeline,'0.000 s')
        # Keep the source timeline stable even if the backend reports zero or late metadata.
        self.seek.setRange(0,round(duration*1000))
        self.player.positionChanged.connect(self.position)
        self.range_play=False
        self.seek.sliderPressed.connect(self.cancel_range)
        controls=row(layout)
        button(controls,'Play / Pause',self.toggle)
        def time_box(title,value):
            spin=QDoubleSpinBox()
            spin.setDecimals(3)
            spin.setRange(0,duration)
            spin.setSingleStep(.05)
            spin.setSuffix(' s')
            spin.setValue(value)
            spin.setKeyboardTracking(False)
            spin.setAccessibleName(title)
            button(controls,title,lambda:self.mark(spin))
            controls.addWidget(spin)
            spin.valueChanged.connect(self.adjust)
            return spin
        self.start=time_box('Set start',0)
        self.end=time_box('Set end',duration)
        button(controls,'Reset',self.reset)
        covers=row(layout)
        self.cover_frame=None
        self.cover_ms=0
        self.cover=button(covers,'Set Cover',self.set_cover)
        self.cover.setToolTip('Keep the displayed frame as cover art when saving the video')
        self.cover_tile=label(covers,'')
        self.cover_tile.setFixedSize(72,42)
        self.cover_status=label(covers,'No cover selected')
        self.clear_cover_btn=button(covers,'Clear cover',self.clear_cover)
        covers.addStretch()
        self.png=button(covers,'Export frame PNG…',self.export_png)
        bottom=row(layout)
        self.length=label(bottom,'')
        bottom.addStretch()
        self.preview=button(bottom,'Preview selection',self.preview_range)
        button(bottom,'Cancel',self.reject)
        self.export=button(bottom,'Use range' if tail_range else 'Save trimmed copy…',self.accept if tail_range else self.save_copy,True)
        for b in self.findChildren(QPushButton):b.setAutoDefault(False)
        self.clear_cover()
        self.finished.connect(lambda _:self.player.stop())
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.play()
        self.player.pause()
        if tail_range:
            self.setWindowTitle('Premium   /   Preview video reference')
            self.add_trim.hide()
            for j in range(covers.count()):
                widget=covers.itemAt(j).widget()
                if widget:widget.hide()
            self.reset()
        elif 0<w.player.position()<duration*1000:self.player.setPosition(w.player.position())

    def cancel_range(self):
        self.range_play=False

    def position(self,ms):
        self.clock.setText(f'{ms/1000:.3f} s')
        self.seek.follow(ms)
        if self.range_play and ms>=round(self.end.value()*1000):
            self.range_play=False
            self.player.pause()

    def toggle(self):
        if self.player.isPlaying():self.player.pause()
        else:self.player.play()

    def mark(self,spin):
        self.range_play=False
        self.player.pause()
        spin.setValue(self.player.position()/1000)

    def adjust(self,value):
        self.range_play=False
        self.player.pause()
        self.player.setPosition(round(value*1000))
        self.update_length()

    def reset(self):
        if self.tail_range:
            self.end.setValue(self.tail_range[1])
            self.start.setValue(self.tail_range[0])
            self.adjust(self.start.value())
            return
        self.end.setValue(self.end.maximum())
        self.start.setValue(0)
        self.adjust(0)

    def update_length(self):
        seconds=self.end.value()-self.start.value()
        if self.tail_range:
            valid=0<round(seconds,3)<=15
            self.length.setText(f'Reference {seconds:.3f} s' if valid else 'Select up to 15 seconds')
            self.preview.setEnabled(valid)
            self.export.setEnabled(valid)
            return
        self.length.setText(f'Keep {seconds:.3f} s' if seconds>0 else 'End must follow start')
        self.preview.setEnabled(seconds>0)
        self.trimmed=self.start.value()>0 or self.end.value()<self.end.maximum()
        self.export.setEnabled(seconds>0 and (self.trimmed or self.cover_frame is not None))
        self.export.setText('Save trimmed copy…' if self.trimmed or self.cover_frame is None else 'Save video with cover…')

    def set_cover(self):
        self.cancel_range()
        self.player.pause()
        if self.monitor.image.isNull():
            return QMessageBox.information(self,'Cover','Wait for a video frame before setting the cover.')
        self.cover_frame=self.monitor.image.copy()
        self.cover_ms=self.player.position()
        self.cover_tile.setPixmap(QPixmap.fromImage(self.cover_frame).scaled(
            self.cover_tile.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.cover_tile.show()
        self.cover_status.setText(f'Cover at {self.cover_ms/1000:.3f} s')
        self.clear_cover_btn.show()
        self.cover.setText('Replace cover')
        self.png.setText('Export cover PNG…')
        self.update_length()

    def clear_cover(self):
        self.cover_frame=None
        self.cover_tile.clear()
        self.cover_tile.hide()
        self.cover_status.setText('No cover selected')
        self.clear_cover_btn.hide()
        self.cover.setText('Set Cover')
        self.png.setText('Export frame PNG…')
        self.update_length()

    def preview_range(self):
        self.player.pause()
        if self.tail_range:
            from tempfile import TemporaryDirectory
            start,end=self.start.value(),self.end.value()
            with TemporaryDirectory(ignore_cleanup_errors=True) as folder:
                path=run_media_task(self,'Preparing reference preview…',lambda:st.extract(self.path,folder,'video',end-start,end=end))
                if path:play_join(self,path,'Video reference')
            return
        self.player.setPosition(round(self.start.value()*1000))
        self.range_play=True
        self.player.play()

    def save_copy(self):
        self.player.pause()
        try:
            folder=self.w.output()
            if self.w.date_folders.isChecked():folder=folder/date.today().isoformat()
            prefix='Trim_' if self.trimmed else 'Cover_'
            suggested=folder/(st.creation_stem(folder,prefix+self.name,{})+'.mp4')
        except Exception as exc:return QMessageBox.warning(self,'Output folder',str(exc))
        name=QFileDialog.getSaveFileName(self,self.export.text(),str(suggested),
            'MP4 video (*.mp4)',options=QFileDialog.DontConfirmOverwrite)[0]
        if not name:return
        target=Path(name if name.lower().endswith('.mp4') else name+'.mp4')
        start,end=self.start.value(),self.end.value()
        cover=self.cover_frame
        trimmed=self.trimmed
        def render():
            if not trimmed:return st.save_cover(self.path,self.signature,cover,target)
            return st.trim_copy(self.path,target.parent,self.name,start,end,self.signature,target=target,cover=cover)
        self.result_path=run_media_task(self,'Saving MP4…',render)
        if not self.result_path:return
        if self.add_trim.isChecked():
            try:
                library=self.w.library
                item=library.add(self.result_path,'Video')
                if item['category']=='Uncategorized':
                    item['category']='Generated Media'
                    library.save()
            except Exception as exc:
                QMessageBox.warning(self,'Video saved',f'Saved {target}\nMedia Library import failed. {exc}')
            else:
                if cover is not None:
                    from thumbnails import VideoThumbnails
                    try:
                        VideoThumbnails.cache_cover(library.root/'Thumbnails',library.path(item),cover,round((end-start)*1000))
                    except OSError as exc:self.w.note('Could not cache the cover thumbnail: '+str(exc))
        self.accept()

    def export_png(self):
        self.cancel_range()
        self.player.pause()
        frame=self.cover_frame if self.cover_frame is not None else self.monitor.image.copy()
        ms=self.cover_ms if self.cover_frame is not None else self.player.position()
        if frame.isNull():
            return QMessageBox.information(self,'Cover','Wait for a frame to appear, then try again.')
        try:
            folder=self.w.output()
            if self.w.date_folders.isChecked():folder=folder/date.today().isoformat()
            folder.mkdir(parents=True,exist_ok=True)
        except OSError as exc:return QMessageBox.warning(self,'Output folder',str(exc))
        base=folder/f'{self.name[:100]}_cover_{ms}ms'
        target=Path(f'{base}.png')
        n=2
        while target.exists():
            target=Path(f'{base}_{n:02d}.png')
            n+=1
        name=QFileDialog.getSaveFileName(self,'Export PNG',str(target),
            'PNG image (*.png)',options=QFileDialog.DontConfirmOverwrite)[0]
        if not name:return
        target=Path(name if name.lower().endswith('.png') else name+'.png')
        saved=run_media_task(self,'Saving PNG…',lambda:st.save_cover(self.path,self.signature,frame,target))
        if saved:
            self.w.note('Saved '+str(saved))
            QMessageBox.information(self,'PNG saved',str(saved))


from PySide6.QtCore import Signal
from PySide6.QtGui import QDesktopServices


def open_downloads(w):
    if not hasattr(w,'downloads'):
        w.downloads=Downloads(w)
    w.downloads.show()
    w.downloads.raise_()
    w.downloads.activateWindow()


class Downloads(QDialog):
    progress=Signal(int,str)
    service='JUSTJAY Studio Video Download API'

    def __init__(self,w):
        super().__init__(w)
        import keyring
        self.w=w
        self.path=self.resume=self.stop=None
        self.setWindowTitle('JUSTJAY Studio   /   Downloader')
        self.resize(940,530)
        self.setStyleSheet("""
            QFrame#downloadCard {background:#181c2d;border:1px solid #343953;border-radius:14px}
            QLabel {background:transparent}
            QPushButton#download {background:#7541d4;color:white;font-weight:700;padding:11px}
            QPushButton#download:hover {background:#8953ea}
            QProgressBar {border:0;background:#30354c;border-radius:3px}
            QProgressBar::chunk {background:#82eedb;border-radius:3px}
        """)
        body=QHBoxLayout(self)
        body.setContentsMargins(16,16,16,16)
        body.setSpacing(14)
        def panel(weight):
            card=QFrame()
            card.setObjectName('downloadCard')
            body.addWidget(card,weight)
            layout=QVBoxLayout(card)
            layout.setContentsMargins(18,18,18,18)
            layout.setSpacing(12)
            return layout
        left,right=panel(4),panel(5)
        title='font-size:20px;font-weight:700'
        muted='color:#b4b9d2;font-size:12px'
        head=row(left)
        label(head,'Input',title)
        head.addStretch()
        self.account=button(head,'API key',self.setup_key)
        try:self.key=keyring.get_password(self.service,'api') or ''
        except Exception:self.key=''
        self.available=None
        self.engine=QComboBox()
        self.engine.setAccessibleName('Download engine')
        self.engine.addItem('Auto · Local first','auto')
        self.engine.addItem('Local · yt-dlp','local')
        self.engine.addItem('API · Paid service','api')
        engine_row=row(left)
        engine_row.addWidget(self.engine,1)
        self.manage=button(engine_row,'Update yt-dlp',lambda:self.local('install'))
        source_row=row(left)
        label(source_row,'Video URL')
        source_row.addStretch()
        self.platform_label=label(source_row,'','font-weight:600;color:#93e9d9')
        self.platform=''
        self.source=QLineEdit()
        self.source.setPlaceholderText('Paste a public video link')
        self.source.setClearButtonEnabled(True)
        self.source.setMinimumHeight(40)
        self.source.setAccessibleName('Video URL')
        left.addWidget(self.source)
        format_row=row(left)
        label(format_row,'Format')
        format_row.addStretch()
        self.check_formats=button(format_row,'Check formats',lambda:self.local('check'))
        formats=row(left)
        self.kind=QComboBox()
        self.kind.addItems(['Video','Audio'])
        self.kind.setAccessibleName('Media type')
        formats.addWidget(self.kind)
        self.quality=QComboBox()
        self.quality.setAccessibleName('Download format')
        formats.addWidget(self.quality,1)
        self.kind.currentIndexChanged.connect(self.formats)
        self.hint=label(left,'',muted)
        self.hint.setWordWrap(True)
        self.source.textChanged.connect(self.detect_source)
        self.quality.currentIndexChanged.connect(self.limit)
        self.formats()
        left.addStretch()
        self.status=label(left,'',muted)
        self.status.setWordWrap(True)
        self.meter=QProgressBar()
        self.meter.setFixedHeight(6)
        self.meter.setTextVisible(False)
        left.addWidget(self.meter)
        self.progress.connect(self.update_progress)
        actions=row(left)
        self.submit=button(actions,'Download',self.start)
        self.submit.setObjectName('download')
        self.discard=button(actions,'New link',self.forget)
        self.fallback=button(actions,'Try API…',self.offer_api)
        self.fallback.hide()
        self.engine.currentIndexChanged.connect(self.change_engine)
        top=row(right)
        label(top,'Result',title)
        top.addStretch()
        button(top,'Open folder',self.open_folder)
        self.stack=QStackedWidget()
        empty=self.placeholder=QLabel('Your download will appear here')
        empty.setAlignment(Qt.AlignCenter)
        empty.setStyleSheet('background:#0c0e18;color:#a4abc8;border-radius:9px')
        self.stack.addWidget(empty)
        from PySide6.QtMultimediaWidgets import QVideoWidget
        self.monitor=QVideoWidget()
        self.monitor.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Ignored)
        self.monitor.setAspectRatioMode(Qt.KeepAspectRatio)
        self.stack.addWidget(self.monitor)
        self.audio_card=QLabel()
        self.audio_card.setAlignment(Qt.AlignCenter)
        self.audio_card.setStyleSheet('background:#101326;color:#c7afff;font-size:22px;font-weight:bold;border-radius:10px')
        self.stack.addWidget(self.audio_card)
        self.stack.setMinimumSize(280,165)
        right.addWidget(self.stack,1)
        self.player=QMediaPlayer(self)
        self.sound=QAudioOutput(self)
        self.sound.setVolume(w.audio.volume())
        self.player.setAudioOutput(self.sound)
        self.player.setVideoOutput(self.monitor)
        playbar=row(right)
        self.play=button(playbar,'Play',self.toggle)
        self.seek=PlaybackSlider(self.player,play_on_click=False)
        playbar.addWidget(self.seek,1)
        self.clock=label(playbar,'0:00',muted)
        self.player.durationChanged.connect(lambda ms:self.seek.setRange(0,ms))
        self.player.positionChanged.connect(self.position)
        self.player.playbackStateChanged.connect(lambda _:self.play.setText('Pause' if self.player.isPlaying() else 'Play'))
        self.player.errorOccurred.connect(lambda *_:self.status.setText('File saved. Preview unavailable. Try Open folder.'))
        result=row(right)
        self.archive=button(result,'Add to Media Library',self.add)
        self.preview=button(result,'Open in Studio',self.open_result)
        for b in self.findChildren(QPushButton):b.setAutoDefault(False)
        self.sync()

    def detect_source(self,text):
        from export_media import source_platform
        platform=source_platform(text)
        self.available=None
        self.fallback.hide()
        self.status.clear()
        self.check_formats.setEnabled(bool(text.strip()))
        self.platform=platform
        self.platform_label.setText('Facebook · Experimental' if platform=='Facebook' and self.engine.currentData()=='api' else platform)
        self.formats()

    def formats(self):
        from export_media import format_choices,local_choices
        audio=self.kind.currentText()=='Audio'
        old=self.quality.currentData()
        api=self.engine.currentData()=='api'
        choices=format_choices(self.platform,audio) if api else local_choices(audio,self.available)
        self.quality.clear()
        for name,value in choices.items():self.quality.addItem(name,value)
        selected=old if old in choices.values() else ('mp3' if audio else '720' if api else 'best')
        self.quality.setCurrentIndex(self.quality.findData(selected))
        self.limit()

    def limit(self):
        if self.engine.currentData()!='api':
            hint=('Local first. A paid API request always needs confirmation.' if self.engine.currentData()=='auto'
                  else 'Local only. No download API key or API charge.')
        elif self.platform=='Instagram':
            hint=('Public Reel · Studio downloads a 720p MP4 and extracts MP3 locally.'
                  if self.kind.currentText()=='Audio' else 'Paste a full public Reel link for 720p MP4.')
        elif self.platform=='TikTok':
            hint='Use a public TikTok video link with the creator name and video ID.'
        elif self.platform=='Facebook':
            hint='Public links only. Facebook support is unconfirmed. A successful job may be charged.'
        else:
            minutes=30 if self.quality.currentData() in ('mp44k','mp48k','4k','8k') else 180
            hint=f'Up to {minutes} minutes · Quality depends on the source.'
        self.hint.setText(hint+' Only download videos you have permission to use.')

    def sync(self):
        from export_media import local_command
        busy=self.stop is not None
        api=self.engine.currentData()=='api'
        self.engine.setEnabled(not busy and not self.resume)
        self.manage.setVisible(not api)
        self.manage.setEnabled(not busy)
        self.manage.setText('Update yt-dlp' if local_command() else 'Install yt-dlp')
        self.check_formats.setVisible(not api)
        self.check_formats.setEnabled(not busy and bool(self.source.text().strip()))
        self.account.setVisible(api)
        for b in (self.source,self.kind,self.quality):b.setEnabled(not busy and not self.resume)
        self.account.setEnabled(not busy)
        self.account.setText('API key' if not self.key else 'Key saved')
        self.submit.setText(('Stop waiting' if api else 'Cancel') if busy else 'Resume job' if self.resume else 'Download' if self.key or not api else 'Connect API key')
        self.submit.setEnabled(True)
        self.discard.setVisible(bool(self.resume and not busy))
        self.meter.setVisible(busy)
        for widget in (self.play,self.seek,self.preview,self.archive):widget.setEnabled(bool(self.path) and not busy)

    def change_engine(self):
        self.detect_source(self.source.text())
        self.sync()

    def offer_api(self):
        self.engine.setCurrentIndex(self.engine.findData('api'))
        self.status.setText('Review the API format before continuing. No request has been sent.')

    def local(self,action):
        from export_media import check_link,DownloadError,local_command,run_local
        from threading import Event
        if self.stop is not None:return
        source=self.source.text().strip()
        folder=None
        try:
            if action!='install':check_link(source)
            if action=='download':folder=self.folder()
        except DownloadError as exc:return self.status.setText(str(exc))
        except OSError:return self.status.setText('Cannot write to your output folder.')
        needs_install=not local_command() and action!='install'
        if action=='install' or needs_install:
            message='Install the latest stable yt-dlp and its dependencies from PyPI in Studio’s private tools folder?'
            if needs_install:message+=' Studio will then continue locally.'
            if QMessageBox.question(self,'Set up local downloads',message,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        self.fallback.hide()
        if action=='download':self.clear_result()
        stop=self.stop=Event()
        fmt=self.quality.currentData()
        report=self.progress.emit
        self.sync()
        self.update_progress(-1,'Preparing local engine…')
        def work(_):
            if needs_install:
                result,detail=run_local('install','',None,None,stop,report)
                if not result:return None,detail
            return run_local(action,source,fmt,folder,stop,report)
        def done(pair):
            result,detail=pair
            self.stop=None
            if action=='download' and result:
                self.finished_job((result,None,detail))
                return
            if action=='check' and result:
                heights,audio=result
                self.available=heights or None
                self.formats()
                detail=('Video · '+', '.join(f'{n}p' for n in heights) if heights else 'Resolution unspecified')
                detail+=' · '+('Audio detected' if audio else 'Audio unconfirmed')
            self.sync()
            self.status.setText(detail)
            self.fallback.setVisible(result is None and not stop.is_set() and action!='install'
                                     and self.engine.currentData()=='auto')
        self.w.task(work,done,kind='download')

    def setup_key(self):
        import keyring
        d=QDialog(self)
        d.setWindowTitle('Video Download API')
        layout=QVBoxLayout(d)
        label(layout,'Get a key from Video Download API, then paste it here.')
        button(layout,'Get API key / Manage balance',lambda:QDesktopServices.openUrl(QUrl('https://video-download-api.com/get-api-key')))
        field=QLineEdit()
        field.setEchoMode(QLineEdit.Password)
        field.setPlaceholderText('Paste API key')
        layout.addWidget(field)
        label(layout,'Stored in Windows Credential Manager.')
        actions=row(layout)
        remove=button(actions,'Remove key',lambda:d.done(2))
        remove.setVisible(bool(self.key))
        button(actions,'Cancel',d.reject)
        save=button(actions,'Save key',d.accept)
        save.setEnabled(False)
        field.textChanged.connect(lambda text:save.setEnabled(bool(text.strip())))
        save.setDefault(True)
        result=d.exec()
        if not result:return
        try:
            if result==2:
                keyring.delete_password(self.service,'api')
                self.key=''
            else:
                keyring.set_password(self.service,'api',field.text().strip())
                self.key=field.text().strip()
        except Exception:
            QMessageBox.warning(self,'Credential Manager','Could not change the saved key. Check Windows Credential Manager.')
        field.clear()
        self.sync()

    def folder(self):
        folder=self.w.output()/'Downloads'
        folder.mkdir(parents=True,exist_ok=True)
        return folder

    def open_folder(self):
        try:folder=self.path.parent if self.path else self.folder()
        except OSError:return self.status.setText('Cannot open the output folder.')
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder.resolve())))

    def start(self):
        from export_media import check_link,download_media,DownloadError
        from threading import Event
        if self.stop is not None:
            self.stop.set()
            self.submit.setEnabled(False)
            self.status.setText('Stopping locally…')
            return
        if self.engine.currentData()!='api':return self.local('download')
        if not self.key and not self.resume:return self.setup_key()
        source=self.source.text().strip()
        try:
            check_link(source)
            folder=self.folder()
        except DownloadError as exc:return self.status.setText(str(exc))
        except OSError:return self.status.setText('Cannot write to your output folder.')
        fmt=self.quality.currentData()
        if not self.resume:
            output=self.quality.currentText()
            if self.platform=='Instagram' and fmt=='mp3':output='720p MP4 with local MP3 extraction'
            if self.platform=='Facebook':output+=' (experimental Facebook support)'
            message=(f'Send this URL to Video Download API for {output}?\n\n'
                     'Your download account may be charged when the file is ready, even if you stop waiting.\n\n'
                     f'Save to {folder}')
            if QMessageBox.question(self,'Confirm download',message,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        self.clear_result()
        self.stop=Event()
        self.update_progress(-1,'Connecting…')
        self.sync()
        args=source,fmt,self.key,folder,self.resume,self.stop,self.progress.emit
        self.w.task(lambda _:download_media(*args),self.finished_job,kind='download')

    def clear_result(self):
        self.player.stop()
        self.player.setSource(QUrl())
        self.placeholder.setText('Your download will appear here')
        self.stack.setCurrentIndex(0)
        self.clock.setText('0:00')
        self.seek.setRange(0,0)
        self.path=None

    def update_progress(self,value,text):
        self.meter.setRange(0,0 if value<0 else 100)
        if value>=0:self.meter.setValue(value)
        self.status.setText(text)

    def finished_job(self,result):
        self.stop=None
        self.path,self.resume,message=result
        self.sync()
        self.status.setText(message)
        if self.path:
            self.kind_saved=self.kind.currentText()
            self.audio_card.setText('♫   '+self.quality.currentText())
            self.placeholder.setText('Video ready · Press Play')
            self.stack.setCurrentIndex(2 if self.kind_saved=='Audio' else 0)
            self.w.note('File saved in Downloads.')
        elif not self.isVisible():self.w.note('Open Downloader to check the download.')

    def forget(self):
        if QMessageBox.question(self,'Leave job','Forget this job? It may still finish and incur a charge.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        self.resume=None
        self.source.clear()
        self.status.clear()
        self.sync()

    def position(self,ms):
        self.seek.follow(ms)
        self.clock.setText(f'{ms//60000}:{ms//1000%60:02d}')

    def toggle(self):
        if self.player.isPlaying():self.player.pause()
        else:
            if not self.path.is_file():return self.status.setText('File moved or deleted.')
            if self.player.source().isEmpty():
                if self.kind_saved=='Video':self.stack.setCurrentIndex(1)
                self.player.setSource(QUrl.fromLocalFile(str(self.path.resolve())))
            self.player.play()

    def hideEvent(self,event):
        self.player.pause()
        super().hideEvent(event)

    def add(self):
        if not self.path.is_file():return self.status.setText('File moved or deleted.')
        self.w.library.import_media(self,[self.path],lambda p:self.kind_saved,lambda:None)

    def open_result(self):
        if not self.path.is_file():return self.status.setText('File moved or deleted.')
        self.hide()
        self.w.show_media(self.path)
