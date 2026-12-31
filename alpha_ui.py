"""Studio model picker, theme and library inspector."""
from picker import prices,price_info,model_page,reference_info
from PySide6.QtWidgets import QMenu,QCheckBox,QScrollArea,QWidget
from PySide6.QtCore import Qt, QSignalBlocker, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap, QImageReader, QColor
from PySide6.QtWidgets import (QApplication,QDialog,QLabel,QHBoxLayout,QVBoxLayout,
    QLineEdit,QComboBox,QPushButton,QTreeWidget,QTreeWidgetItem,QHeaderView,
    QAbstractItemView,QFrame,QMessageBox,QStyle)

STYLE = """
QWidget {background:#0c0e18; color:#eeeef8;}
QDialog {background:#10121e;}
QLabel,QCheckBox {background:transparent;}
QLabel#sectionHeading {color:#baa8ff;font-weight:700;padding:4px 1px;}
QFrame#inspector,QWidget#navigation {background:#141625;border:1px solid #2d3046;border-radius:13px;}
QWidget#navigation QPushButton {background:transparent;border:1px solid transparent;padding:8px 6px;text-align:left;}
QWidget#navigation QPushButton:hover {background:#292340;border:1px solid #655094;}
QWidget#navigation QPushButton#libraryLink,QWidget#navigation QPushButton#action,QPushButton#action,QPushButton#generate {
background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6536ce,stop:1 #8651ed);
border:1px solid #996af9;color:white;font-weight:bold;}
QPushButton#action:hover,QPushButton#generate:hover {background:#905efa;}
QPushButton#action:disabled,QPushButton#generate:disabled {background:#232436;color:#8b899d;border-color:#393849;}
QPushButton {background:#1a1d2e;border-color:#353950;border-radius:7px;}
QPushButton:hover {background:#292344;border-color:#835ed5;}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QTextEdit,QListWidget,QTreeWidget {
background:#141726;border:1px solid #30344b;border-radius:9px;selection-background-color:#503680;}
QPlainTextEdit {padding:10px;background:#121422;border:1px solid #3f3859;font-size:14px;}
QPlainTextEdit:focus,QLineEdit:focus,QComboBox:focus {border-color:#996dff;}
QComboBox#activeModel {background:#201c35;border-color:#65509b;font-weight:bold;}
QListWidget#categories::item,QTreeWidget::item {padding:8px 4px;border-radius:5px;}
QListWidget#categories::item:selected,QTreeWidget::item:selected {background:#48317a;color:white;}
QTreeWidget::item:hover {background:#332950;}
QLabel#title {font-size:21px;font-weight:bold;color:#f3f2ff;}
QLabel#muted {color:#a2a8bf;}
QSplitter::handle {background:#1a1d2c;}
QSplitter::handle:hover {background:#7150b0;}
"""

def label(text, name='muted'):
    w=QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    return w

def install(o):
    import studio_caption
    studio_caption.install()
    app=QApplication.instance()
    app.setStyleSheet(app.styleSheet()+STYLE)
    o.model.setObjectName('activeModel')
    o.shell.heading.setText('STUDIO   /   0.8 α')
    o.shell.heading.setStyleSheet('color:#ac8bff;font-weight:bold;padding:8px;')
    o.shell.nav_scroll.setFixedWidth(207)
    icons={'Media library':'DirOpenIcon','History':'FileDialogDetailedView',
           'Save Project':'DialogSaveButton','Load Project':'DialogOpenButton',
           'Open creation':'MediaPlay','Output folder':'DirIcon','User guide':'DialogHelpButton',
           'Refresh models':'BrowserReload','Refresh balance':'BrowserReload'}
    for b in o.shell.sidebar.findChildren(QPushButton):
        if b.text() in icons:
            b.setIcon(app.style().standardIcon(getattr(QStyle,'SP_'+icons[b.text()])))
        if b.text()=='Media library':
            b.setObjectName('libraryLink')
    # Put discovery beside the provider, even with navigation collapsed.
    o.shell.nav.removeWidget(o.browse_button)
    o.shell.top.insertWidget(2,o.browse_button)
    o.browse_button.show()
    o.prompt.setPlaceholderText('Describe your scene, camera movement and dialogue…')
    o.shell.top.setSpacing(10)

def hidden_models(cfg,provider):
    # Older releases shared one list between MartLLM and Kinovi.
    legacy=[] if provider in ('vivix','dreamina') else cfg.get('hidden_models',[])
    return set(cfg.get('hidden_by_provider',{}).get(provider,legacy))

def save_hidden(o,provider,ids):
    previous=o.cfg.get('hidden_by_provider')
    o.cfg['hidden_by_provider']={**(previous or {}),provider:sorted(ids)}
    try:o.kinovi_save()
    except OSError:
        if previous is None:o.cfg.pop('hidden_by_provider',None)
        else:o.cfg['hidden_by_provider']=previous
        raise

def browse(o, vivix, model_type, rate, mode_of, audio_match):
    d=QDialog(o)
    d.setWindowTitle('JUSTJAY Studio  /  Models')
    d.resize(min(1120,o.width()-30),min(680,o.height()-30))
    layout=QVBoxLayout(d)
    layout.setContentsMargins(22,20,22,18)
    layout.setSpacing(14)
    layout.addWidget(label('Choose a model','title'))
    bar=QHBoxLayout()
    layout.addLayout(bar)
    search=QLineEdit()
    search.setPlaceholderText('Search names, providers or model IDs')
    bar.addWidget(search,1)
    provider=QComboBox()
    names={'mart':'MartLLM','vivix':'Vivix AI','kinovi':'Kinovi AI'}
    if hasattr(o,'dm_models'):names['dreamina']='Dreamina Direct'
    for key,name in names.items():
        provider.addItem(name,key)
    provider.insertSeparator(provider.count())
    provider.addItem('All loaded providers','')
    provider.setCurrentIndex(provider.findData(o.provider))
    bar.addWidget(provider)
    kind=QComboBox()
    kind.addItems(['All types','Video','Image'])
    current_id=(o.model.currentData() or {}).get('id')
    bar.addWidget(kind)
    search.setMinimumHeight(38)
    search.setClearButtonEnabled(True)
    favorites=QPushButton('★ Favorites')
    favorites.setObjectName('favoritesOnly')
    favorites.setToolTip('Show only starred models without changing saved favorites')
    favorites.setCheckable(True)
    favorites.setCursor(Qt.PointingHandCursor)
    favorites.setStyleSheet('QPushButton:checked {background:#463364;color:#ffda78;border:1px solid #a783ed;}')
    bar.addWidget(favorites)
    advanced=QPushButton('Filters')
    advanced.setCheckable(True)
    bar.addWidget(advanced)
    filters=QWidget()
    opts=QHBoxLayout(filters)
    opts.setContentsMargins(0,0,0,0)
    layout.addWidget(filters)
    filters.hide()
    advanced.toggled.connect(filters.setVisible)
    mode,audio,sort=QComboBox(),QComboBox(),QComboBox()
    for control,original in ((mode,o.mode),(audio,o.audio_filter)):
        control.addItems([original.itemText(i) for i in range(original.count())])
        opts.addWidget(control)
    # Paired entries follow the logical header indices, even after moving the star.
    sort.addItems(['Name A–Z','Name Z–A','Provider A–Z','Provider Z–A',
                   'Type A–Z','Type Z–A','Lowest rate','Highest rate',
                   'Favorites first','Favorites last','Shortest max duration','Longest max duration','Fewest image refs','Most image refs','Recent'])
    opts.addWidget(sort)
    refs_filter=QComboBox()
    refs_filter.addItem('All image inputs',0)
    for n in range(1,11):refs_filter.addItem(f'{n}+ image refs',n)
    refs_filter.setToolTip('Only confirmed limits. Check missing details before filtering. Frame slots are separate.')
    opts.addWidget(refs_filter)
    hidden=QCheckBox('Show hidden')
    hidden.setChecked(False)
    hidden.setToolTip('Include hidden models in the current results')
    manage=QPushButton('Manage models')
    opts.addWidget(manage)
    manage.clicked.connect(lambda:(o.manage_models(),fill()))
    manage.setToolTip('Hide or restore models for the active workspace provider')
    manage.setEnabled(o.provider!='vivix')
    body=QHBoxLayout()
    layout.addLayout(body,1)
    listing=QTreeWidget()
    def model_menu(pos):
        item=listing.itemAt(pos)
        if item is None:return
        # A price update can replace rows while the native menu is open.
        code,model=item.data(0,Qt.UserRole)
        title,url=model_page(code,model)
        mid=model.get('canonical') if code=='dreamina' else model['id']
        menu=QMenu(d)
        launch=menu.addAction(title)
        link=menu.addAction('Copy page link')
        copy_id=menu.addAction('Copy model ID')
        choice=menu.exec(listing.viewport().mapToGlobal(pos))
        menu.deleteLater()
        if choice is launch:
            if not QDesktopServices.openUrl(QUrl(url)):
                QMessageBox.warning(d,'Browser unavailable','Could not open the page. Right-click and choose Copy page link.')
        elif choice is link:QApplication.clipboard().setText(url)
        elif choice is copy_id:QApplication.clipboard().setText(mid or model['id'])
    listing.setContextMenuPolicy(Qt.CustomContextMenu)
    listing.customContextMenuRequested.connect(model_menu)
    listing.setRootIsDecorated(False)
    listing.setUniformRowHeights(True)
    star_font=listing.font()
    star_font.setPixelSize(19)
    def paint_star(item,fav):
        item.setText(4,'★' if fav else '☆')
        item.setForeground(4,QColor('#ffd477' if fav else '#aaaec5'))
        item.setFont(4,star_font)
        item.setTextAlignment(4,Qt.AlignCenter)
        item.setToolTip(4,'Remove favorite' if fav else 'Add favorite')
    listing.itemClicked.connect(lambda item,col:toggle_star(item.model_key[1]) if col==4 else None)
    listing.setHeaderLabels(['Model','Provider','Type','Rate','★','Max duration','Image refs'])
    listing.header().moveSection(4,0)
    listing.header().setSectionResizeMode(4,QHeaderView.Fixed)
    listing.setColumnWidth(4,56)
    header=listing.header()
    header.moveSection(header.visualIndex(5),2)
    header.moveSection(header.visualIndex(6),2)
    header.setResizeContentsPrecision(40)
    header.setSectionsClickable(True)
    header.setSectionsMovable(False)
    header.setCursor(Qt.PointingHandCursor)
    for i in range(7):
        listing.headerItem().setToolTip(i,'Click to sort by '+sort.itemText(i*2)+'. Click again to reverse.')
    def sort_by(column):
        first=column*2
        sort.setCurrentIndex(first+int(sort.currentIndex()==first))
    header.sectionClicked.connect(sort_by)
    listing.header().setStretchLastSection(False)
    listing.header().setSectionResizeMode(0,QHeaderView.Stretch)
    for col in (1,2,3,5,6):listing.header().setSectionResizeMode(col,QHeaderView.ResizeToContents)
    listing.setSelectionMode(QAbstractItemView.SingleSelection)
    body.addWidget(listing,1)
    side=QFrame()
    side.setObjectName('inspector')
    side.setFixedWidth(255)
    panel=QVBoxLayout(side)
    panel.setContentsMargins(16,18,16,18)
    body.addWidget(side)
    source=label('')
    name=label('','title')
    info=label('')
    for w in (source,name):
        w.setWordWrap(True)
        panel.addWidget(w)
    scroll=QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    info.setTextFormat(Qt.PlainText)
    info.setWordWrap(True)
    info.setAlignment(Qt.AlignTop|Qt.AlignLeft)
    info.setTextInteractionFlags(Qt.TextSelectableByMouse)
    scroll.setWidget(info)
    panel.addWidget(scroll,1)
    check=QPushButton('Check model inputs')
    check.setToolTip('Read this model’s settings from the provider. No files or prompts are sent.')
    panel.addWidget(check)
    visibility=QPushButton('Hide model')
    visibility.setObjectName('visibilityToggle')
    visibility.setCursor(Qt.PointingHandCursor)
    panel.addWidget(visibility)
    favorite_button=QPushButton()
    favorite_button.setObjectName('favoriteToggle')
    favorite_button.setCursor(Qt.PointingHandCursor)
    panel.addWidget(favorite_button)
    choose=QPushButton('Select model')
    choose.setObjectName('action')
    panel.addWidget(choose)
    footer=label('')
    footer.setWordWrap(True)
    bottom=QHBoxLayout()
    bottom.addWidget(footer,1)
    load_limits=QPushButton('Load missing details')
    load_limits.setObjectName('loadMissingDurations')
    load_limits.setToolTip('Fetch input and duration details for filtered models. Close the picker to stop.')
    bottom.addWidget(load_limits)
    refresh_models=QPushButton('Refresh models')
    refresh_models.setToolTip('Reload the selected provider’s catalog now. Catalogs refresh automatically after seven days.')
    bottom.addWidget(refresh_models)
    bottom.addWidget(hidden)
    layout.addLayout(bottom)
    keys={'mart':'key','kinovi':'kkey'}
    if 'dreamina' in names:keys['dreamina']='dm_models'
    retries={}
    for code in keys:
        title='Kinovi' if code=='kinovi' else names[code]
        button=QPushButton('Retry '+title)
        button.setAutoDefault(False)
        panel.insertWidget(panel.indexOf(favorite_button),button)
        retries[code]=button
    def loading(code):
        return any(kind in (code+'_refresh',code+'_picker') for _,kind in getattr(o,'jobs',{}).values())
    def has_key(code):
        if code=='dreamina':return provider.currentData()=='dreamina'
        return bool(getattr(o,keys[code],''))
    def missing_catalogs():
        rows=catalog()
        return [code for code in keys if provider.currentData() in (code,'') and not rows[code]]
    checked=set()
    def refresh_scope():
        return [c for c in keys if provider.currentData() in (c,'') and has_key(c)]
    def request_catalogs(only=None,force=False):
        if hasattr(o,'sync_catalog'):
            for code in refresh_scope():
                if only and code!=only:continue
                if not force and not only and code in checked:continue
                checked.add(code)
                if code=='dreamina':
                    if force or not o.dm_models or not o.dm_store.fresh():o.dm_refresh(picker=True,force=force)
                else:o.sync_catalog(code,force=force,prices=True)
            return
        for code in missing_catalogs():
            if (only is None or code==only) and has_key(code) and not loading(code):
                if code=='mart':o.load_mart_picker()
                elif code=='dreamina':o.dm_refresh(picker=True)
                else:o.load_kinovi_picker()
    def catalog_status(code):
        title=names[code]
        if code=='dreamina' and not loading(code):return 'Choose Dreamina Direct to load models or use Studio → Dreamina setup.'
        if not has_key(code):return f'Select {title} in the workspace and add your API key.'
        if loading(code):return f'Loading {title} models…'
        return f'{title} returned no models. Check your key or connection and retry.'
    def catalog():
        rows={'mart':o.mart_models,'kinovi':o.kinovi_models,
              'vivix':[dict(id=k,display_name=v,type='video') for k,v in vivix.items()]}
        if 'dreamina' in names:rows['dreamina']=o.dm_models
        rows[o.provider]=o.models
        return rows
    failed_checks=set()
    def details():
        item=listing.currentItem()
        can_check=bool(item and item.model_key[0] in ('mart','kinovi') and
                       has_key(item.model_key[0]) and hasattr(o,'fetch_duration_limit'))
        check.setVisible(can_check)
        check.setText('Recheck model inputs' if item and item.model_key not in missing_limits else 'Check model inputs')
        check.setEnabled(not pending and not requested and not any(getattr(v,"busy",False) for v in getattr(o,"catalogs",{}).values()))
        choose.setEnabled(bool(item))
        favorite_button.setVisible(bool(item))
        visibility.setVisible(bool(item))
        if not item:
            source.setText('')
            missing=missing_catalogs()
            if missing:
                name.setText(' / '.join(names[c] for c in missing))
                info.setText('\n'.join(catalog_status(c) for c in missing))
                return
            name.setText('No matches' if o.models or provider.currentData()!=o.provider else 'Catalog unavailable')
            info.setText('Try a different search or refresh the provider from the workspace.')
            return
        p,m=item.data(0,Qt.UserRole)
        source.setText(names[p]+'   /   '+model_type(m))
        name.setText(str(m.get('display_name') or m['id'].split('/')[-1]).replace('-',' '))
        unit,extra=prices(o,p,m,rate)
        lines=[item.inputs,unit,*extra,m['id']]
        if item.model_key in failed_checks:
            lines.insert(0,'Lookup failed. Previous details kept. Try again.')
        if item.limit:lines.insert(1,f'Max duration · {item.limit} s')
        scroll.verticalScrollBar().setValue(0)
        visibility.setText('Unhide model' if m['id'] in hidden_models(o.cfg,p) else 'Hide model')
        favorite_button.setText('★  Remove favorite' if m['id'] in o.cfg.get('favorites',[]) else '☆  Add favorite')
        info.setText('\n\n'.join(lines))
    def toggle_star(mid):
        old=o.cfg.get('favorites',[])
        removing=mid in old
        o.cfg['favorites']=[x for x in old if x!=mid] if removing else old+[mid]
        try:
            o.kinovi_save()  # Window's existing shared settings writer
        except OSError as e:
            o.cfg['favorites']=old
            QMessageBox.warning(d,'Could not save favorites',str(e))
            return
        if (o.model.currentData() or {}).get('id')==mid:
            o.star.setText('☆' if removing else '★')
        if favorites.isChecked() or sort.currentIndex()//2==4:
            top=listing.verticalScrollBar().value()
            fill()
            listing.verticalScrollBar().setValue(top)
        else:
            for i in range(listing.topLevelItemCount()):
                item=listing.topLevelItem(i)
                if item.model_key[1]==mid:paint_star(item,not removing)
            details()
        if not listing.topLevelItemCount() and favorites.isChecked():
            name.setText('No matching favorites')
            info.setText('Turn off ★ Favorites to see other models.')
    def toggle_current():
        item=listing.currentItem()
        if item:toggle_star(item.data(0,Qt.UserRole)[1]['id'])
    favorite_button.clicked.connect(toggle_current)
    def toggle_visibility():
        item=listing.currentItem()
        if not item:return
        p,m=item.data(0,Qt.UserRole)
        row=listing.indexOfTopLevelItem(item)
        top=listing.verticalScrollBar().value()
        ids=hidden_models(o.cfg,p)
        ids.symmetric_difference_update([m['id']])
        try:save_hidden(o,p,ids)
        except OSError as e:
            QMessageBox.warning(d,'Could not save model visibility',str(e))
            return
        # Preserve the other rows, in-flight duration lookups and live draft.
        if hidden.isChecked():
            item.setText(0,('[Hidden]  ' if m['id'] in ids else '')+item.title)
        else:
            missing_limits.pop(item.model_key,None)
            with QSignalBlocker(listing):
                listing.takeTopLevelItem(row)
                count=listing.topLevelItemCount()
                if count:listing.setCurrentItem(listing.topLevelItem(min(row,count-1)))
        details()
        update_footer()
        listing.verticalScrollBar().setValue(top)
    visibility.clicked.connect(toggle_visibility)
    # Only a click can populate this queue. Opening, filtering and sorting are local.
    from collections import deque
    from concurrent.futures import ThreadPoolExecutor
    from duration_settings import max_duration
    pool=ThreadPoolExecutor(max_workers=2)
    pending={}
    requested=deque()
    missing_limits={}
    parsed_limits={}
    class ModelRow(QTreeWidgetItem):
        def __lt__(self,other):
            if header.sortIndicatorSection()==3:
                descending=header.sortIndicatorOrder()==Qt.DescendingOrder
                def key(row):
                    tie=(row.title.casefold(),row.text(1),row.model_key[1])
                    if row.cost is None:return (1,tie)
                    currency,unit,value=row.cost
                    return (0,currency,unit,-value if descending else value,tie)
                return key(other)<key(self) if descending else key(self)<key(other)
            a,b=self.limit,other.limit
            if a is None or b is None:
                if a is b:return False
                return (a is None) if header.sortIndicatorOrder()==Qt.DescendingOrder else (b is None)
            return a<b
    if not hasattr(o,'duration_limits'):o.duration_limits={}
    def limit_for(p,m):
        mid=m['id']
        detail=(o.model_cache.get(mid) if p=='mart' else
                getattr(o,'kinovi_contracts',{}).get(mid) if p=='kinovi' else None)
        token=(p,mid,id(m),id(detail))
        if token not in parsed_limits:
            try:parsed_limits[token]=max_duration(p,m,detail)
            except (ValueError,TypeError,AttributeError,KeyError,OverflowError):parsed_limits[token]=None
        value=parsed_limits[token]
        if value is not None:return value
        key=p,mid
        store=getattr(o,'catalogs',{}).get(p)
        if store and mid in store.limits:return store.limits[mid]
        if key in o.duration_limits:return o.duration_limits[key]
        if p in ('mart','kinovi') and not detail and hasattr(o,'fetch_duration_limit') and has_key(p):
            missing_limits[key]=None
        return None
    def inputs_for(p,m,media):
        mid=m['id']
        detail=(o.model_cache.get(mid) if p=='mart' else
                getattr(o,'kinovi_contracts',{}).get(mid) if p=='kinovi' else None)
        try:
            result=reference_info(p,m,detail,media=='Video')
        except (TypeError,KeyError,AttributeError,ValueError):
            result=None,'Unknown','Reference support unknown'
        if (result[0] is None and media in ('Image','Video') and p in ('mart','kinovi')
                and not detail and hasattr(o,'fetch_duration_limit') and has_key(p)):
            missing_limits[p,mid]=None
            return None,'Check','Use Check model inputs to look up reference limits.'
        return result
    def start_limits(selected=False):
        if pending or requested:return
        if selected:
            item=listing.currentItem()
            if not item:return
            missing_limits[item.model_key]=item
        for code in refresh_scope():
            if hasattr(o,'stop_duration_scan'):o.stop_duration_scan(code)
            if code in getattr(o,'catalogs',{}):o.catalogs[code].remaining=0
        requested.extend([listing.currentItem().model_key] if selected else missing_limits)
        check.setEnabled(False)
        poll_limits()
    load_limits.clicked.connect(lambda:start_limits())
    check.clicked.connect(lambda:start_limits(True))
    def poll_limits():
        if not pending and not requested:return
        for key,future in list(pending.items()):
            if not future.done():continue
            del pending[key]
            value=None
            try:
                value=future.result()
                if isinstance(value,tuple):
                    value,detail,stamp=value
                    store=o.catalogs[key[0]]
                    if stamp!=store.stamp:
                        continue
                    store.details[key[1]]=detail
                failed_checks.discard(key)
                o.duration_limits[key]=value
            except Exception:
                # A failed recheck must leave the last confirmed settings intact.
                failed_checks.add(key)
            item=missing_limits.pop(key,None)
            if item is not None:
                p,m=item.data(0,Qt.UserRole)
                inputs=inputs_for(p,m,item.text(2))
                if key in missing_limits:missing_limits[key]=item
                item.inputs=inputs[2]
                item.setText(6,inputs[1])
                item.setToolTip(6,item.inputs)
                if item is listing.currentItem():details()
                item.limit=value
                item.setText(5,f'{value} s' if value else '—')
                item.setToolTip(5,'Maximum video duration' if value else 'Duration unavailable')
        while requested and len(pending)<2:
            key=requested.popleft()
            item=missing_limits.get(key)
            if item is None:continue
            p,m=item.data(0,Qt.UserRole)
            store=getattr(o,'catalogs',{}).get(p)
            extra=(store,store.stamp) if store else ()
            pending[key]=pool.submit(o.fetch_duration_limit,p,m,getattr(o,keys[p]),*extra)
            item.setText(6,'…')
            if item.text(2)=='Video':item.setText(5,'…')
        if not pending and not requested:
            pos=listing.verticalScrollBar().value()
            fill()
            listing.verticalScrollBar().setValue(pos)
        update_footer()
    def fill(*_):
        listing.setColumnHidden(5,kind.currentText()=='Image')
        listing.setColumnHidden(2,kind.currentIndex()!=0)
        listing.setColumnHidden(1,bool(provider.currentData()))
        missing_limits.clear()
        old=listing.currentItem()
        key=(o.provider,(o.model.currentData() or {}).get('id'))
        if old:
            p,m=old.data(0,Qt.UserRole)
            key=p,m['id']
        listing.clear()
        terms=search.text().casefold().split()
        manage.setVisible(provider.currentData()==o.provider and o.provider!='vivix')
        hidden_sets={p:hidden_models(o.cfg,p) for p in names}
        matches=[]
        column,descending=divmod(sort.currentIndex(),2)
        recent=o.cfg.get('recent',[])
        header.setSortIndicatorShown(column<7)
        if column<7:header.setSortIndicator(column,Qt.DescendingOrder if descending else Qt.AscendingOrder)
        for p,rows in catalog().items():
            if provider.currentData() and provider.currentData()!=p:continue
            for m in rows:
                if sort.currentText()=='Recent' and m['id'] not in recent:continue
                if mode.currentIndex() and mode_of(m)!=mode.currentText():continue
                if audio.currentIndex() and not audio_match({**m,**(o.model_cache.get(m['id'],{}) if p=='mart' else {})},audio.currentText()):continue
                mid=m['id']
                if mid in hidden_sets[p] and not hidden.isChecked():continue
                title=str(m.get('display_name') or mid.replace('-',' '))
                fav=mid in o.cfg.get('favorites',[])
                if favorites.isChecked() and not fav:continue
                if kind.currentIndex() in (1,2) and kind.currentText()!=model_type(m):continue
                if not all(t in (names[p]+' '+mid+' '+title).casefold() for t in terms):continue
                shown,_,cost=price_info(o,p,m,rate)
                media=model_type(m)
                limit=limit_for(p,m) if media=='Video' else None
                inputs=inputs_for(p,m,media)
                minimum=refs_filter.currentData()
                count=inputs[0]
                if minimum and (count is None or (1 if count==-1 else count)<minimum):
                    missing_limits.pop((p,mid),None)
                    continue
                matches.append((title,names[p],media,shown,not fav,p,m,cost,limit,inputs))
        # Stable tie-breaks across providers. Reverse only the amount within each unit.
        matches.sort(key=lambda row:(row[0].casefold(),row[1],row[6]['id']))
        if column==3:
            def by_rate(row):
                cost=row[7]
                if cost is None:return (1,)
                currency,unit,value=cost
                return (0,currency,unit,-value if descending else value)
            matches.sort(key=by_rate)
        elif column==4:matches.sort(key=lambda row:row[4],reverse=bool(descending))
        elif column==5:matches.sort(key=lambda row:(row[8] is None,(-1 if descending else 1)*(row[8] or 0)))
        elif column==6:
            def by_refs(row):
                n=row[9][0]
                if n is None:return (2,0)
                if n==-1:return (1,0)
                return (0,-n if descending else n)
            matches.sort(key=by_refs)
        elif column==7:matches.sort(key=lambda row:recent.index(row[6]['id']))
        else:matches.sort(key=lambda row:row[column].casefold(),reverse=bool(descending))
        rows_to_add=[]
        selected=None
        for title,provider_name,media,shown,unstarred,p,m,_cost,limit,inputs in matches:
            mid=m['id']
            fav=not unstarred
            label_text=('[Hidden]  ' if mid in hidden_sets[p] else '')+title
            duration=f'{limit} s' if limit is not None else '…' if (p,mid) in pending else '—'
            item=ModelRow([label_text,provider_name,media,shown,'',duration,inputs[1]])
            item.inputs=inputs[2]
            item.setToolTip(6,item.inputs)
            item.setForeground(6,QColor('#98e7ce' if inputs[0] else '#b2aec8'))
            if (p,mid) in missing_limits:missing_limits[p,mid]=item
            item.cost=_cost
            item.limit=limit
            item.model_key=(p,mid)
            item.title=title
            item.setToolTip(5,'Longest advertised output across modes' if limit else
                            'Checking provider limits' if duration=='…' else
                            'Use Load missing details to check' if (p,mid) in missing_limits else
                            'No published duration found' if media=='Video' else 'Not applicable')
            item.setData(0,Qt.UserRole,(p,m))
            item.setToolTip(0,mid+'\nRight-click for the provider page or to copy the model ID.')
            paint_star(item,fav)
            rows_to_add.append(item)
            if key==(p,mid):selected=item
        listing.addTopLevelItems(rows_to_add)
        if selected is not None:listing.setCurrentItem(selected)
        if not listing.currentItem() and listing.topLevelItemCount():listing.setCurrentItem(listing.topLevelItem(0))
        details()
        update_footer()
    def update_footer():
        column=sort.currentIndex()//2
        missing=missing_catalogs()
        busy=bool(requested or pending)
        scanning=sum(getattr(o.catalogs[c],'remaining',0) for c in refresh_scope() if c in getattr(o,'catalogs',{}))
        load_limits.setVisible(bool(missing_limits or busy) and not scanning)
        load_limits.setEnabled(not busy and not any(getattr(v,'busy',False) for v in getattr(o,'catalogs',{}).values()))
        check.setEnabled(load_limits.isEnabled())
        load_limits.setText(f'Loading details ({len(requested)+len(pending)} left)' if busy else 'Load missing details')
        refresh_models.setEnabled(not busy and bool(refresh_scope()) and not any(loading(c) for c in refresh_scope()))
        for code,button in retries.items():
            button.setVisible(code in missing and has_key(code) and not loading(code))
        messages=[str(listing.topLevelItemCount())+' models']
        if scanning:messages.append(f'Checking durations · {scanning} left')
        if refs_filter.currentData():messages.append('Confirmed matches only. Clear the image filter to check missing details.')
        if column==3:messages.append('Rates grouped by currency and unit. Live quotes last.')
        messages.extend(catalog_status(code) for code in missing)
        for c in refresh_scope():
            msg=getattr(o,'catalog_status',{}).get(c)
            if msg and c not in missing:messages.append(names[c]+' '+msg)
        footer.setText('    ·    '.join(messages))
    def apply(*_):
        item=listing.currentItem()
        if not item:return
        p,m=item.data(0,Qt.UserRole)
        if any(kind not in ('kinovi_picker','mart_picker','dreamina_picker') for _,kind in o.jobs.values()):
            QMessageBox.information(d,'Studio busy','Wait for the current operation to finish.')
            return
        # Preserve filters whenever the requested row is already available.
        def index():
            return next((i for i in range(o.model.count()) if (o.model.itemData(i) or {}).get('id')==m['id']),-1)
        if p!='vivix' and m['id'] in hidden_models(o.cfg,p):
            with QSignalBlocker(o.show_hidden):o.show_hidden.setChecked(True)
        if p!='vivix' and (p!=o.provider or index()<0):
            for w in (o.kind,o.mode,o.audio_filter,o.sort,o.search):
                with QSignalBlocker(w):
                    if w is o.search:w.clear()
                    else:w.setCurrentIndex(0)
            if p==o.provider:o.filter_models()
        if p!=o.provider:
            if p=='kinovi':o.kinovi_selected=m['id']
            if p=='dreamina':o.cfg['dm_model']=m['id']
            if p=='mart':o.cfg['model']=m['id']
            o.provider_select.setCurrentIndex(o.provider_select.findData(p))
        i=index()
        if i<0:
            QMessageBox.information(d,'Model unavailable','Refresh this provider and try again.')
            fill()
            return
        o.model.setCurrentIndex(i)
        d.accept()
    for combo in (mode,audio,sort,refs_filter):combo.currentIndexChanged.connect(fill)
    sort.currentIndexChanged.connect(lambda *_:QTimer.singleShot(0,listing,listing.scrollToTop))
    favorites.toggled.connect(fill)
    hidden.toggled.connect(fill)
    search.textChanged.connect(fill)
    # Keep the workspace provider as the opening scope. Comparison has its own view.
    saved=o.cfg.get('model_picker_views')
    views=dict(saved) if isinstance(saved,dict) else {}
    kind.setCurrentIndex(max(0,kind.findText(str(o.cfg.get('model_picker_type','')))))
    def scope():
        return provider.currentData() or 'all'
    def restore_view():
        view=views.get(scope())
        if not isinstance(view,dict):view={}
        default=scope()==o.provider and current_id in o.cfg.get('favorites',[])
        with QSignalBlocker(favorites),QSignalBlocker(sort):
            favorites.setChecked(view.get('favorites',default) is True)
            sort.setCurrentIndex(max(0,sort.findText(str(view.get('sort','')))))
    def remember_view(*_):
        views[scope()]={'favorites':favorites.isChecked(),
                        'sort':sort.currentText()}
    restore_view()
    favorites.toggled.connect(remember_view)
    sort.currentIndexChanged.connect(remember_view)
    def change_scope(*_):
        restore_view()
        request_catalogs()
        fill()
    for code,button in retries.items():
        button.clicked.connect(lambda checked=False,c=code:(request_catalogs(c),fill()))
    provider.currentIndexChanged.connect(change_scope)
    # A live catalog may finish loading while this modal picker is open.
    from PySide6.QtCore import QTimer
    refresh_timer=QTimer(d)
    refresh_timer.setInterval(350)
    def revision():
        return (id(getattr(o,"dm_models",None)),loading("dreamina"),o.provider,id(o.models),len(o.models),id(o.kinovi_models),len(o.kinovi_models),id(o.mart_models),len(o.mart_models),loading("mart"),loading("kinovi"))
    def reload_models():
        request_catalogs(force=True)
        last[0]=revision()
        update_footer()
    refresh_models.clicked.connect(reload_models)
    request_catalogs()
    stamps={c:v.stamp for c,v in getattr(o,'catalogs',{}).items()}
    last=[revision()]
    def refresh_if_changed():
        if last[0]!=revision():
            previous=last[0]
            last[0]=revision()
            # When only prices changed, keep the existing rows and selection.
            stores=getattr(o,'catalogs',{})
            if stores and previous[:3]==last[0][:3] and all(stamps[c]==v.stamp for c,v in stores.items()):
                if previous[3:9]==last[0][3:9]:
                    update_footer()
                    return
                latest={(c,m['id']):m for c,store in stores.items() for m in store.rows}
                resort=False
                for i in range(listing.topLevelItemCount()):
                    item=listing.topLevelItem(i)
                    m=latest.get(item.model_key)
                    if m is None:continue
                    c=item.model_key[0]
                    shown,_,cost=price_info(o,c,m,rate)
                    if cost!=item.cost:resort=True
                    item.cost=cost
                    if shown!=item.text(3) or item.data(0,Qt.UserRole)[1]!=m:
                        item.setText(3,shown)
                        item.setData(0,Qt.UserRole,(c,m))
                if resort and sort.currentIndex()//2==3:
                    pos=listing.verticalScrollBar().value()
                    listing.sortItems(3,header.sortIndicatorOrder())
                    listing.verticalScrollBar().setValue(pos)
                details()
                update_footer()
                return
            for c,store in getattr(o,'catalogs',{}).items():
                if stamps[c]!=store.stamp:
                    stamps[c]=store.stamp
                    requested.clear()
                    parsed_limits.clear()
            pos=listing.verticalScrollBar().value()
            fill()
            listing.verticalScrollBar().setValue(pos)
    # Reflect completed background reads without triggering network work or moving rows on each tick.
    last_scan=[None]
    changed_limits=[False]
    def show_limits():
        stores=getattr(o,'catalogs',{})
        counts=tuple((getattr(v,'remaining',0),len(v.limits)) for v in stores.values())
        if counts==last_scan[0]:return
        last_scan[0]=counts
        for key,item in list(missing_limits.items()):
            store=stores.get(key[0])
            if not store or key[1] not in store.limits or key in pending or key[1] not in store.details:continue
            changed_limits[0]=True
            value=store.limits[key[1]]
            p,m=item.data(0,Qt.UserRole)
            missing_limits.pop(key,None)
            inputs=inputs_for(p,m,item.text(2))
            if key in missing_limits:missing_limits[key]=item
            item.inputs=inputs[2]
            item.setText(6,inputs[1])
            item.setToolTip(6,item.inputs)
            item.limit=value
            item.setText(5,f'{value} s' if value else '—')
            item.setToolTip(5,'Maximum video duration' if value else 'Duration unavailable')
        if changed_limits[0] and not pending and not requested and not any(count for count,_ in counts):
            changed_limits[0]=False
            fill()
            return
        update_footer()
    refresh_timer.timeout.connect(refresh_if_changed)
    refresh_timer.timeout.connect(show_limits)
    refresh_timer.start()
    if hasattr(o,'fetch_duration_limit'):refresh_timer.timeout.connect(poll_limits)
    kind.currentIndexChanged.connect(fill)
    listing.currentItemChanged.connect(lambda *_:details())
    listing.itemDoubleClicked.connect(lambda item,col: apply() if col!=4 else None)
    choose.clicked.connect(apply)
    for b in d.findChildren(QPushButton):b.setAutoDefault(False)
    search.returnPressed.connect(apply)
    fill()
    def reveal_current():
        if listing.currentItem():
            listing.scrollToItem(listing.currentItem(),QAbstractItemView.PositionAtCenter)
    QTimer.singleShot(0,listing,reveal_current)
    search.setFocus()
    try:d.exec()
    finally:
        refresh_timer.stop()
        pool.shutdown(wait=False,cancel_futures=True)
    if (views and views!=saved) or kind.currentText()!=o.cfg.get('model_picker_type','All types'):
        o.cfg['model_picker_type']=kind.currentText()
        o.cfg['model_picker_views']=views
        try:o.kinovi_save()
        except OSError as e:
            QMessageBox.warning(o,'Model filters','Could not save filters for the next launch. '+str(e))
    d.deleteLater()

def inspector(body, grid, library, thumbs, use, preview, replacing):
    box=QFrame()
    box.setObjectName('inspector')
    box.setFixedWidth(232)
    body.addWidget(box)
    l=QVBoxLayout(box)
    l.setContentsMargins(13,16,13,16)
    picture=QLabel()
    picture.setFixedSize(204,210)
    picture.setAlignment(Qt.AlignCenter)
    picture.setStyleSheet('background:#0b0d17;border-radius:8px')
    title=label('')
    title.setStyleSheet('font-weight:bold;color:white;font-size:14px')
    meta=label('')
    for w in (picture,title,meta):
        w.setWordWrap(True)
        l.addWidget(w)
    l.addStretch()
    play=QPushButton('Preview')
    play.clicked.connect(preview)
    l.addWidget(play)
    add=QPushButton('Use as replacement' if replacing else 'Add to references')
    add.setObjectName('action')
    add.clicked.connect(use)
    l.addWidget(add)
    def update(*_):
        items=grid.selectedItems()
        picture.clear()
        title.setText(f'{len(items)} selected' if items else 'Select a file')
        meta.clear()
        play.setEnabled(len(items)==1)
        add.setEnabled(bool(items))
        if not items:return
        a=next((a for a in library.items if a['id']==items[0].data(Qt.UserRole)),None)
        if not a:return
        p=library.path(a)
        if len(items)==1:title.setText(a['name'])
        title.setToolTip(a['name'])
        fields=[a['kind'],a.get('category','')]
        try:
            fields.append(f'{p.stat().st_size/1048576:.2f} MiB')
        except OSError:
            meta.setText('File unavailable')
            play.setEnabled(False)
            return
        pix=QPixmap()
        if a['kind']=='Image':
            reader=QImageReader(str(p))
            size=reader.size()
            if size.isValid():
                fields.append(f'{size.width()} × {size.height()}')
                reader.setAutoTransform(True)
                reader.setScaledSize(size.scaled(picture.size(),Qt.KeepAspectRatio))
                pix=QPixmap.fromImage(reader.read())
        elif a['kind']=='Video':
            cached=thumbs.cached(p)
            if cached:
                path,ms=cached
                pix=QPixmap(str(path))
                fields.append(f'{ms//60000}:{ms//1000%60:02d}')
        elif a['kind']=='Audio':pix=items[0].icon().pixmap(520,300)
        if pix.isNull():pix=items[0].icon().pixmap(64,64)
        else:pix=pix.scaled(picture.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation)
        picture.setPixmap(pix)
        meta.setText('\n\n'.join(filter(None,fields)))
    grid.itemSelectionChanged.connect(update)
    thumbs.ready.connect(lambda path: update() if grid.selectedItems() else None)
    update()
