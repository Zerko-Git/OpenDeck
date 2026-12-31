"""OpenDeck. Commands and editable configuration live only on this computer."""
import shlex
import base64, re, json, os, subprocess, socket, time, tempfile, secrets, threading, shutil
from pathlib import Path

HERE=Path(__file__).resolve().parent
ICONS=json.loads((HERE/'assets/codepoints.json').read_text())
SERPANTINUM=json.loads((HERE/'assets/serpantinum.json').read_text())
ICONS.update(SERPANTINUM)
MAX_RADIUS=153
COLORS=['#C3F676','#74DCCD','#7DBBFF','#B5A0FF','#F59EC3','#FFAC74','#F6D673','#E1E5EA']
CONFIG=Path(os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')/'opendeck'/'deck.json'
MEDIA=CONFIG.parent/'images'

def button(x,y,label='',icon='zap',cmd='',color=0,w=1,h=1,alt='',cmd2=''):
    return dict(id=secrets.token_hex(8),x=x,y=y,w=w,h=h,label=label,icon=icon,cmd=cmd,
                color=COLORS[color],toggle=bool(alt),alt=alt or 'check',altLabel='',cmd2=cmd2,active=False)

def defaults():
    return dict(screen=[2340,1080],grid=False,snap=True,auto_gap=True,
                home=[0,0],version=2,gap=20,buttons=[])

def save(deck,path=CONFIG):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
        json.dump(deck,f,ensure_ascii=False,indent=2)
    os.replace(f.name,path)
def migrate(d):
    for b in d['buttons']:
        if 'radius' in b:b['radius']=min(MAX_RADIUS,b['radius'])
    d.setdefault('gap',20)
    if 'screen' in d:return d
    cols,rows=d.pop('cols'),d.pop('rows')
    d.update(screen=[2340,1080],grid=False,snap=True,home=[0,0],version=2)
    dx,dy=round(2100/cols),round(980/rows)
    for b in d['buttons']:
        b.update(x=20+b['x']*dx,y=20+b['y']*dy,w=b['w']*dx-20,h=b['h']*dy-20)
        style(b)
    if d.pop('square_default',False):
        squares(d)
        for b in d['buttons']:style(b)
    return d

def style(b):
    rgb=bytes.fromhex(b['color'][1:])
    b.update(bg='#'+bytes(int(30+.095*c) for c in rgb).hex(),size=round(min(b['w'],b['h'])*.34),
             gx=0,gy=-26,photo='',zoom=100,px=0,py=0,show=True,radius=32)
    return b

def fits(d,b):
    return not any(t['id']!=b['id'] and b['x']<t['x']+t['w'] and t['x']<b['x']+b['w'] and b['y']<t['y']+t['h'] and t['y']<b['y']+b['h'] for t in d['buttons'])

def cells(d):
    width=round(1000*d['screen'][0]/d['screen'][1])
    g=min(d['gap'],max(0,(width-300)//7))
    side=max(50,min((width-7*g)//6,(1000-4*g)//3))
    return (d['home'][0]+g,d['home'][1]+g),((width-2*g-side)/5,(1000-2*g-side)/2),side

def align_cells(d,b,previous=None,resize=False):
    origin,pitch,side=cells(d)
    old,step,size=cells(previous or d)
    q=b.copy()
    for i,(k,s) in enumerate([('x','w'),('y','h')]):
        index=round((b[k]-old[i])/step[i])
        span=max(0,round((b[s]-size)/step[i]))
        if resize:
            q[s]=min(5000,max(50,origin[i]+round((index+span)*pitch[i])+side-b[k]))
        else:
            q[k]=origin[i]+round(index*pitch[i])
            if previous is not None or abs(b[s]-size-round(span*step[i]))<=1:
                q[s]=side+round((index+span)*pitch[i])-round(index*pitch[i])
    return q

def align_deck(d,**changes):
    updated=dict(d,**changes)
    proposed=[align_cells(updated,b,d) for b in d['buttons']]
    if not all(fits(dict(buttons=proposed),b) for b in proposed):return False
    for b,new in zip(d['buttons'],proposed):b.update(new)
    d.update(changes)
    return True

def default_side(d):
    if d.get('auto_gap'):return cells(d)[2]
    return (1000-4*d['gap'])//3

def squares(d):
    keys=d['buttons']
    if not keys:return
    if d.get('auto_gap'):
        (x,y),(dx,dy),size=cells(d)
        for i,b in enumerate(keys):
            b.update(x=x+round(i%6*dx),y=y+round(i//6*dy),w=size,h=size)
        return
    g=d['gap']
    width=round(1000*d['screen'][0]/d['screen'][1])
    def side(cols):
        rows=(len(keys)+cols-1)//cols
        return min((width-g)//cols,(1000-g)//rows)-g
    cols=max(range(1,len(keys)+1),key=lambda c:min(default_side(d),side(c)))
    size=max(50,min(default_side(d),side(cols)))
    pitch=size+g
    x,y=d['home']
    x+=max(g,(width-cols*pitch+g)//2)
    y+=g
    for i,b in enumerate(keys):
        b.update(x=x+i%cols*pitch,y=y+i//cols*pitch,w=size,h=size)

def respace(d,gap):
    if d.get('auto_gap'):return align_deck(d,gap=gap)
    # Shift connected rows and columns without moving unrelated groups
    old=d['gap']
    keys=[b.copy() for b in d['buttons']]
    for k,s,j,t in [('x','w','y','h'),('y','h','x','w')]:
        origin=d['home'][0 if k=='x' else 1]
        span=round(1000*d['screen'][0]/d['screen'][1]) if k=='x' else 1000
        offsets={}
        for b in sorted(keys,key=lambda a:a[k]):
            neighbors=[a for a in keys if a[k]+a[s]+old==b[k]
                       and a[j]<b[j]+b[t] and b[j]<a[j]+a[t]]
            shift=0
            if b[k]==origin+old:shift=gap-old
            elif b[k]+b[s]==origin+span-old:shift=old-gap
            offsets[b['id']]=max((offsets[a['id']]+gap-old for a in neighbors),default=shift)
        for b in keys:b[k]+=offsets[b['id']]
    if not all(fits(dict(buttons=keys),b) for b in keys):return False
    for b,new in zip(d['buttons'],keys):b.update(new)
    d['gap']=gap
    return True

def dock(d,b,threshold=20,resize=False):
    if not d['snap']:return b
    if d.get('auto_gap'):return align_cells(d,b,resize=resize)
    gap=d.get('gap',20)
    width=round(1000*d['screen'][0]/d['screen'][1])
    def axis(k,s,origin,span):
        value=b[s if resize else k]
        targets=set()
        if d['snap']:
            def align(start,length):
                if resize:
                    targets.update((length,start+length-b[k],2*(start-b[k])+length))
                else:
                    targets.update((start,start+length-b[s],start+round((length-b[s])/2)))
            align(origin+gap,span-2*gap)
            for n in d['buttons']:
                if n['id']==b['id']:continue
                align(n[k],n[s])
                if resize:targets.add(n[k]-gap-b[k])
                else:targets.update((n[k]-gap-b[s],n[k]+n[s]+gap))
        choices=sorted((a for a in targets if abs(a-value)<=threshold),key=lambda a:(abs(a-value),a))
        if resize and d['snap'] and abs(b['w']-b['h'])<=threshold:
            choices.append(round((b['w']+b['h'])/2))
        if d['grid']:choices.append(round(value/50)*50)
        choices.append(value)
        return list(dict.fromkeys(a for a in choices if not resize or 50<=a<=5000))
    xs=axis('x','w',d['home'][0],width)
    ys=axis('y','h',d['home'][1],1000)
    for _,x,y in sorted((i+j,x,y) for i,x in enumerate(xs) for j,y in enumerate(ys)):
        q=dict(b,w=x,h=y) if resize else dict(b,x=x,y=y)
        if fits(d,q):return q
    return b

def layout(d,rev,busy):
    public=[]
    for b in d['buttons']:
        active=b['toggle'] and b['active']
        q={k:b[k] for k in ('id','x','y','w','h','color','bg','gx','gy','size','radius','show','photo','zoom','px','py','toggle')}
        q.update(active=active,label=(b['altLabel'] if active else '') or b['label'],
          glyph=chr(ICONS.get(b['alt' if active else 'icon'],ICONS['zap'])),
          nerd=b['alt' if active else 'icon'] in SERPANTINUM,
          enabled=bool(b['cmd'].strip()) and b['id'] not in busy)
        public.append(q)
    return dict(type='layout',rev=rev,home=d['home'],buttons=public)
def command(b):
    return b['cmd2'] if b['toggle'] and b['active'] and b['cmd2'].strip() else b['cmd']
def fullscreen_image(line):
    try:
        args=shlex.split(line)
    except ValueError:
        return None
    if len(args)!=3 or Path(args[0]).name!='viewnior' or args[1]!='--fullscreen':
        return None
    return Path(args[2]).name

def show_viewnior(pid,image):
    # Infinite Space can leave the viewer off camera after it maps.
    deadline=time.monotonic()+3
    while time.monotonic()<deadline:
        time.sleep(.12)
        try:
            windows=json.loads(subprocess.check_output(['hyprctl','-j','clients'],timeout=1,stderr=subprocess.DEVNULL))
            window=next((w for w in windows if w['class']=='viewnior' and w['mapped']
                         and w['title'].startswith(image+' - ') and w['pid']==pid),None)
            if not window:continue
            if window['fullscreen']==2 and window['focusHistoryID']==0:return
            lua=f"""for _,w in ipairs(hl.get_windows()) do
                if w.class=="viewnior" and w.pid=={int(pid)} then
                    hl.dispatch(hl.dsp.focus({{window=w}}))
                    hl.dispatch(hl.dsp.window.fullscreen({{window=w,mode="fullscreen",action="set"}}))
                end
            end"""
            subprocess.run(['hyprctl','eval',lua],timeout=1,stdout=subprocess.DEVNULL)
            return
        except (OSError,ValueError,KeyError,subprocess.SubprocessError):return

def execute(cmd):
    env=os.environ.copy()
    env['PATH']=str(Path.home()/'.local/bin')+':'+env.get('PATH','')
    shell=env.get('SHELL') or '/bin/sh'
    try:
        lines=[line for line in cmd.splitlines() if line.strip()]
        for line in lines:
            image=fullscreen_image(line) if env.get('HYPRLAND_INSTANCE_SIGNATURE') else None
            p=subprocess.Popen([shell,'-c',('exec ' if image else '')+line],cwd=Path.home(),env=env,stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
            if image:threading.Thread(target=show_viewnior,args=(p.pid,image),daemon=True).start()
            if len(lines)==1:return p.wait()
            # A standalone sleep is a barrier for subsequent launches.
            if re.fullmatch(r'\s*(?:/(?:usr/)?bin/)?sleep(?:\s+(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)[smhd]?)+\s*(?:#.*)?',line):
                status=p.wait()
                if status:return status
                continue
            threading.Thread(target=p.wait,daemon=True).start()
        return 0
    except OSError:return 127

PACKAGE='io.opendeck.usb'
class Usb:
    def __init__(self,status,receive):
        self.status=status
        self.receive=receive
        self.stop=threading.Event()
        self.lock=threading.Lock()
        self.pending=None;self.view=None
        self.session=secrets.token_hex(24)
        self.ready=False
    def adb(self,*args,timeout=10):
        if not shutil.which('adb'):raise RuntimeError('Install android-tools (adb) first')
        p=subprocess.run(['adb','-d',*args],capture_output=True,text=True,timeout=timeout)
        out=(p.stdout+' '+p.stderr).strip()
        if 'unauthorized' in out:raise RuntimeError('Unlock Android and allow USB debugging')
        if 'no devices' in out or 'no device' in out:raise RuntimeError('No USB phone · check cable and USB debugging')
        if p.returncode or 'Error:' in out or 'Failure [' in out:raise RuntimeError(out[-220:])
        return p.stdout.strip()
    def send(self,data):
        with self.lock:self.pending=data
    def pan(self,x,y):
        with self.lock:self.view=dict(type='pan',x=x,y=y)
    def run(self,install=False):
        port=None
        reason='Disconnected'
        try:
            self.status('working','Checking USB…')
            model=self.adb('shell','getprop','ro.product.model') or 'Android'
            if install:
                self.status('working','Confirm installation on Android…')
                self.adb('install','-r',str(HERE/'OpenDeck.apk'),timeout=120)
            if self.stop.is_set():return
            if 'package:' not in self.adb('shell','pm','path',PACKAGE):
                raise RuntimeError('OpenDeck missing · use Install APK')
            if 'versionCode=1 ' in self.adb('shell','dumpsys','package',PACKAGE):
                raise RuntimeError('Update OpenDeck on Android using Install APK')
            self.status('working','Opening OpenDeck on Android…')
            port=int(self.adb('forward','tcp:0','localabstract:opendeck.'+self.session[:16]))
            self.adb('shell','am','start','-n',PACKAGE+'/.MainActivity','--es','session',self.session)
            deadline=time.monotonic()+14
            while not self.stop.is_set():
                try:
                    with socket.create_connection(('127.0.0.1',port),timeout=1) as link:
                        if not self.serve(link,model):continue
                        break
                except (OSError,ValueError):
                    if self.ready or time.monotonic()>deadline:raise RuntimeError('USB link lost · reconnect the phone')
                    self.stop.wait(.2)
        except (RuntimeError,ValueError,OSError,subprocess.TimeoutExpired) as e:
            reason=str(e)
        finally:
            self.ready=False
            if port:
                try:self.adb('forward','--remove','tcp:'+str(port),timeout=3)
                except Exception:pass
            self.status('off','Disconnected' if self.stop.is_set() else reason)
    def serve(self,link,model):
        link.settimeout(1.5)
        data=b''
        while b'\n' not in data:
            part=link.recv(128)
            if not part or len(data)>128:raise ValueError()
            data+=part
        line,data=data.split(b'\n',1)
        if not secrets.compare_digest(line,self.session.encode()):raise ValueError()
        self.ready=True
        self.status('on',model)
        link.settimeout(.035)
        sent=set()
        last=0
        while not self.stop.is_set():
            with self.lock:
                pending,self.pending=self.pending,None
                view,self.view=self.view,None
            if pending or view:
                link.settimeout(4)
                if pending:
                    for b in pending['buttons']:
                        photo=b['photo']
                        if not photo or photo in sent or not re.fullmatch('[a-f0-9]{64}',photo):continue
                        path=MEDIA/(photo+'.png')
                        if path.is_file():
                            blob=base64.b64encode(path.read_bytes()).decode('ascii')
                            link.sendall(json.dumps(dict(type='photo',name=photo,data=blob)).encode()+b'\n')
                            sent.add(photo)
                    link.sendall(json.dumps(pending).encode()+b'\n')
                if view:link.sendall(json.dumps(view).encode()+b'\n')
                link.settimeout(.035)
            try:part=link.recv(1024)
            except socket.timeout:continue
            if not part:raise OSError()
            data+=part
            if len(data)>4096:raise ValueError()
            while b'\n' in data:
                row,data=data.split(b'\n',1)
                msg=json.loads(row)
                if isinstance(msg,dict) and set(msg)=={'width','height'} and all(type(n)==int and 100<=n<=16000 for n in msg.values()):
                    self.status('screen',f"{msg['width']} {msg['height']}")
                    continue
                if isinstance(msg,dict) and set(msg)=={'x','y'} and all(type(n)==int and abs(n)<10000000 for n in msg.values()):
                    self.status('pan',f"{msg['x']} {msg['y']}")
                    continue
                now=time.monotonic()
                if isinstance(msg,dict) and set(msg)=={'id','rev'} and isinstance(msg['id'],str) and isinstance(msg['rev'],int) and now-last>.065:
                    self.receive(msg['id'],msg['rev'])
                    last=now
        return True
