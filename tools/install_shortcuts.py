"""Windows installer shortcuts for JUSTJAY Studio."""
import ctypes as c
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
APP_ID = 'JustJay.Studio.Desktop'
SCRIPT = ROOT / 'studio.py'
ICON = ROOT / 'JUSTJAY-Studio.ico'
TARGET = ROOT / '.venv' / 'Scripts' / 'pythonw.exe'
V = c.c_void_p
W = c.c_wchar_p

def check(hr):
    if hr < 0:
        raise OSError(f'Windows returned 0x{hr & 0xffffffff:08X}')

def guid(value):
    return c.create_string_buffer(uuid.UUID(value).bytes_le, 16)

def invoke(obj, slot, types=(), *args):
    address = c.cast(obj,c.POINTER(c.POINTER(V)))[0][slot]
    fn = c.WINFUNCTYPE(c.c_long,V,*types)(address)
    check(fn(obj,*args))

def query(obj, iid):
    interface = V()
    invoke(obj,0,(V,V),guid(iid),c.byref(interface))
    return interface

def create_link(destination):
    # IShellLinkW, IPropertyStore and IPersistFile
    link = V()
    store = V()
    file = V()
    check(c.windll.ole32.CoCreateInstance(
        guid('00021401-0000-0000-C000-000000000046'),None,1,
        guid('000214F9-0000-0000-C000-000000000046'),c.byref(link)))
    try:
        invoke(link,20,(W,),str(TARGET))
        invoke(link,11,(W,),f'"{SCRIPT}"')
        invoke(link,9,(W,),str(ROOT))
        invoke(link,7,(W,),'Launch JUSTJAY Studio')
        invoke(link,17,(W,c.c_int),str(ICON),0)
        store = query(link,'886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99')
        key = c.create_string_buffer(uuid.UUID('9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3').bytes_le + (5).to_bytes(4,'little'))
        # PROPVARIANT, VT_LPWSTR. The string remains owned by Python.
        value = c.create_unicode_buffer(APP_ID)
        prop = c.create_string_buffer(24)
        c.c_ushort.from_buffer(prop).value = 31
        V.from_buffer(prop,8).value = c.addressof(value)
        invoke(store,6,(V,V),key,prop)
        invoke(store,7)
        file = query(link,'0000010B-0000-0000-C000-000000000046')
        invoke(file,6,(W,c.c_int),str(destination),1)
    finally:
        for obj in (file,store,link):
            if obj:invoke(obj,2)

def shortcut_folder(folder_id):
    buf = c.create_unicode_buffer(260)
    check(c.windll.shell32.SHGetFolderPathW(None, folder_id, None, 0, buf))
    if not buf.value:
        raise OSError('Cannot locate Windows shortcut folder.')
    return Path(buf.value)


def install():
    for path in (TARGET, ICON, SCRIPT):
        if not path.is_file():
            raise FileNotFoundError(str(path))
    check(c.windll.ole32.CoInitializeEx(None, 2))
    failed = False
    try:
        for folder_id, label in ((0x10, 'Desktop'), (0x02, 'Start menu')):
            try:
                dest = shortcut_folder(folder_id) / 'JUSTJAY Studio.lnk'
                if not dest.exists():
                    create_link(dest)
            except OSError as error:
                failed = True
                print(f'{label} shortcut unavailable: {error}', file=sys.stderr)
    finally:
        c.windll.ole32.CoUninitialize()
    return int(failed)


if __name__ == '__main__':
    sys.exit(install())
