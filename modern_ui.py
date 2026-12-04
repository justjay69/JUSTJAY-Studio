"""Presentation-only shell for the existing Studio widgets."""
from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QApplication, QListView, QScrollArea, QFrame, QSizePolicy

MODERN = '''
QWidget { background:#10121b; color:#e7e8f0; font-family:'Segoe UI'; font-size:13px; }
QLabel { padding:3px; }
QLabel#sectionHeading { color:#c0b0ed; font-weight:700; padding-top:3px; }
QWidget#navigation { background:#0b0d15; border:1px solid #292c3a; border-radius:10px; }
QWidget#navigation QLabel { background:transparent; }
QWidget#navigation QPushButton { text-align:left; padding:8px 12px; }
QLineEdit,QPlainTextEdit,QTextEdit,QListWidget,QTableWidget,QComboBox,QSpinBox,QDoubleSpinBox { background:#151823; border:1px solid #303443; border-radius:7px; padding:6px; selection-background-color:#59408b; selection-color:white; }
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus { border-color:#a78bfa; }
QAbstractItemView { background:#151823; alternate-background-color:#1b1e2a; selection-background-color:#59408b; selection-color:white; }
QPushButton { background:#1b1e2a; color:#e4e2ee; border:1px solid #363849; border-radius:7px; padding:5px 10px; }
QPushButton:hover { background:#29243c; border-color:#8b65d4; }
QPushButton:pressed,QPushButton:checked { background:#392653; border-color:#a78bfa; }
QPushButton#generate { background:#7741d4; color:white; font-size:16px; font-weight:700; padding:7px; }
QPushButton#generate:hover { background:#8956e6; }
QPushButton:disabled,QPushButton#generate:disabled { background:#191b25; color:#77798a; border-color:#292c39; }
QCheckBox { spacing:7px; }
QCheckBox::indicator { width:16px; height:16px; border:1px solid #77728e; border-radius:4px; background:#222432; }
QCheckBox::indicator:checked { background:#7957db; border:4px solid #b8a4ff; }
QScrollBar:vertical { background:#10121b; width:9px; }
QScrollBar:horizontal { background:#10121b; height:9px; }
QScrollBar::handle { background:#48435c; border-radius:4px; min-height:24px; min-width:24px; }
QScrollBar::add-line,QScrollBar::sub-line { width:0; height:0; }
QScrollBar::add-page,QScrollBar::sub-page { background:transparent; }
QHeaderView::section { background:#202331; padding:7px; border:0; }
QTabBar::tab { background:#202331; padding:8px 12px; }
QTabBar::tab:selected { background:#59408b; }
QToolTip { background:#252238; color:white; border:1px solid #9475e2; }
QSplitter::handle { background:#292c3a; }
QSplitter::handle:hover { background:#8054c8; }
QSlider::groove:horizontal { height:4px; background:#383a49; border-radius:2px; }
QSlider::handle:horizontal { background:#a078ee; width:14px; margin:-5px 0; border-radius:7px; }
'''

class Shell:
    def __init__(self, owner, outer, top, tools, split):
        self.modern=True; self.owner=owner; self.top=top; self.tools=tools
        self.groups=[]
        # Move only existing buttons; retain their signals and provider visibility.
        for layout in (top,tools):
            self.groups.append([(i,layout.itemAt(i).widget()) for i in range(layout.count()) if isinstance(layout.itemAt(i).widget(),QPushButton)])
        self.sidebar=QWidget();self.sidebar.setObjectName('navigation');self.sidebar.setFixedWidth(184)
        self.nav=QVBoxLayout(self.sidebar);self.nav.setContentsMargins(9,12,9,12);self.nav.setSpacing(5);self.nav.setAlignment(Qt.AlignTop)
        self.heading=QLabel('WORKSPACE');self.nav.addWidget(self.heading)
        self.body=QHBoxLayout();outer.removeWidget(split);outer.insertLayout(2,self.body,1);self.nav_scroll=QScrollArea();self.nav_scroll.setFrameShape(QFrame.NoFrame);self.nav_scroll.setWidgetResizable(True);self.nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);self.nav_scroll.setFixedWidth(196);self.nav_scroll.setMinimumHeight(0);self.nav_scroll.setSizePolicy(QSizePolicy.Fixed,QSizePolicy.Ignored);self.nav_scroll.setWidget(self.sidebar);self.sidebar.setMinimumWidth(0);self.sidebar.setMaximumWidth(16777215);self.body.addWidget(self.nav_scroll);self.body.addWidget(split,1)
        self.collapse=QPushButton('Hide navigation');self.collapse.clicked.connect(self.toggle_nav);top.addWidget(self.collapse)
        self.apply_modern()
    def toggle_nav(self):
        self.nav_scroll.setVisible(not self.nav_scroll.isVisible());self.collapse.setText('Hide navigation' if self.nav_scroll.isVisible() else 'Show navigation')
    def apply_modern(self):
        for group in self.groups:
            for index,widget in group:
                hidden=widget.isHidden()
                self.nav.addWidget(widget)
                widget.setVisible(not hidden)
        self.nav.addStretch(1)
        QApplication.instance().setStyleSheet(MODERN)
        o=self.owner
        o.list.setIconSize(QSize(68,42))
        o.list.setSpacing(3)
        o.list.setViewMode(QListView.IconMode)
        o.list.setFlow(QListView.LeftToRight)
        o.list.setWrapping(False)
        o.list.setMovement(QListView.Static)
        o.list.setGridSize(QSize(118,68))
        o.list.setMinimumHeight(0)
        o.list.setMaximumHeight(115)
        o.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        o.list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        o.ref_actions.hide();o.compact_actions.show()
        o.filter_toggle.show();o.naming_toggle.show()
        o.filter_panel.setVisible(o.filter_toggle.isChecked())
        o.naming_panel.setVisible(o.naming_toggle.isChecked())
        o.prompt.setMinimumHeight(110)
        o.render_refs()
