"""Presentation helpers. Never request a quote or create a task."""
import math
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import QSizePolicy
from vivix_pricing import DEFAULT

def number(v):
    if isinstance(v,bool):return None
    try:n=float(v)
    except (ValueError,TypeError):return None
    return n if math.isfinite(n) and n>=0 else None

def prices(o,p,m,rate):
    return price_info(o,p,m,rate)[:2]

def rate_key(amount,unit,currency='USD'):
    value=number(amount)
    unit=str(unit or '').strip().casefold()
    if value is None or not unit:return None
    if unit in ('s','sec','seconds'):unit='second'
    return currency,unit,value

def price_info(o,p,m,rate):
    mid=m['id']
    if p=='dreamina':return 'Live quote',[m['canonical'],'Modes: '+', '.join(m['modes']),'Approve the maximum in Dreamina credits before generating.'],None
    if p=='mart':
        data={**m,**o.model_cache.get(mid,{})}
        v,u=rate(data)
        prefix=f'${v:g}/{u}' if v is not None else 'Live quote'
        detail=[]
        pricing=data.get('pricing') or {}
        for row in pricing.get('resolutions') or []:
            if not isinstance(row,dict):continue
            n=number(row.get('usd'))
            if n is not None:
                unit=row.get('unit') or u
                detail.append(f"{row.get('resolution','')}    ${n:g}"+(f'/{unit}' if unit else ''))
        if pricing.get('routes'):detail.append(str(pricing['routes'])+' routes')
        return prefix,detail,rate_key(v,u)
    if p=='vivix':
        rates=o.cfg.get('vivix_pricing',DEFAULT).get('rates',{}).get(mid,{})
        values=[(k,number(v)) for k,v in rates.items() if number(v) is not None]
        if not values:return 'See rates',[],None
        base=min(v for k,v in values)
        return f'From ${base:g}/s', ['Configured base estimates']+[f'{k}    ${v:g}/s' for k,v in values]+['Reference charges may apply.'],rate_key(base,'s')
    if m.get('_public_rate'):
        value,unit,source=m['_public_rate']
        short='s' if unit=='second' else unit
        detail=['Kinovi public starting rate · USD']
        if source!=mid:detail.append('Lowest listed mode: '+source)
        detail.append('Settings and references may change the cost. Validate live credits before generating.')
        return f'From ${value:g}/{short}',detail,rate_key(value,unit)
    data=m.get('pricing')
    if not isinstance(data,dict):data={}
    for record in (data,m):
        n=number(record.get('creditsPerSecond'))
        if n is not None:return f'{n:g} cr/s',['Catalog credits per second'],rate_key(n,'s','credits')
        n=number(record.get('credits'))
        unit=record.get('unit')
        if n is not None and isinstance(unit,str) and unit.strip():
            return f'{n:g} cr/{unit}', ['Catalog rate in Kinovi credits'],rate_key(n,unit,'credits')
    return 'Live quote',['Select this model and validate the live price for your settings.'],None

def setup(o,l,mr):
    o.shell.top.removeWidget(o.browse_button)
    o.model.hide()
    o.filter_toggle.hide()
    o.filter_panel.hide()
    o.browse_button.setObjectName('changeModel')
    o.browse_button.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
    o.browse_button.setMinimumHeight(42)
    o.browse_button.setCursor(Qt.PointingHandCursor)
    o.browse_button.setStyleSheet('QPushButton#changeModel {text-align:left;background:#27213f;border:1px solid #695397;color:#f0eaff;font-size:14px;font-weight:600;padding:9px 12px;} QPushButton#changeModel:hover {background:#33285a;border-color:#af92ff;}')
    mr.insertWidget(0,o.browse_button,1)
    o.browse_button.show()
    # Favorites are local to Studio and available even on Vivix.
    if o.star in o.provider_widgets:
        o.provider_widgets.remove(o.star)
    o.star.show()
    o.star.setCursor(Qt.PointingHandCursor)
    o.star.setCheckable(True)
    o.star.setFixedSize(42,42)
    o.star.setStyleSheet('QPushButton {font-size:20px;padding:0;} QPushButton:checked {color:#ffd477;background:#352d42;border-color:#90714a;}')
    o.info.setStyleSheet('color:#aca9c4;padding:0;font-size:12px;')
    def sync():
        m=o.model.currentData() or {}
        mid=m.get('id')
        starred=mid in o.cfg.get('favorites',[])
        o.star.setEnabled(bool(mid))
        o.star.setChecked(starred)
        o.star.setText('★' if starred else '☆')
        action=('Remove from favorites' if starred else 'Add to favorites') if mid else 'Choose a model first'
        o.star.setToolTip(action)
        o.star.setAccessibleName(action)
        title=str(m.get('display_name') or m.get('id') or 'Choose a model')
        if o.provider=='mart' and m:
            title=str(o.model_cache.get(m['id'],{}).get('display_name') or title)
        btn=o.browse_button
        full=btn.fontMetrics().elidedText(title,Qt.ElideMiddle,max(70,btn.width()-65))
        text='⌕    '+full.replace('&','&&')+'    ▾'
        if btn.text()!=text:
            btn.setText(text)
            btn.setToolTip(title+'\nClick to search models and compare rates')
    timer=QTimer(o)
    timer.setSingleShot(True)
    timer.timeout.connect(sync)
    o.picker_sync=lambda *_:timer.start(0)
    o.star.clicked.connect(sync)
    # The modal picker may change favorites even when dismissed without selection.
    o.browse_button.clicked.connect(sync)
    o.model.currentIndexChanged.connect(o.picker_sync)
    o.provider_select.currentIndexChanged.connect(o.picker_sync)
    for sig in (o.model.model().rowsInserted,o.model.model().rowsRemoved,o.model.model().modelReset):
        sig.connect(o.picker_sync)
    from PySide6.QtCore import QObject,QEvent
    class Watch(QObject):
        def eventFilter(self,obj,event):
            if event.type() in (QEvent.Resize,QEvent.Show,QEvent.LayoutRequest):timer.start(0)
            return False
    o.button_watch=Watch(o)
    o.browse_button.installEventFilter(o.button_watch)
    o.picker_sync()
