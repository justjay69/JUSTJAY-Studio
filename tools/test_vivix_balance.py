"""Offline Vivix header and balance tests."""
import os, sys, tempfile
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
import studio

app=QApplication([])
def wait_for_balance():
    for _ in range(300):
        QTest.qWait(10)
        if not w.jobs:return w.balance.text()
    raise AssertionError('Balance lookup stalled')

with tempfile.TemporaryDirectory() as tmp, patch.object(studio,'ROOT',Path(tmp)), \
     patch.object(studio,'load',return_value={'provider':'vivix','output':tmp}), \
     patch.object(studio,'save'), patch.object(studio.studio_updates,'attach'), \
     patch.object(studio.keyring,'get_password',return_value=''), \
     patch.dict(os.environ,{'VIVIX_API_KEY':'test','MARTLLM_API_KEY':''}), \
     patch.object(studio.Vivix,'call') as lookup:
    lookup.return_value={'balances':[{'scope':'A','available':400},{'scope':'W','available':1234.5}]}
    w=studio.Window()
    assert wait_for_balance()=='Vivix • 1,234.5 video credits'
    assert not w.balance.isHidden()
    lookup.assert_called_once_with('GET','/v1/balance',params={'scope':'W'})
    lookup.return_value={'balances':[{'scope':'W','available':0}]}
    w.refresh_balance()
    assert wait_for_balance()=='Vivix • 0 video credits'
    lookup.return_value={'balances':[{'scope':'A','available':99}]}
    w.refresh_balance()
    assert 'unavailable' in wait_for_balance()
    lookup.side_effect=TimeoutError()
    w.refresh_balance()
    assert 'unavailable' in wait_for_balance()
    w.refresh_balance()
    w.provider_select.setCurrentIndex(0)
    assert 'Vivix' not in wait_for_balance()
    w.vkey=''
    w.provider_select.setCurrentIndex(1)
    assert 'Add API key' in wait_for_balance()
    w.close()
print('PASS')
