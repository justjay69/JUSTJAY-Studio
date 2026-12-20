"""Native caption styling for Studio windows, with system fallback."""
import ctypes
import sys
from PySide6.QtCore import QObject, QEvent, Qt, QPointF
from PySide6.QtGui import QIcon, QPainter, QPixmap, QColor, QPolygonF
from PySide6.QtWidgets import QWidget, QApplication

# Must match the AppUserModelID stored in the pinned JUSTJAY Studio shortcut.
APP_ID = 'JustJay.Studio.Desktop'

def set_taskbar_identity(log):
    if sys.platform != 'win32':
        return
    try:
        setter = ctypes.WinDLL('shell32').SetCurrentProcessExplicitAppUserModelID
        setter.argtypes = [ctypes.c_wchar_p]
        setter.restype = ctypes.c_long
        result = setter(APP_ID)
        if result < 0:
            log(f'Windows taskbar identity failed (0x{result & 0xffffffff:08X})')
    except (AttributeError, OSError, ctypes.ArgumentError) as error:
        log(f'Windows taskbar identity unavailable ({error})')

def studio_icon():
    icon=QIcon()
    for size in (16,20,24,32,40,48,64,128,256):
        pix=QPixmap(size,size)
        pix.fill(Qt.transparent)
        p=QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(size/32,size/32)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#7744e8'))
        p.drawRoundedRect(1,1,30,30,7,7)
        p.setBrush(QColor('#ffffff'))
        p.drawPolygon(QPolygonF([QPointF(11,7),QPointF(25,16),QPointF(11,25)]))
        p.end()
        icon.addPixmap(pix)
    return icon

def apply_caption(hwnd,set_attr,popup=False):
    def write(key,value):
        data=ctypes.c_uint32(value)
        return set_attr(hwnd,key,ctypes.byref(data),ctypes.sizeof(data))
    # Immersive dark mode. Older Windows 10 builds use attribute 19.
    if write(20,1)!=0:
        write(19,1)
    # COLORREF uses 0x00BBGGRR. Unsupported attributes are ignored by DWM.
    write(35,0x433224 if popup else 0x271917)
    write(36,0xFFF3F6)
    write(34,0xE89FAD if popup else 0x493430)

def high_contrast():
    class Contrast(ctypes.Structure):
        _fields_=[('size',ctypes.c_uint32),('flags',ctypes.c_uint32),('scheme',ctypes.c_void_p)]
    v=Contrast()
    v.size=ctypes.sizeof(v)
    ok=ctypes.windll.user32.SystemParametersInfoW(0x42,v.size,ctypes.byref(v),0)
    return not ok or bool(v.flags & 1)

class Captions(QObject):
    def __init__(self,app,writer):
        super().__init__(app)
        self.writer=writer
        self.busy=False

    def eventFilter(self,obj,event):
        if (not self.busy and event.type() in (QEvent.Show,QEvent.WinIdChange)
                and isinstance(obj,QWidget) and obj.isWindow()
                and obj.windowType() in (Qt.Window,Qt.Dialog,Qt.Tool,Qt.Sheet)
                and not (obj.windowFlags() & Qt.FramelessWindowHint)):
            self.busy=True
            try:
                # Do not recreate native windows on destruction.
                if obj.testAttribute(Qt.WA_WState_Created) and obj.windowHandle() is not None:
                    hwnd=int(obj.effectiveWinId() or 0)
                    if hwnd:self.writer(hwnd,obj.windowType() in (Qt.Dialog,Qt.Tool,Qt.Sheet))
            except (OSError,RuntimeError,AttributeError,TypeError,ValueError,ctypes.ArgumentError):
                pass
            finally:
                self.busy=False
        return False

def install():
    app=QApplication.instance()
    if hasattr(app,'_studio_captions'):return
    app.setWindowIcon(studio_icon())
    if sys.platform!='win32':return
    try:
        if high_contrast():return
        setter=ctypes.WinDLL('dwmapi').DwmSetWindowAttribute
        setter.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32]
        setter.restype=ctypes.c_long
        app._studio_captions=Captions(app,lambda hwnd,popup:apply_caption(hwnd,setter,popup))
        app.installEventFilter(app._studio_captions)
    except (OSError,AttributeError,ctypes.ArgumentError):
        pass
