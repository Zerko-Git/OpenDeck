#!/usr/bin/env python3
from PySide6.QtWidgets import *
from PySide6.QtGui import *
from PySide6.QtCore import *
from core import *
import sys

LIME=COLORS[0]
DIM='#969ba6'
STYLE="""
QWidget {background:#121417;color:#f1f3f5;font-family:'Inter','Noto Sans',sans-serif;font-size:13px}
QLabel {background:transparent}
QFrame#card {background:#1b1e22;border:1px solid #2b2e34;border-radius:16px}
QFrame#card QWidget {background:transparent}
QFrame#card QLineEdit,QFrame#card QSpinBox,QLineEdit,QSpinBox,QPlainTextEdit {background:#111316;border:1px solid #34383e;border-radius:8px;padding:7px;selection-background-color:#557044}
QPlainTextEdit:focus,QLineEdit:focus,QFrame#card QLineEdit:focus {border:1px solid #a4ca6b}
QPushButton,QFrame#card QPushButton {border-radius:8px;border:1px solid #363b42;background:#24282d;padding:8px 12px;font-weight:600}
QPushButton:hover,QFrame#card QPushButton:hover {background:#343941}
QPushButton:pressed {background:#4b5057}
QPushButton#primary,QFrame#card QPushButton#primary {background:#c3f676;color:#17220b;border:1px solid #c3f676}
QPushButton#primary:hover,QFrame#card QPushButton#primary:hover {background:#d6ff97}
QPushButton:disabled,QFrame#card QPushButton:disabled {color:#767a80}
QPushButton#danger {color:#fba0ab}
QSlider::groove:horizontal {background:#3a4248;height:4px;border-radius:2px}
QSlider::handle:horizontal {background:#c3f676;width:12px;margin:-4px 0;border-radius:6px}
QSlider::sub-page:horizontal {background:#91b958}
QScrollArea {border:0}
QScrollBar:vertical {width:6px;background:#1b1e22}
QScrollBar::handle:vertical {background:#50555e;border-radius:3px;min-height:25px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
QListWidget {background:#191c20;border:none;outline:0}
QListWidget::item:selected {background:#38432d;border-radius:8px}
QCheckBox::indicator {width:18px;height:18px;border-radius:5px;border:1px solid #484e58;background:#121417}
QCheckBox::indicator:checked {background:#c3f676;border:1px solid #c3f676}
QToolTip {color:white;background:#202327;border:1px solid #454b54;padding:6px}
"""
def label(text,size=13,color='#f1f3f5',weight=500):
    l=QLabel(text);l.setTextFormat(Qt.PlainText)
    l.setStyleSheet(f'color:{color};font-size:{size}px;font-weight:{weight}')
    return l
def draw_symbol(p,name,center,size,color):
    font=SYMBOLS if name in SERPANTINUM else LUCIDE
    index=font.glyphIndexesForString(chr(ICONS.get(name,ICONS['zap'])))[0]
    path=font.pathForGlyph(index)
    box=path.boundingRect()
    if box.isEmpty():return
    scale=size/max(box.width(),box.height())
    p.save()
    p.translate(center);p.scale(scale,scale);p.translate(-box.center())
    p.fillPath(path,QColor(color))
    p.restore()

def glyph(name,size=20,color='#e3e5ea'):
    pix=QPixmap(size*2,size*2);pix.fill(Qt.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.Antialiasing)
    draw_symbol(p,name,QPointF(size,size),size*1.65,color)
    p.end();pix.setDevicePixelRatio(2);return QIcon(pix)

def search_text(name):
    return re.sub(r'[^a-z0-9]+',' ',name.lower()).strip()

ALIASES=json.loads((HERE/'assets/aliases.json').read_text())
PICKABLE=[name for name in ICONS if name not in ALIASES]
SEARCH_NAMES={n:search_text(n) for n in ICONS}

def glyph_title(name):
    label=re.sub(r'^nf-[^-]+-','',name).replace('-',' ').capitalize()
    label=re.sub(r'github','GitHub',label,flags=re.I)
    return f'{label} · {name}' if name in SERPANTINUM else f'{label} · Lucide'


def matching_icons(text):
    words=search_text(text).split()
    if not words:return PICKABLE
    results=[]
    for name,key in SEARCH_NAMES.items():
        terms=key+(' serpantinum nerd fonts' if name in SERPANTINUM else ' lucide')
        if all(word in terms for word in words):results.append(name)
    results.sort(key=lambda n:(not SEARCH_NAMES[n].endswith(' '.join(words)),len(n)))
    return list(dict.fromkeys(ALIASES.get(n,n) for n in results))

def btn(text,icon,fn,primary=False):
    b=QPushButton(text);b.setCursor(Qt.PointingHandCursor)
    if icon:b.setIcon(glyph(icon,18,'#15200a' if primary else '#dee2e9'))
    if primary:b.setObjectName('primary')
    if fn:b.clicked.connect(lambda:fn())
    return b
def row(*items):
    layout=QHBoxLayout();layout.setSpacing(9)
    for it in items:
        if it is None:layout.addStretch()
        elif isinstance(it,QLayout):layout.addLayout(it)
        else:layout.addWidget(it)
    return layout
def panel():
    w=QFrame();w.setObjectName('card');v=QVBoxLayout(w);v.setContentsMargins(18,18,18,18);v.setSpacing(10)
    return w,v
class Stepper(QSpinBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        opt=QStyleOptionSpinBox();self.initStyleOption(opt)
        for part,n in [(QStyle.SC_SpinBoxUp,'chevron-up'),(QStyle.SC_SpinBoxDown,'chevron-down')]:
            r=self.style().subControlRect(QStyle.CC_SpinBox,opt,part,self)
            p.fillRect(r,QColor('#272b30'))
            glyph(n,14).paint(p,r)
        p.end()
def spin(lo,hi):
    s=Stepper();s.setRange(lo,hi);s.setFixedWidth(61);s.setKeyboardTracking(False);return s

class Picker(QDialog):
    def __init__(self,parent,current):
        super().__init__(parent);self.setWindowTitle('Choose a glyph');self.resize(570,460)
        v=QVBoxLayout(self);v.setContentsMargins(18,18,18,18);v.setSpacing(12)
        cancel=btn('Cancel','x',self.reject)
        cancel.setAutoDefault(False)
        v.addLayout(row(label('Choose a glyph',20,weight=700),None,cancel))
        self.cancelShortcut=QShortcut(QKeySequence('Esc'),self)
        self.cancelShortcut.activated.connect(self.reject)
        search=QLineEdit();search.setPlaceholderText(f'Search {len(PICKABLE):,} glyphs by name…');v.addWidget(search)
        grid=QListWidget();grid.setViewMode(QListView.IconMode);grid.setResizeMode(QListView.Adjust)
        grid.setMovement(QListView.Static);grid.setGridSize(QSize(57,53));grid.setIconSize(QSize(30,30))
        v.addWidget(grid)
        self.name=current
        foot=label('',12,DIM);v.addWidget(foot)
        matched=[];cache={}
        def fill():
            for n in matched[grid.count():grid.count()+100]:
                if n not in cache:cache[n]=glyph(n,30)
                it=QListWidgetItem(cache[n],'');it.setData(Qt.UserRole,n);it.setToolTip(glyph_title(n));grid.addItem(it)
                if n==ALIASES.get(current,current):it.setSelected(True)
        def search_for(t):
            with QSignalBlocker(grid.verticalScrollBar()):grid.clear()
            matched[:]=matching_icons(t)
            fill();foot.setText(f'{len(matched)} glyphs   ·   Click to choose')
        def choose(it):
            self.name=it.data(Qt.UserRole);self.accept()
        grid.verticalScrollBar().valueChanged.connect(lambda pos:fill() if pos>=grid.verticalScrollBar().maximum()-50 else None)
        grid.itemClicked.connect(choose);grid.itemActivated.connect(choose);search.textChanged.connect(search_for)
        search_for('');search.setFocus()

class Canvas(QWidget):
    def __init__(self,e):
        super().__init__();self.e=e;self.setMinimumSize(400,295);self.setMouseTracking(True)
        self.offset=QPointF(*e.deck['home']);self.zoom=1.;self.action=None;self.ghost=None;self.hover=None
        self.setFocusPolicy(Qt.StrongFocus)
        self.offset=self.clamp(self.offset)
        self.anim=QVariantAnimation(self)
        self.anim.setDuration(195)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self.apply_pan)
    def world_width(self):
        w,h=self.e.deck['screen'];return 1000*w/h
    def scale(self):
        return min((self.width()-40)/self.world_width(),(self.height()-52)/1000)*self.zoom
    def frame(self):
        k=self.scale();w=self.world_width()*k;h=1000*k
        return QRectF((self.width()-w)/2,(self.height()-h)/2,w,h)
    def world(self,pos):
        return (pos-self.frame().topLeft())/self.scale()+self.offset
    def box(self,b):
        k=self.scale();return QRectF(self.frame().topLeft()+(QPointF(b['x'],b['y'])-self.offset)*k,QSizeF(b['w']*k,b['h']*k))
    def hit(self,p):
        return next((b for b in reversed(self.e.deck['buttons']) if self.box(b).contains(p)),None)
    def clamp(self,pos):
        keys=self.e.deck['buttons']
        if not keys:return QPointF()
        def axis(value,origin,extent,span,home):
            a=min(b[origin] for b in keys)
            b=max(b[origin]+b[extent] for b in keys)
            if b-a<=span:return round(max(b-span,min(a,home)))
            return max(a-20,min(value,round(b-span+20)))
        x,y=self.e.deck['home']
        return QPointF(axis(pos.x(),'x','w',self.world_width(),x),axis(pos.y(),'y','h',1000,y))
    def apply_pan(self,pos):
        self.offset=self.clamp(pos);self.update()
        if self.e.usb:self.e.usb.pan(round(self.offset.x()),round(self.offset.y()))
    def pan(self,pos,send=True):
        self.anim.stop()
        if send:self.apply_pan(pos)
        else:
            self.offset=self.clamp(pos);self.update()
    def glide(self,pos):
        self.anim.stop()
        self.anim.setStartValue(self.offset)
        self.anim.setEndValue(self.clamp(pos))
        self.anim.start()
    def home(self):
        self.zoom=1.;self.glide(QPointF(*self.e.deck['home']));self.update()
    def adjust_zoom(self,f):
        self.zoom=min(3.5,max(.17,self.zoom*f));self.update()
    def wheelEvent(self,ev):
        d=ev.pixelDelta() if not ev.pixelDelta().isNull() else ev.angleDelta()
        if ev.modifiers() & Qt.ControlModifier:self.adjust_zoom(1.15 if d.y()>0 else 1/1.15)
        else:
            if ev.modifiers() & Qt.ShiftModifier:d=QPoint(d.y() or d.x(),0)
            dest=self.anim.endValue() if self.anim.state()==QAbstractAnimation.Running else self.offset
            if ev.pixelDelta().isNull():self.glide(dest-QPointF(d)/self.scale()*.65)
            else:self.pan(self.offset-QPointF(d)/self.scale())
        ev.accept()
    def mouseDoubleClickEvent(self,ev):
        if not self.hit(ev.position()) and ev.button()==Qt.LeftButton:
            q=self.world(ev.position());self.action=None
            half=default_side(self.e.deck)/2
            self.e.add((round(q.x()-half),round(q.y()-half)))
    def mousePressEvent(self,ev):
        self.anim.stop()
        p=ev.position();b=self.hit(p);self.anchor=p;self.origin=self.offset
        if not b and ev.button()==Qt.LeftButton:self.e.select(None)
        if not b or ev.button()!=Qt.LeftButton:
            self.action='pan';self.setCursor(Qt.ClosedHandCursor);return
        self.e.select(b);self.old=b.copy();self.start=self.world(p)
        if ev.modifiers()&Qt.ShiftModifier and b['photo']:self.action='image'
        elif ev.modifiers()&Qt.AltModifier:self.action='glyph'
        elif (p-self.box(b).bottomRight()).manhattanLength()<23:self.action='resize'
        else:self.action='move'
    def mouseMoveEvent(self,ev):
        p=ev.position();b=self.hit(p)
        if not self.action:
            cursor=Qt.OpenHandCursor
            if b:cursor=Qt.SizeFDiagCursor if (p-self.box(b).bottomRight()).manhattanLength()<23 else Qt.SizeAllCursor
            self.setCursor(cursor);return
        if self.action=='pan':self.pan(self.origin-(p-self.anchor)/self.scale());return
        if (p-self.anchor).manhattanLength()<3:return
        d=self.world(p)-self.start;x,y=round(d.x()),round(d.y());b=self.old.copy()
        if self.action=='move':
            b.update(x=b['x']+x,y=b['y']+y)
            if not ev.modifiers() & Qt.ControlModifier:b=dock(self.e.deck,b,10/self.scale())
        elif self.action=='resize':
            b.update(w=max(50,min(5000,b['w']+x)),h=max(50,min(5000,b['h']+y)))
            if not ev.modifiers() & Qt.ControlModifier:
                b=dock(self.e.deck,b,10/self.scale(),resize=True)
        else:
            prefix='p' if self.action=='image' else 'g'
            for axis,delta in [('x',x),('y',y)]:
                key=prefix+axis
                value=b[key]+delta
                if self.e.deck['snap'] and not ev.modifiers() & Qt.ControlModifier:
                    stops=[0]+[n[key] for n in self.e.deck['buttons'] if n['id']!=b['id']]
                    near=min(stops,key=lambda v:abs(value-v))
                    if abs(near-value)<=5/self.scale():value=near
                b[key]=max(-5000,min(5000,value))
        self.ghost=b;self.update()
    def mouseReleaseEvent(self,ev):
        if self.ghost:
            if fits(self.e.deck,self.ghost):
                self.e.selected.update(self.ghost);self.e.select(self.e.selected);self.e.changed()
            else:self.e.info.setText('Keys can touch but cannot overlap')
        self.ghost=None;self.action=None;self.unsetCursor();self.update()
    def paintEvent(self,ev):
        p=QPainter(self);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        area=QRectF(self.rect());p.fillRect(area,QColor('#101215'))
        r=self.frame();k=self.scale()
        p.fillRect(r,QColor('#181c21'))
        auto=self.e.deck.get('auto_gap',False)
        grid=self.e.deck['grid']
        step=50*k
        while step<13:step*=2
        p.setPen(QPen(QColor('#39414b' if self.e.deck['grid'] else '#2c323b'),2))
        x=(r.left()-self.offset.x()*k)%step
        while grid and not auto and x<self.width():
            y=(r.top()-self.offset.y()*k)%step
            while y<self.height():
                p.drawPoint(QPointF(x,y));y+=step
            x+=step
        if auto and (grid or (self.e.deck['snap'] and self.action in ('move','resize'))):
            (ox,oy),(dx,dy),size=cells(self.e.deck)
            p.setPen(QPen(QColor(195,246,118,100),1,Qt.DashLine))
            p.setBrush(QColor(195,246,118,12))
            for i in range(6):
                for j in range(3):
                    p.drawRoundedRect(self.box(dict(x=ox+round(dx*i),y=oy+round(dy*j),w=size,h=size)),9,9)
            p.setBrush(Qt.NoBrush)
        for b in self.e.deck['buttons']:
            if b is self.e.selected and self.ghost:continue
            self.draw_key(p,b,b is self.e.selected)
        if not self.e.deck['buttons']:
            p.setPen(QColor('#b4bfc8'))
            p.drawText(r,Qt.AlignCenter,'Double-click to add your first key')
        outside=QPainterPath();outside.addRect(area);outside.addRect(r)
        p.fillPath(outside,QColor(8,10,12,120));p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor('#88959e'),1.4));p.drawRoundedRect(r,6,6)
        if self.ghost:self.draw_key(p,self.ghost,True)
        if r.top()>24:
            p.setPen(QColor('#9ca6b1'));f=QFont('Inter');f.setPixelSize(11);p.setFont(f)
            p.drawText(QRectF(r.x(),r.top()-23,r.width(),19),Qt.AlignLeft|Qt.AlignVCenter,'PHONE VIEW')
        p.end()
    def draw_key(self,p,b,selected):
        r=self.box(b);k=self.scale()
        if not r.intersects(QRectF(self.rect())):return
        on=b['toggle'] and (not b['active'] if selected and self.e.preview else b['active'])
        c=QColor(b['color']);bg=QColor(b['bg'])
        rad=min(b['radius']*k,r.width()/2,r.height()/2)
        path=QPainterPath();path.addRoundedRect(r,rad,rad)
        p.save();p.setClipPath(path);p.fillPath(path,bg)
        if b['photo']:
            file=MEDIA/(b['photo']+'.png')
            pix=QPixmapCache.find(str(file))
            if not pix:
                pix=QPixmap(str(file));QPixmapCache.insert(str(file),pix)
            if pix and not pix.isNull():
                s=max(r.width()/pix.width(),r.height()/pix.height())*b['zoom']/100
                dest=QRectF(0,0,pix.width()*s,pix.height()*s)
                dest.moveCenter(r.center()+QPointF(b['px'],b['py'])*k)
                p.drawPixmap(dest,pix,QRectF(pix.rect()))
        if on:p.fillPath(path,QColor(c.red(),c.green(),c.blue(),45))
        if b['show']:
            symbol=b['alt' if on else 'icon']
            center=r.center()+QPointF(b['gx'],b['gy'])*k
            if symbol in SERPANTINUM:
                draw_symbol(p,symbol,center,b['size']*k,c)
            else:
                f=QFont(FONT);f.setPixelSize(max(1,round(b['size']*k)));p.setFont(f);p.setPen(c)
                g=chr(ICONS.get(symbol,ICONS['zap']))
                glyphbox=QRectF(p.fontMetrics().tightBoundingRect(g))
                p.drawText(center-glyphbox.center(),g)
        name=(b['altLabel'] if on else '') or b['label']
        if name:
            f=QFont('Inter');f.setPixelSize(max(1,round(min(34,b['h']*.16)*k)));f.setWeight(QFont.DemiBold);p.setFont(f)
            text=p.fontMetrics().elidedText(name,Qt.ElideRight,max(1,int(r.width()-14*k)))
            t=QRectF(r.left(),r.top()+r.height()*.71,r.width(),r.height()*.22)
            p.setPen(Qt.black);p.drawText(t.translated(0,1),Qt.AlignCenter,text)
            p.setPen(Qt.white);p.drawText(t,Qt.AlignCenter,text)
        if b['toggle'] or b['id'] in self.e.busy:
            p.setPen(Qt.NoPen);p.setBrush(c if on else QColor('#808792') if b['id'] not in self.e.busy else QColor(LIME))
            p.drawEllipse(r.topRight()+QPointF(-32,32)*k,10*k,10*k)
        p.restore()
        p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor((LIME if fits(self.e.deck,b) else '#fe7777') if selected else b['color'] if on else '#41474d'),2 if selected or on else 1))
        p.drawPath(path)
        if selected:
            p.setPen(Qt.NoPen);p.setBrush(QColor(LIME));p.drawEllipse(r.bottomRight()-QPointF(3,3),5,5)

class Editor(QWidget):
    status=Signal(object,str,str)
    tapped=Signal(object,str,int)
    done=Signal(str,int,str)
    def __init__(self):
        super().__init__();self.setWindowTitle('OpenDeck');self.resize(1230,845);self.setMinimumSize(938,610)
        self.setWindowIcon(QIcon(str(HERE/'icon.svg')))
        self.deck=json.loads(CONFIG.read_text()) if CONFIG.exists() else defaults()
        if 'screen' not in self.deck and CONFIG.exists() and not CONFIG.with_suffix('.grid.bak').exists():
            shutil.copy2(CONFIG,CONFIG.with_suffix('.grid.bak'))
        migrate(self.deck)
        self.preview=False;self.rev=0;self.usb=None;self.busy=set();self.selected=None;self.loading=False
        self.status.connect(self.connection);self.done.connect(self.finished);self.tapped.connect(self.remote)
        main=QVBoxLayout(self);main.setContentsMargins(24,18,24,16);main.setSpacing(18)
        logo=QLabel();logo.setPixmap(self.windowIcon().pixmap(35,35))
        self.state=label('USB disconnected',12,DIM)
        self.connectBtn=btn('Connect USB','usb',self.connect_usb,True)
        self.install=btn('Install APK','smartphone',lambda:self.connect_usb(True))
        main.addLayout(row(logo,label('OpenDeck',23,weight=750),None,self.state,self.install,self.connectBtn))
        base=QHBoxLayout();base.setSpacing(18);main.addLayout(base,1)
        left,v=panel();base.addWidget(left,1)
        self.screenLabel=label('',12,DIM)
        self.mode=QCheckBox('  Grid');self.mode.setChecked(self.deck['grid'])
        self.magnet=QCheckBox('  Snap');self.magnet.setChecked(self.deck['snap'])
        self.mode.toggled.connect(lambda v:self.setting('grid',v))
        self.magnet.toggled.connect(lambda v:self.setting('snap',v))
        self.gap=spin(0,200);self.gap.setValue(self.deck['gap'])
        self.gap.valueChanged.connect(self.change_gap)
        self.gap.setToolTip('Spacing between snapped keys · 0 lets edges touch')
        self.magnet.setToolTip('Match edges, centers, spacing and sizes · Ctrl-drag to bypass')
        self.addKey=btn('Add key','plus',lambda:self.add(None),True)
        v.addLayout(row(label('Canvas',18,weight=650),self.screenLabel,None,self.mode,self.magnet,self.addKey))
        self.autoGap=QCheckBox('  Auto Gap')
        self.autoGap.setToolTip('Align to 6 columns and 3 rows · Gap sets the outer margin · Ctrl-drag to bypass')
        self.autoGap.toggled.connect(self.toggle_auto)
        self.sync_auto()
        v.addLayout(row(label('Gap'),self.gap,self.autoGap,None,btn('Place in order','layout-grid',self.arrange)))
        v.addSpacing(4);self.grid=Canvas(self);v.addWidget(self.grid,1);v.addSpacing(2)
        v.addLayout(row(btn('Home','house',self.grid.home),btn('Set home','map-pin',self.set_home),None,btn('','zoom-out',lambda:self.grid.adjust_zoom(.8)),btn('','zoom-in',lambda:self.grid.adjust_zoom(1.25))))
        right,panelBox=panel();right.setFixedWidth(340);base.addWidget(right)
        panelBox.addLayout(row(label('Key settings',18,weight=650)))
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        panelBox.addWidget(scroll);self.form=QWidget();scroll.setWidget(self.form)
        form=QVBoxLayout(self.form);form.setContentsMargins(0,4,7,0);form.setSpacing(9)
        self.fields={};self.values={};self.sliders={}
        def entry(k,placeholder):
            if k.startswith('cmd'):
                q=QPlainTextEdit();q.setPlaceholderText(placeholder)
                q.setAccessibleName('Shell commands' if k=='cmd' else 'Commands to switch back')
                q.setToolTip('One command per line · Use sleep 0.5 on its own line to pause')
                q.setFixedHeight(90);q.setTabChangesFocus(True)
                q.textChanged.connect(lambda:self.edit(k,q.toPlainText()))
                self.fields[k]=q
                return q
            q=QLineEdit();q.setPlaceholderText(placeholder);q.setMinimumWidth(55)
            q.setMaxLength(42)
            q.textEdited.connect(lambda t:self.edit(k,t));self.fields[k]=q
            return q
        def number(k,lo,hi):
            q=spin(lo,hi);q.setFixedWidth(88);q.setRange(lo,hi);q.valueChanged.connect(lambda val:self.adjust(k,val))
            self.values[k]=q;return q
        def slider(title,k,lo,hi):
            q=number(k,lo,hi);z=QSlider(Qt.Horizontal);z.setRange(lo,hi)
            z.valueChanged.connect(q.setValue);q.valueChanged.connect(z.setValue)
            self.sliders[k]=z;form.addLayout(row(label(title,12,DIM),z,q))
        form.addWidget(label('Glyph & label',12,DIM))
        self.ic=btn('',None,lambda:self.pick('icon'));self.ic.setFixedSize(44,37)
        form.addLayout(row(self.ic,entry('label','Key name')))
        self.fgBtn=btn('',None,lambda:self.custom_color('color'))
        self.bgBtn=btn('',None,lambda:self.custom_color('bg'))
        form.addLayout(row(self.fgBtn,self.bgBtn))
        self.visibleGlyph=QCheckBox('  Show glyph');self.visibleGlyph.toggled.connect(lambda v:self.edit('show',v))
        form.addWidget(self.visibleGlyph)
        slider('Glyph size','size',5,2000)
        form.addLayout(row(label('Shift X',12,DIM),number('gx',-5000,5000),None,label('Y',12,DIM),number('gy',-5000,5000)))
        form.addWidget(label('Key geometry',12,DIM))
        form.addLayout(row(label('Width',12,DIM),number('w',50,5000),None,label('Height',12,DIM),number('h',50,5000)))
        form.addLayout(row(label('X',12,DIM),number('x',-9999999,9999999),None,label('Y',12,DIM),number('y',-9999999,9999999)))
        slider('Corners','radius',0,MAX_RADIUS)
        self.removeImage=btn('Clear','x',lambda:self.edit_photo(''))
        form.addLayout(row(btn('Choose image','image',self.choose_image),self.removeImage))
        self.imgForm=QWidget();im=QVBoxLayout(self.imgForm);im.setContentsMargins(0,0,0,0)
        im.addLayout(row(label('Scale %',12,DIM),number('zoom',1,1000),None,btn('Reset',None,self.reset_photo)))
        im.addLayout(row(label('Shift X',12,DIM),number('px',-5000,5000),None,label('Y',12,DIM),number('py',-5000,5000)))
        form.addWidget(self.imgForm)
        form.addSpacing(4)
        form.addWidget(entry('cmd','e.g. playerctl play-pause'))
        self.toggle=QCheckBox('  Toggle on each press');self.toggle.toggled.connect(self.toggle_mode)
        form.addSpacing(5);form.addWidget(self.toggle)
        self.extra=QWidget();ev=QVBoxLayout(self.extra);ev.setContentsMargins(0,0,0,0);ev.setSpacing(8)
        preview=btn('Preview','eye',None);preview.setToolTip('Hold to preview the other state without running the command')
        preview.setStyleSheet('padding:3px 6px;font-size:11px')
        preview.pressed.connect(lambda:self.preview_key(True))
        preview.released.connect(lambda:self.preview_key(False))
        ev.addLayout(row(label('Active glyph & label',12,DIM),None,preview))
        self.alt=btn('',None,lambda:self.pick('alt'));self.alt.setFixedSize(44,37)
        ev.addLayout(row(self.alt,entry('altLabel','Keep label')))
        ev.addWidget(label('Commands to switch back',12,DIM));ev.addWidget(entry('cmd2','Repeat the same command'))
        form.addWidget(self.extra);form.addStretch()
        self.run=btn('Test key','play',self.test,True)
        panelBox.addWidget(self.run)
        self.info=label('Drag empty space to pan   ·   Drag the corner to resize   ·   Shift-drag an image',12,DIM);self.info.setWordWrap(True);self.info.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
        helpButton=btn('Setup','circle-help',self.help)
        main.addLayout(row(self.info,helpButton))
        self.past=[];self.future=[];self.previous=None;self.copied=None
        self.select(None);self.changed()
        self.grid.setFocus()
    def preview_key(self,value):
        self.preview=value;self.grid.update()
    def help(self):
        QMessageBox.information(self,'OpenDeck','Canvas shortcuts\nCtrl+C / X / V   Copy, cut, paste\nCtrl+D   Duplicate\nDel   Delete\nCtrl+Z   Undo\nCtrl+Y / Ctrl+Shift+Z   Redo\nHome   Return home\nEsc   Return to canvas or cancel drag\n\nEnable Android USB debugging and connect one phone with a data cable. Use Install APK to update, then Connect USB.\n\nThe frame shows the phone screen. Scrolling stops at the outermost keys. Zoom out to place keys beyond the frame. Drag empty space or right-drag anywhere to pan. Scroll vertically, Shift-scroll horizontally, Ctrl-scroll to zoom the editor. Swipe on Android to pan. Home returns to your start view.\n\nDrag keys by their center and resize from the dot. Double-click empty space to add. Shift-drag to move an image. Hold Ctrl while dragging a key to bypass snapping. Geometry uses 1,000 units per screen height.\n\nHold Preview to see the other toggle state. Test key runs the command as your user.')
    def sync_auto(self):
        enabled=self.deck.get('auto_gap',False)
        with QSignalBlocker(self.autoGap):self.autoGap.setChecked(enabled)
        self.mode.setToolTip('Keep the 6 × 3 grid visible' if enabled else 'Show the 50-unit grid')
        self.magnet.setToolTip('Snap to cells · Ctrl-drag to bypass' if enabled else 'Snap to edges, centers, sizes and visible grid points · Ctrl-drag to bypass')
    def toggle_auto(self,enabled):
        if enabled and not align_deck(self.deck,auto_gap=True):
            self.info.setText('Two keys need the same cell · Move one away and try again')
        elif not enabled:self.deck['auto_gap']=False
        self.sync_auto();self.select(self.selected);self.changed()
    def setting(self,k,v):
        self.deck[k]=v;self.changed()
    def arrange(self):
        if not self.deck['buttons']:return
        squares(self.deck);self.select(self.selected);self.changed();self.grid.home()
    def change_gap(self,value):
        if not respace(self.deck,value):
            with QSignalBlocker(self.gap):self.gap.setValue(self.deck['gap'])
            self.info.setText('Move nearby keys to make room for this gap')
            return
        self.select(self.selected);self.changed()
    def set_home(self):
        self.deck['home']=[round(self.grid.offset.x()),round(self.grid.offset.y())];self.changed()
    def snapshot(self):
        return dict(self.deck,buttons=[b.copy() for b in self.deck['buttons']])

    def record(self,group=None):
        now=time.monotonic()
        if self.previous is not None and self.deck!=self.previous:
            if not group or group!=self.group or now-self.lastEdit>.75:
                self.past.append((self.previous,self.previousSelection))
                self.past=self.past[-100:]
            elif self.past and self.past[-1][0]==self.deck:
                self.past.pop();group=None
            self.future.clear()
        self.group=group
        self.lastEdit=now
        self.previous=self.snapshot()
        self.previousSelection=self.selected['id'] if self.selected else None

    def restore_edit(self,redo=False):
        source,target=(self.future,self.past) if redo else (self.past,self.future)
        if not source:return
        target.append((self.snapshot(),self.selected['id'] if self.selected else None))
        state,selected=source.pop()
        state['screen']=self.deck['screen']
        active={b['id']:b['active'] for b in self.deck['buttons']}
        for b in state['buttons']:
            b['active']=b['toggle'] and active.get(b['id'],b['active'])
        self.deck=state;self.sync_auto()
        for widget,key in [(self.mode,'grid'),(self.magnet,'snap')]:
            with QSignalBlocker(widget):widget.setChecked(state[key])
        with QSignalBlocker(self.gap):self.gap.setValue(state['gap'])
        self.select(next((b for b in state['buttons'] if b['id']==selected),None))
        self.grid.pan(self.grid.offset)
        self.changed(runtime=True)
        self.info.setText('Redone' if redo else 'Undone')

    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape:
            self.grid.ghost=self.grid.action=None
            self.grid.unsetCursor();self.grid.setFocus();self.grid.update()
            return
        if self.grid.action or isinstance(self.focusWidget(),(QLineEdit,QPlainTextEdit,QAbstractSpinBox)):
            return super().keyPressEvent(event)
        if event.matches(QKeySequence.Undo):self.restore_edit()
        elif event.matches(QKeySequence.Redo) or event.keyCombination()==QKeySequence('Ctrl+Y')[0]:
            self.restore_edit(True)
        elif event.matches(QKeySequence.Copy) or event.matches(QKeySequence.Cut):
            if self.selected:
                self.copied=self.selected.copy()
                if event.matches(QKeySequence.Cut):self.remove()
                else:self.info.setText('Key copied · Ctrl+V to paste')
        elif event.matches(QKeySequence.Paste):
            if self.copied:self.add(None,self.copied)
        elif event.keyCombination()==QKeySequence('Ctrl+D')[0]:self.duplicate()
        elif event.key()==Qt.Key_Delete and not event.modifiers():self.remove()
        elif event.key()==Qt.Key_Home:self.grid.home()
        else:return super().keyPressEvent(event)
        self.grid.setFocus()

    def changed(self,group=None,runtime=False):
        if runtime:self.previous=self.snapshot()
        self.record(group)
        self.rev+=1;self.grid.update()
        if self.grid.clamp(self.grid.offset)!=self.grid.offset:self.grid.pan(self.grid.offset)
        try:save(self.deck)
        except OSError as e:self.info.setText(f'Save failed · {e}')
        self.sync()
    def sync(self):
        if self.usb:self.usb.send(layout(self.deck,self.rev,self.busy))
        self.screenLabel.setText(' × '.join(map(str,self.deck['screen'])))
        self.grid.update();self.run.setEnabled(bool(self.selected and self.selected['cmd'].strip() and self.selected['id'] not in self.busy))
    def select(self,b):
        if self.selected is not b and self.previous==self.deck:
            self.previousSelection=b['id'] if b else None
        self.preview=False;self.selected=b;self.form.setEnabled(b is not None)
        self.loading=True
        for k,f in self.fields.items():
            value=b[k] if b else ''
            if isinstance(f,QPlainTextEdit):
                if f.toPlainText()!=value:f.setPlainText(value)
            else:f.setText(value)
        self.toggle.setChecked(bool(b and b['toggle']));self.extra.setVisible(self.toggle.isChecked())
        if b:
            for k,q in self.values.items():q.setValue(b[k])
            self.visibleGlyph.setChecked(b['show'])
            self.imgForm.setVisible(bool(b['photo']));self.removeImage.setEnabled(bool(b['photo']))
            self.paint_icons()
            self.run.setText('Test key' if not b['active'] else 'Test switch back')
        self.loading=False;self.sync()
    def paint_icons(self):
        b=self.selected
        for q,k in [(self.ic,'icon'),(self.alt,'alt')]:
            q.setIcon(glyph(b[k],23,b['color']));q.setIconSize(QSize(21,21));q.setToolTip(glyph_title(b[k]))
        for q,k,title in [(self.fgBtn,'color','Glyph'),(self.bgBtn,'bg','Background')]:
            pix=QPixmap(17,17);pix.fill(QColor(b[k]));q.setIcon(QIcon(pix));q.setText(title);q.setToolTip(b[k])
    def edit(self,k,val):
        if self.selected and not self.loading:
            self.selected[k]=val;self.changed((self.selected['id'],k))
    def custom_color(self,k):
        c=QColorDialog.getColor(QColor(self.selected[k]),self)
        if c.isValid():self.edit(k,c.name());self.paint_icons()
    def choose_image(self):
        path,_=QFileDialog.getOpenFileName(self,'Choose an image','','Images (*.png *.jpg *.jpeg *.webp *.bmp *.svg)')
        if not path:return
        try:self.import_photo(path)
        except (ValueError,OSError) as exc:QMessageBox.warning(self,'Image error',str(exc))
    def import_photo(self,path):
        import hashlib
        reader=QImageReader(path);reader.setAutoTransform(True)
        size=reader.size()
        if size.isValid() and max(size.width(),size.height())>768:
            reader.setScaledSize(size.scaled(768,768,Qt.KeepAspectRatio))
        img=reader.read()
        if img.isNull():raise ValueError(reader.errorString())
        img=img.scaled(min(768,img.width()),min(768,img.height()),Qt.KeepAspectRatio,Qt.SmoothTransformation)
        buf=QBuffer();buf.open(QIODevice.WriteOnly)
        if not img.save(buf,'PNG'):raise ValueError('Could not encode the image')
        raw=bytes(buf.data());key=hashlib.sha256(raw).hexdigest()
        MEDIA.mkdir(parents=True,exist_ok=True,mode=0o700)
        (MEDIA/(key+'.png')).write_bytes(raw)
        self.edit_photo(key)
    def edit_photo(self,key):
        self.selected['photo']=key
        if key:self.selected['show']=False
        else:self.selected['show']=True
        self.reset_photo()
    def reset_photo(self):
        self.selected.update(zoom=100,px=0,py=0);self.select(self.selected);self.changed()
    def adjust(self,k,val):
        if self.loading or not self.selected:return
        if k in ('x','y','w','h') and not fits(self.deck,dict(self.selected,**{k:val})):
            self.info.setText('Keys can touch but cannot overlap');self.select(self.selected);return
        self.edit(k,val)
    def add(self,xy,source=None):
        d=self.deck;g=d['gap']
        size=default_side(d)
        used={ALIASES.get(key['icon'],key['icon']) for key in d['buttons']}
        icon=secrets.choice([name for name in PICKABLE if name not in used] or PICKABLE)
        b=style(button(0,0,'New key',icon=icon,w=size,h=size))
        if source:b=dict(source,id=b['id'],active=False)
        else:b.update(bg='#2f2d36',color='#ffffff')
        if xy is None:
            xy=(round(self.grid.offset.x()+self.grid.world_width()/2-b['w']/2),round(self.grid.offset.y()+500-b['h']/2))
        options=[xy]
        if d.get('auto_gap'):
            (ox,oy),(dx,dy),_=cells(d)
            options.extend((ox+round(i*dx),oy+round(j*dy)) for i in range(6) for j in range(3))
        for other in d['buttons']:
            options.extend([(other['x']+other['w']+g,other['y']),(other['x'],other['y']+other['h']+g),(other['x']-b['w']-g,other['y']),(other['x'],other['y']-b['h']-g)])
        options.append((max([t['x']+t['w'] for t in d['buttons']]+[xy[0]])+g,xy[1]))
        for x,y in sorted(options,key=lambda point:(point[0]-xy[0])**2+(point[1]-xy[1])**2):
            q=dock(d,dict(b,x=x,y=y))
            if fits(d,q):
                d['buttons'].append(q);self.select(q);self.changed()
                if not self.grid.frame().contains(self.grid.box(q).center()):
                    self.grid.pan(QPointF(q['x']+q['w']/2-self.grid.world_width()/2,q['y']+q['h']/2-500))
                self.grid.setFocus();return
    def pick(self,k):
        p=Picker(self,self.selected[k])
        if p.exec():self.edit(k,p.name);self.paint_icons()
    def toggle_mode(self,val):
        if self.loading:return
        self.selected.update(toggle=val,active=False);self.select(self.selected);self.changed()
    def duplicate(self):
        if self.selected:self.add(None,self.selected)
    def remove(self):
        b=self.selected
        if not b:return
        self.deck['buttons'].remove(b);self.select(next(iter(self.deck['buttons']),None));self.changed()
    def connect_usb(self,install=False):
        if self.usb:
            self.usb.stop.set();self.connectBtn.setEnabled(False);self.state.setText('Disconnecting…');return
        usb=Usb(lambda kind,msg:self.status.emit(usb,kind,msg),lambda i,r:self.tapped.emit(usb,i,r))
        self.usb=usb;self.install.setEnabled(False);self.connectBtn.setText('Cancel')
        self.worker=threading.Thread(target=usb.run,args=(install,),daemon=True);self.worker.start()
    def connection(self,usb,kind,msg):
        if usb is not self.usb:return
        if kind=='screen':
            shape=list(map(int,msg.split()))
            if self.deck['screen']!=shape:
                if self.deck.get('auto_gap'):
                    if not align_deck(self.deck,screen=shape):self.deck['auto_gap']=False
                    self.sync_auto();self.select(self.selected)
                self.deck['screen']=shape;self.changed(runtime=True)
            self.grid.pan(self.grid.offset);return
        if kind=='pan':
            self.grid.pan(QPointF(*map(int,msg.split())),False);return
        self.info.setText(msg)
        if kind=='on':
            self.state.setText('●  '+msg[:24]);self.state.setStyleSheet('color:#c3f676')
            self.connectBtn.setText('Disconnect');self.info.setText('Deck synced over USB');self.sync()
        elif kind=='working':self.state.setText('Connecting…')
        else:
            self.usb=None;self.install.setEnabled(True);self.connectBtn.setEnabled(True)
            self.connectBtn.setText('Connect USB');self.state.setText('USB disconnected');self.state.setStyleSheet('color:#969ba6')
    def remote(self,usb,i,rev):
        if self.usb is usb and usb.ready and not usb.stop.is_set() and self.rev==rev:
            self.trigger(next((b for b in self.deck['buttons'] if b['id']==i),None))
    def test(self):self.trigger(self.selected)
    def trigger(self,b):
        if not b or b['id'] in self.busy or not b['cmd'].strip():return
        i=b['id'];cmd=command(b);self.busy.add(i);self.sync();self.info.setText('Running '+b['label']+'…')
        threading.Thread(target=lambda:self.done.emit(i,execute(cmd),cmd),daemon=True).start()
    def finished(self,i,code,cmd):
        self.busy.discard(i)
        b=next((b for b in self.deck['buttons'] if b['id']==i),None)
        if b:
            self.info.setText(b['label']+((' · launched' if len(cmd.strip().splitlines())>1 else ' · done') if code==0 else f' · command failed (exit {code})'))
            if not code and b['toggle'] and command(b)==cmd:
                b['active']=not b['active'];self.changed(runtime=True)
                if b is self.selected:self.run.setText('Test switch back' if b['active'] else 'Test key')
        self.sync()
    def setup_tray(self):
        self.tray=QSystemTrayIcon(self.windowIcon(),self)
        self.tray.setToolTip('OpenDeck')
        self.trayMenu=QMenu(self)
        self.trayMenu.setStyleSheet('QMenu{background:#1b1e22;padding:5px;border:1px solid #393d42} QMenu::item{padding:7px 22px} QMenu::item:selected{background:#343941}')
        self.trayMenu.addAction('Show OpenDeck',self.restore)
        self.trayMenu.addAction('Hide window',self.hide)
        self.trayMenu.addSeparator()
        self.trayMenu.addAction('Quit OpenDeck',QApplication.instance().quit)
        self.tray.setContextMenu(self.trayMenu)
        self.tray.activated.connect(self.tray_click)
        self.tray.show()
        QApplication.instance().aboutToQuit.connect(self.shutdown)
    def tray_click(self,reason):
        if reason in (QSystemTrayIcon.Trigger,QSystemTrayIcon.DoubleClick):
            self.restore()
    def restore(self):
        self.select(None)
        if self.isMinimized():self.showNormal()
        else:self.show()
        self.raise_();self.activateWindow()
    def closeEvent(self,e):
        if getattr(self,'tray',None) and self.tray.isVisible() and QSystemTrayIcon.isSystemTrayAvailable():
            e.ignore()
            self.hide()
            return
        e.accept()
        QApplication.instance().quit()
    def shutdown(self):
        if self.usb:
            self.usb.stop.set()
            self.worker.join(timeout=1.5)
        self.tray.hide()

def start():
    global FONT,LUCIDE,SYMBOLS
    app=QApplication.instance() or QApplication(sys.argv)
    LUCIDE=QRawFont(str(HERE/'assets/lucide.ttf'),128)
    SYMBOLS=QRawFont(str(HERE/'assets/symbols.ttf'),128)
    if not LUCIDE.isValid() or not SYMBOLS.isValid():raise RuntimeError('Missing icon font')
    FONT=QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(HERE/'assets/lucide.ttf')))[0]
    app.setStyle('Fusion');app.setStyleSheet(STYLE)
    return app
if __name__=='__main__':
    from PySide6.QtNetwork import QLocalServer,QLocalSocket
    app=start()
    app.setApplicationName('OpenDeck')
    # Linux process monitors read comm independently of the Qt window title.
    if sys.platform.startswith('linux'):
        try:
            Path('/proc/self/comm').write_text('OpenDeck')
        except OSError:
            pass  # The editor can still run without writable procfs.
    app.setDesktopFileName('opendeck')
    app.setQuitOnLastWindowClosed(False)
    runtime=Path(QStandardPaths.writableLocation(QStandardPaths.RuntimeLocation))
    lock=QLockFile(str(runtime/'opendeck.lock'))
    address=str(runtime/'opendeck-show')
    if not lock.tryLock(0):
        client=QLocalSocket()
        client.connectToServer(address)
        if not client.waitForConnected(900):
            QMessageBox.information(None,'OpenDeck','OpenDeck is already running.')
        sys.exit(0)
    w=Editor()
    server=QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    QLocalServer.removeServer(address)
    def activate():
        while server.hasPendingConnections():
            conn=server.nextPendingConnection()
            conn.disconnectFromServer()
            conn.deleteLater()
        w.restore()
    server.newConnection.connect(activate)
    server.listen(address)
    w.setup_tray()
    w.show()
    if '--connect' in sys.argv:QTimer.singleShot(200,w.connect_usb)
    app.aboutToQuit.connect(server.close)
    sys.exit(app.exec())
