"""Offscreen editor and USB protocol checks. No Android device required."""
import tempfile, os, time, socket, threading, json
from pathlib import Path
tmp=tempfile.TemporaryDirectory()
os.environ.update(QT_QPA_PLATFORM='offscreen',XDG_CONFIG_HOME=tmp.name)
import opendeck as od
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
def wait_for(predicate):
    for _ in range(250):
        app.processEvents()
        if predicate():return
        time.sleep(.01)
    raise AssertionError('timeout')
def sample():
    return od.migrate(dict(square_default=True,cols=5,rows=3,
                           buttons=[od.button(i%5,i//5) for i in range(12)]))
app=od.start()
empty=od.Editor()
assert empty.deck['buttons']==[] and od.layout(empty.deck,0,set())['buttons']==[]
empty.show();app.processEvents()
QTest.mouseClick(empty.grid,Qt.LeftButton)
assert not empty.deck['buttons']
QTest.mouseDClick(empty.grid,Qt.LeftButton)
assert len(empty.deck['buttons'])==1
QTest.mouseDClick(empty.grid,Qt.LeftButton,pos=empty.grid.box(empty.selected).center().toPoint())
assert len(empty.deck['buttons'])==1
empty.remove();empty.hide()
empty.addKey.click()
assert len(empty.deck['buttons'])==1 and not empty.selected['cmd']
assert (empty.selected['bg'],empty.selected['color'])==('#2f2d36','#ffffff')
status=empty.info.text()
empty.remove()
assert empty.info.text()==status
assert not od.Editor().deck['buttons']
od.save(sample())
w=od.Editor()
w.show()
app.processEvents()
assert len(w.deck['buttons'])==12
assert w.selected is None and not w.form.isEnabled()
w.select(w.deck['buttons'][0])
QTest.mouseClick(w.grid,Qt.LeftButton,pos=od.QPoint(3,3))
assert w.selected is None and not w.run.isEnabled()
w.select(w.deck['buttons'][0])
w.hide();w.restore();app.processEvents()
assert w.selected is None
assert sorted({k["y"] for k in w.deck["buttons"]})==[20,346,672]
assert all(k["w"]==k["h"] for k in w.deck["buttons"])
w.gap.setValue(0)
a,b=w.deck["buttons"][:2]
assert b["x"]==a["x"]+a["w"]
w.gap.setValue(20)
assert b["x"]==a["x"]+a["w"]+20
assert od.dock(w.deck,dict(a,w=301,h=310),resize=True)==a
assert all(od.fits(w.deck,b) for b in w.deck['buttons'])
assert w.deck['screen']==[2340,1080]
assert od.dock(w.deck,od.style(od.button(a["x"]-298,22,w=280,h=220)))['x']==a["x"]-300
w.grid.pan(od.QPointF(80000,40000))
assert w.grid.offset==od.QPointF(0,0)
w.add((-600,-500))
assert w.selected['w']==w.selected['h']==306
for gap in (0,20,43,200):
    side=od.default_side(dict(gap=gap))
    assert 998<=3*side+4*gap<=1000
w.grid.pan(od.QPointF(-100000,-100000))
assert w.grid.offset==od.QPointF(-620,-520)
w.grid.glide(od.QPointF(-50,-45))
QTest.qWait(70)
assert -620<w.grid.offset.x()<-50
QTest.qWait(250)
assert w.grid.offset==w.grid.clamp(od.QPointF(-50,-45))
b=w.selected
w.values['w'].setValue(340)
assert b['w']==340 and b['x']==-600
w.values['h'].setValue(360)
assert b['h']==360
w.edit('color','#ff5566');w.edit('bg','#111122')
w.values['size'].setValue(195)
w.import_photo(str(od.HERE/'icon.svg'))
assert not b['show'] and len(b['photo'])==64
w.values['zoom'].setValue(115)
w.values['py'].setValue(34)
w.grid.grab()
w.grid.home()
w.grid.pan(od.QPointF(-123,-100))
w.set_home()
assert w.deck["home"]==[round(w.grid.offset.x()),-100]
w.edit('label','Testing')
w.toggle.setChecked(True)
w.edit('alt','bell')
w.edit('altLabel','Enabled')
file=Path(tmp.name)/'result'
w.edit('cmd',f"printf first > '{file}'")
w.edit('cmd2',f"printf second > '{file}'")
w.preview_key(True)
assert not file.exists() and not b['active']
w.preview_key(False)
a,c=socket.socketpair()
usb=od.Usb(lambda kind,msg:w.status.emit(usb,kind,msg),lambda i,r:w.tapped.emit(usb,i,r))
w.usb=usb
w.sync()
thread=threading.Thread(target=usb.serve,args=(a,'Mock'),daemon=True)
thread.start()
c.settimeout(2)
c.sendall((usb.session+'\n').encode())
reader=c.makefile('rb')
photo=json.loads(reader.readline())
assert photo['type']=='photo' and photo['name']==b['photo']
wire=reader.readline()
key=json.loads(wire)['buttons'][-1]
assert (key['size'],key['color'],key['bg'],key['py'],key['zoom'])==(195,'#ff5566','#111122',34,115)
c.sendall(b'{"width":2200,"height":1080}\n')
wait_for(lambda:w.deck['screen']==[2200,1080])
wire=reader.readline()
assert json.loads(reader.readline())['type']=='pan'
c.sendall(b'{"x":-162,"y":456}\n')
wait_for(lambda:w.grid.offset==w.grid.clamp(od.QPointF(-162,456)))
assert b'printf' not in wire and b'cmd' not in wire
rev=json.loads(wire)['rev']
def tap(i,r,**extra):c.sendall((json.dumps(dict(id=i,rev=r,**extra))+'\n').encode())
tap(b['id'],rev,cmd='false')
tap('invalid',rev)
time.sleep(.12);app.processEvents()
tap(b['id'],rev-1)
time.sleep(.12);app.processEvents()
assert not file.exists()
tap(b['id'],rev)
wait_for(lambda:b['active'])
assert file.read_text()=='first'
while True:
    state=json.loads(reader.readline())
    if state['buttons'][-1]['active']:break
assert state['buttons'][-1]['label']=='Enabled'
assert state['buttons'][-1]['glyph']==chr(od.ICONS['bell'])
time.sleep(.1);app.processEvents()
tap(b['id'],state['rev'])
wait_for(lambda:not b['active'])
assert file.read_text()=='second'
w.edit('cmd','false');w.test();wait_for(lambda:not w.busy)
assert not b['active']
usb.stop.set()
thread.join(1);w.usb=None;a.close();reader.close();c.close()
assert od.Editor().deck==w.deck
print('PASS: migration, snapping, image, frame, pan, resize, persistence, no command leakage, ID and revision checks, USB simulation, both toggle commands and failure handling')
def shortcut(keys):
    QTest.keySequence(w.focusWidget(),od.QKeySequence(keys))
    app.processEvents()
w.activateWindow();w.grid.setFocus();app.processEvents()
n=len(w.deck['buttons'])
shortcut('Ctrl+C');shortcut('Ctrl+V')
assert len(w.deck['buttons'])==n+1 and w.selected['id']!=b['id']
shortcut('Del');assert len(w.deck['buttons'])==n
shortcut('Ctrl+Z');assert len(w.deck['buttons'])==n+1
shortcut('Ctrl+Y');assert len(w.deck['buttons'])==n
shortcut('Ctrl+D');shortcut('Ctrl+X');assert len(w.deck['buttons'])==n
shortcut('Ctrl+N');assert len(w.deck['buttons'])==n
w.addKey.click();assert len(w.deck['buttons'])==n+1
f=w.fields['label'];f.setFocus();f.selectAll();shortcut('Del')
assert len(w.deck['buttons'])==n+1 and not f.text()
shortcut('Ctrl+Z');assert f.text()=='New key'
shortcut('Esc');shortcut('Ctrl+Z');assert len(w.deck['buttons'])==n
shortcut('Ctrl+Shift+Z');assert len(w.deck['buttons'])==n+1
print('PASS: canvas shortcuts and text editing')
deck=dict(home=[10,-30],screen=[2000,1000],buttons=[],snap=True,grid=False,gap=20)
key=od.button(10,-30,w=300,h=300)
first=od.dock(deck,key)
assert (first['x'],first['y'])==(30,-10)
last=od.dock(deck,dict(key,x=1710,y=670,id='last'))
assert (last['x'],last['y'])==(1690,650)
deck['buttons']=[first,last]
assert od.respace(deck,32)
assert (first['x'],first['y'],last['x'],last['y'])==(42,2,1678,638)
print('PASS: frame gaps')
for k in ('cmd','cmd2'):
    f=w.fields[k];f.setFocus()
    slow=Path(tmp.name)/(k+'slow')
    fast=Path(tmp.name)/(k+'fast')
    f.setPlainText(f"sleep 0.6 && touch {slow}")
    f.moveCursor(od.QTextCursor.End)
    QTest.keyClick(f,Qt.Key_Return)
    f.insertPlainText(f"touch {fast}")
    assert w.selected[k]==f.toPlainText() and od.execute(w.selected[k])==0
    wait_for(fast.exists)
    assert not slow.exists()
    wait_for(slow.exists)
    assert od.Editor().deck==w.deck
used={b['icon'] for b in w.deck['buttons']}
w.addKey.click()
assert w.selected['icon'] in od.ICONS and w.selected['icon'] not in used
icon=w.selected['icon']
w.duplicate()
assert w.selected['icon']==icon
for widget in (od.QLineEdit,od.QListWidget,od.QPushButton):
    picker=od.Picker(w,icon)
    picker.show();picker.activateWindow();app.processEvents()
    field=picker.findChild(widget);field.setFocus()
    if widget==od.QPushButton:field.click()
    else:QTest.keyClick(field,Qt.Key_Escape)
    assert not picker.isVisible() and picker.name==icon and not picker.result()
print('PASS: independent launches, random glyph, dialog cancel')
slow=Path(tmp.name)/'last'
fast=Path(tmp.name)/'middle'
start=time.monotonic()
assert od.execute(f"sleep 1 && touch {slow}\nsleep 0.25\ntouch {fast}")==0
wait_for(fast.exists)
assert time.monotonic()-start>=.25 and not slow.exists()
wait_for(slow.exists)
print('PASS: standalone sleep delays only subsequent launches')
a=od.Editor()
a.deck=sample()
a.deck.update(screen=[2264,1080],auto_gap=True)
od.squares(a.deck);a.sync_auto();a.select(a.deck['buttons'][0]);a.changed()
assert od.cells(a.deck)==((20,20),(350,327),306)
for x in [20,370,720,1070,1420,1770]:
    for delta in [-40,40]:
        q=od.dock(a.deck,dict(a.selected,x=x+delta,y=672))
        assert (q['x'],q['y'])==(x,674)
a.grid.action='move';a.grid.grab();a.grid.action=None
a.gap.setValue(30)
assert a.deck['gap']==30 and a.selected['x']==30
a.restore_edit();assert a.selected['x']==20
a.autoGap.click();assert not a.deck['auto_gap']
a.autoGap.click();assert a.deck['auto_gap']
print('PASS: auto gap, drag from both sides, margin and undo')
assert a.mode.isEnabled() and a.magnet.isEnabled()
a.mode.click()
assert a.deck['grid']
a.grid.grab()
probe=dict(a.selected,x=43,y=37)
a.magnet.click()
assert not a.deck['snap'] and od.dock(a.deck,probe)==probe
assert od.dock(a.deck,probe,resize=True)==probe
a.magnet.click()
assert od.dock(a.deck,probe)['x']==20
a.selected['x']=41;a.changed()
next(b for b in a.findChildren(od.QPushButton) if b.text()=='Place in order').click()
assert a.selected['x']==20
a.restore_edit();assert a.selected['x']==41
a.autoGap.click()
a.magnet.click()
assert od.dock(a.deck,probe)==probe
print('PASS: grid, snap, immediate arrangement and undo')
assert a.values['radius'].maximum()==a.sliders['radius'].maximum()==153
a.values['radius'].setValue(200)
assert a.selected['radius']==153
assert od.migrate(dict(screen=[2264,1080],buttons=[dict(radius=500)]))['buttons'][0]['radius']==153
for term in ('Discord','nf_fa_discord','nf-fa-discord','serpantinum discord'):
    assert 'nf-fa-discord' in od.matching_icons(term)
for term in ('github','gitlab','circle-euro-sign','chrome'):
    assert od.ALIASES.get(term,term) in od.matching_icons(term)
picker=od.Picker(w,'github')
search=picker.findChild(od.QLineEdit)
listing=picker.findChild(od.QListWidget)
search.setText('nf_md_discord')
assert listing.item(0).data(Qt.UserRole)=='nf-md-discord'
search.setText('github')
assert listing.item(0).data(Qt.UserRole)=='github'
for name,cp in od.ICONS.items():
    font=od.SYMBOLS if name in od.SERPANTINUM else od.LUCIDE
    idx=font.glyphIndexesForString(chr(cp))[0]
    assert idx and not font.pathForGlyph(idx).isEmpty(),name
key=dict(a.selected,icon='github',alt='nf-md-discord',active=False,toggle=True)
single=dict(a.deck,buttons=[key])
assert not od.layout(single,1,set())['buttons'][0]['nerd']
key['active']=True
wire=od.layout(single,2,set())['buttons'][0]
assert wire['nerd'] and ord(wire['glyph'])==od.ICONS['nf-md-discord']
print('PASS: icon outlines, search and toggle fonts')
assert not set(od.ALIASES).intersection(od.PICKABLE)
assert set(od.ALIASES.values()) <= set(od.PICKABLE)
logos=od.matching_icons('github')
assert {'nf-fa-github','nf-md-github','nf-oct-mark-github','nf-seti-github','nf-dev-github-badge','nf-cod-github-inverted'} <= set(logos)
assert od.matching_icons('nf_oct_mark_github')==['nf-oct-mark-github']
assert all('nf-md-battery-'+str(i) in od.PICKABLE for i in [10,20,30,40])
print('PASS: icon aliases and distinct variants')
