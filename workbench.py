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
        p.setRenderHint(QPainter.Antialiasing)
        sky=QLinearGradient(0,0,w*.045,h)
        for t,col in [(0,'#0c1028'),(.45,'#22204b'),(.57,'#533876'),(.72,'#c87598'),(.81,'#ffc99e'),(1,'#30294b')]:
            sky.setColorAt(t,QColor(col))
        p.fillRect(self.rect(),sky)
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
QMenu {background:#1a1d2c;border:1px solid #44435d;padding:6px;}
QMenu::item {padding:9px 28px 9px 15px;border-radius:5px;}
QMenu::item:selected {background:#51388d;}
QSplitter::handle {background:#0a0c14;}
QSplitter::handle:hover {background:#584879;}
"""
def arrange(o,outer,top,tools,split,left,right,l,r,prompt_header,more,toggle):
    o.setWindowTitle('JUSTJAY Studio   /   0.8.15 Alpha')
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
    studio_menu=menu('Studio',['Model info','Compare prices','Refresh models','Refresh balance','Vivix rates','API key','Open logs','User guide'])
    top.addWidget(studio_menu)
    import studio_updates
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
    actions.addWidget(o.gen)
    o.gen.setMinimumWidth(180)
    o.gen.setMaximumWidth(250)
    o.qbtn.setMinimumHeight(42)
    o.gen.setText('Generate')
    o.qbtn.setAutoDefault(False)
    QApplication.instance().setStyleSheet(QApplication.instance().styleSheet()+THEME)
