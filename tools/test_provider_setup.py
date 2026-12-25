"""Offline first-run checks. Never use the real key store or a provider account."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio,kinovi_ui
from PySide6.QtWidgets import QApplication,QLineEdit,QPushButton,QMessageBox
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
app=QApplication([])
def settle():
    for _ in range(300):
        QTest.qWait(10)
        if not w.jobs:return
    raise AssertionError('Worker did not finish')

with tempfile.TemporaryDirectory() as tmp,ExitStack() as stack:
    mock=stack.enter_context
    for env in ('MARTLLM_API_KEY','VIVIX_API_KEY','KINOVI_API_KEY'):
        mock(patch.dict(os.environ,{env:''}))
    mock(patch.object(studio,'ROOT',Path(tmp)))
    mock(patch.object(studio,'load',return_value={'output':tmp}))
    mock(patch.object(studio,'save'))
    mock(patch.object(studio.studio_updates,'attach'))
    mock(patch.object(studio.keyring,'get_password',return_value=''))
    save=mock(patch.object(studio.keyring,'set_password'))
    browser=mock(patch.object(studio.QDesktopServices,'openUrl',return_value=True))
    network=mock(patch.object(studio.requests.sessions.Session,'request',side_effect=AssertionError('Unexpected network access')))
    cli=mock(patch.object(kinovi_ui,'cli',return_value={'loggedIn':False}))
    mock(patch.object(studio.Window,'refresh'))
    mock(patch.object(studio.Window,'refresh_balance'))
    mock(patch.object(QMessageBox,'warning'))
    w=studio.Window()
    w.show()
    settle()
    w.prompt.setPlainText('Keep this offline draft')
    assert w.connect_provider.isVisible()
    errors=[]
    def connect(action):
        def inspect():
            d=app.activeModalWidget()
            try:
                field=d.findChild(QLineEdit)
                buttons={b.text():b for b in d.findChildren(QPushButton)}
                assert field.echoMode()==QLineEdit.Password and not field.text()
                submit=buttons['Save and connect']
                assert not submit.isEnabled()
                if action=='cancel':
                    buttons['Cancel'].click()
                    return
                browser.reset_mock()
                buttons['Open MartLLM' if code=='mart' else 'Get API key'].click()
                assert browser.call_args.args[0].host()==host
                assert d.isVisible()
                field.setText('  demo-key  ')
                submit.click()
                if action=='fail':
                    assert d.isVisible()
                    d.reject()
            except BaseException as exc:
                errors.append(exc)
                if d:d.reject()
        QTimer.singleShot(60,inspect)
        w.connect_provider.click()
        if errors:raise errors[0]
    for code,host in [('mart','martllm.com'),('kinovi','kinovi.ai'),('vivix','developers.vivix.ai')]:
        w.provider_select.setCurrentIndex(w.provider_select.findData(code))
        settle()
        assert w.gen.isHidden() and w.qbtn.isHidden() and w.connect_provider.isVisible()
        connect('cancel')
        assert w.needs_connection()
        save.side_effect=RuntimeError('Vault unavailable')
        connect('fail')
        assert w.needs_connection()
        save.side_effect=None
        connect('save')
        assert save.call_args.args[1:]==('api','demo-key')
        assert not w.needs_connection() and w.gen.isVisible() and w.connect_provider.isHidden()
        assert 'Key set' in w.provider_select.currentText()
        assert w.prompt.toPlainText()=='Keep this offline draft'
        assert 'demo-key' not in str(w.cfg)
    w.provider_select.setCurrentIndex(w.provider_select.findData('dreamina'))
    settle()
    assert w.dm_state=='Sign in' and w.connect_provider.isVisible()
    cli.side_effect=[{'status':'authorization_required','challenge':{'deviceCode':'demo','verificationUriComplete':'https://dreamina.capcut.com/example'}},{},{'loggedIn':True}]
    mock(patch.object(kinovi_ui,'dm_load',return_value=([dict(id='demo',type='video',display_name='Example',modes={})],12,[])))
    w.connect_provider.click()
    settle()
    assert browser.call_args.args[0].host()=='dreamina.capcut.com'
    assert w.dm_state=='Connected' and w.gen.isVisible() and not w.gen.isEnabled()
    assert not network.called and not w.active_job
    w.close()
print('PASS')
