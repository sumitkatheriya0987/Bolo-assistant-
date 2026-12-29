import tkinter as tk
import ctypes,json,base64,atexit
from pathlib import Path
import queue,subprocess,threading,time
import screen_local
from live import capture,Detector
from actions import parse,contacts

BASE=Path(__file__).resolve().parent
PY=BASE/'offline_env'/'Scripts'/'python.exe'
LANG={'Auto':'auto','Hindi':'hi','English':'en','Hinglish':'hi'}
def ready():
    return PY.is_file() and all((BASE/'model'/f).is_file() for f in ('config.json','model.bin','vocabulary.txt','tokenizer.json'))

# One local decoder per application. No recording or network code runs in it.
_lock=threading.Lock()
_serial=threading.Lock()
_proc=None
_idle=None
IDLE_SECONDS=120

def shutdown(expected=None):
    global _proc,_idle
    with _lock:
        if expected is not None and expected is not _idle:return
        if _idle:_idle.cancel()
        _idle=None
        p,_proc=_proc,None
        if p is not None:
            if p.poll() is None:p.kill()
            else:
                p.stdin.close()
                p.stdout.close()

def _acquire():
    global _proc,_idle
    with _lock:
        if _idle:_idle.cancel()
        _idle=None
        if _proc is None or _proc.poll() is not None:
            _proc=subprocess.Popen([str(PY),'-I',str(BASE/'recognize.py'),'worker'],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)
        return _proc

def _expire(p):
    global _idle
    with _lock:
        if p is not _proc:return
        timer=threading.Timer(IDLE_SECONDS,lambda:shutdown(timer))
        timer.daemon=True
        _idle=timer
        timer.start()

def _exchange(p,data,out):
    try:
        p.stdin.write(data)
        p.stdin.flush()
        del data
        out.put(json.loads(p.stdout.readline()))
    except Exception:out.put(None)

def recognize(audio,language,stop):
    with _serial:
        if stop.is_set():raise TimeoutError()
        p=_acquire()
        out=queue.Queue()
        data=json.dumps([language,base64.b64encode(audio).decode()]).encode()+b'\n'
        threading.Thread(target=_exchange,args=(p,data,out),daemon=True).start()
        deadline=time.monotonic()+90
        try:
            while not stop.is_set() and time.monotonic()<deadline:
                try:result=out.get(timeout=.08)
                except queue.Empty:continue
                if not isinstance(result,str):raise RuntimeError()
                _expire(p)
                return result.strip()
            raise TimeoutError()
        except Exception:
            shutdown()
            raise

atexit.register(shutdown)

def float_icon(parent,size_hint=30):
    target=size_hint*parent.winfo_fpixels('1i')/96
    sizes=(40,50,60,70,80,90,100,110,120,140,160) if size_hint==40 else (30,38,45,53,60,75,90)
    size=min(sizes,key=lambda n:abs(n-target))
    return tk.PhotoImage(master=parent,file=str(BASE/f'float-cloud-{size}.png'))

class Offline:
    def __init__(self,app,head,bar,button):
        self.app=app
        self.active=None
        self.events=queue.Queue()
        self.lang_menus=[]
        self.language=tk.StringVar(value='Auto')
        self.label=tk.StringVar(value='Offline  /  Ready')
        self.float_button=button(head,'Float',self.show,'#334965')
        self.float_image=float_icon(head)
        self.float_button.configure(image=self.float_image,compound='left',padx=8)
        self.float_button.pack(side='right',padx=2)
        self.main=button(bar,'Offline mic',self.toggle)
        self.main.pack(side='left',padx=4)
        self.menu(bar).pack(side='left')
        self.panel=None
        app.r.bind('<Escape>',lambda e:self.stop(),add='+')
        self.timer=app.r.after(80,self.poll)
        app.r.bind('<Destroy>',self.cleanup,add='+')
    def cleanup(self,e):
        if e.widget is self.app.r:
            self.app.r.after_cancel(self.timer)
            if self.active:self.active.set()
            shutdown()
    def menu(self,parent):
        m=tk.OptionMenu(parent,self.language,*LANG)
        m.configure(bg='#e1e9f4',fg='#152e40',relief='flat',highlightthickness=0,font=('Segoe UI',9))
        self.lang_menus.append(m)
        return m
    def bounds(self):
        area=(ctypes.c_long*4)()
        if ctypes.windll.user32.SystemParametersInfoW(48,0,ctypes.byref(area),0):
            return tuple(area)
        return 0,0,self.panel.winfo_screenwidth(),self.panel.winfo_screenheight()

    def show(self,expanded=False):
        a=self.app
        if a.live or a.recording or a.busy:
            a.status.set('Finish Live or dictation before floating.')
            return
        if self.panel is None:
            w=self.panel=tk.Toplevel(a.r)
            box=self.controls=tk.Toplevel(a.r)
            for window in (w,box):
                window.withdraw()
                window.overrideredirect(True)
                window.attributes('-topmost',True)
                window.bind('<Escape>',lambda e:self.stop())
                window.protocol('WM_DELETE_WINDOW',self.restore)
            key='#010203'
            w.configure(bg=key)
            w.attributes('-transparentcolor',key)
            self.panel_image=float_icon(w,40)
            self.size=self.panel_image.width()
            self.logo=tk.Label(w,image=self.panel_image,bg=key,bd=0,highlightthickness=0,padx=0,pady=0,cursor='hand2')
            self.logo.pack()
            self.logo.bind('<ButtonPress-1>',self.grab)
            self.logo.bind('<B1-Motion>',self.drag)
            self.logo.bind('<ButtonRelease-1>',self.release)
            self.logo.bind('<Button-3>',lambda e:self.hide())
            box.configure(bg='#102539',padx=9,pady=7)
            row=tk.Frame(box,bg='#102539')
            row.pack(fill='x')
            def btn(text,fn,bg):
                return tk.Button(row,text=text,command=fn,relief='flat',bg=bg,fg='white',cursor='hand2',font=('Segoe UI',9,'bold'),padx=7,pady=4)
            self.quick=btn('Mic',self.toggle,'#087666')
            self.quick.pack(side='left')
            self.menu(row).pack(side='left',padx=4)
            btn('Chat',self.restore,'#284157').pack(side='left')
            btn('Stop',self.stop,'#993649').pack(side='left',padx=4)
            btn('Hide',self.hide,'#284157').pack(side='left')
            self.exit_button=btn('Close',a.close,'#993649')
            self.exit_button.pack(side='left',padx=(4,0))
            self.info=tk.Label(box,textvariable=self.label,bg='#102539',fg='white',wraplength=260,justify='left',anchor='w',font=('Nirmala UI',9))
            self.info.pack(fill='x',pady=(5,0))
            box.bind('<Configure>',self.adjust)
            left,top,right,bottom=self.bounds()
            self.xy=(right-self.size-28,top+90)
        self.sync_controls()
        self.expanded=bool(expanded or self.active)
        self.position(*self.xy)
        self.panel.deiconify()
        self.panel.lift()
        a.r.withdraw()
        self.display_controls()

    def adjust(self,e):
        if e.widget is self.controls and self.expanded:self.position(*self.xy)

    def position(self,x,y):
        l,t,r,b=self.bounds()
        n=self.size
        self.xy=x,y=max(l,min(x,r-n)),max(t,min(y,b-n))
        self.panel.geometry(f'{n}x{n}+{x}+{y}')
        if self.expanded:
            box=self.controls
            width,height=box.winfo_reqwidth(),box.winfo_reqheight()
            cx=max(l,min(x,r-width))
            cy=y+n+4 if y+n+4+height<=b else max(t,y-height-4)
            self.control_xy=(cx,cy)
            if (box.winfo_x(),box.winfo_y())!=(cx,cy):box.geometry(f'+{cx}+{cy}')

    def display_controls(self):
        if self.expanded:
            self.controls.update_idletasks()
            self.position(*self.xy)
            self.controls.deiconify()
            self.controls.lift()
        else:
            self.stop()
            self.controls.withdraw()

    def grab(self,e):
        self.press=(e.x_root,e.y_root)
        self.origin=self.xy
        self.moved=False

    def drag(self,e):
        dx,dy=e.x_root-self.press[0],e.y_root-self.press[1]
        if not self.moved and max(abs(dx),abs(dy))<5:return
        self.moved=True
        self.position(self.origin[0]+dx,self.origin[1]+dy)

    def release(self,e):
        self.drag(e)
        if not self.moved:
            self.expanded=not self.expanded
            self.display_controls()

    def restore(self):
        if self.panel:
            self.expanded=False
            self.controls.withdraw()
            self.panel.withdraw()
        self.app.r.deiconify()
        self.app.r.lift()
    def hide(self):
        self.stop()
        self.restore()
        self.app.r.iconify()
    def status(self,text):
        self.label.set(text)
        self.app.status.set(text)
    def stop(self):
        if self.active:
            self.active.set()
            self.reset()
            self.status('Offline  /  Stopped')
    def reset(self):
        self.active=None
        self.main.configure(text='Offline mic',bg='#086956')
        self.sync_controls()
    def sync_controls(self):
        state='disabled' if self.active else 'normal'
        for menu in self.lang_menus:menu.configure(state=state)
        if self.panel:self.quick.configure(state=state)
    def toggle(self):
        if self.active:
            self.stop()
            return
        a=self.app
        if a.live or a.recording or a.busy:return
        if not ready():
            self.status('Run Setup Offline.cmd first')
            return
        self.active=threading.Event()
        self.main.configure(text='Stop',bg='#a52834')
        self.sync_controls()
        self.status('● MIC ON  /  Speak one command')
        threading.Thread(target=self.worker,args=(self.active,LANG[self.language.get()]),daemon=True).start()
    def worker(self,stop,lang):
        d=Detector()
        stream=capture(stop)
        audio=None
        try:
            start=time.monotonic()
            try:
                for frame in stream:
                    if stop.is_set():return
                    result=d.feed(frame)
                    if isinstance(result,bytes):
                        audio=result
                        break
                    if not d.frames and time.monotonic()-start>7:break
            finally:stream.close()
            if stop.is_set():return
            if not audio:
                self.events.put((stop,'error','No speech detected. Try again.'))
                return
            with _lock:
                warm=_proc is not None and _proc.poll() is None
            self.events.put((stop,'status','Mic off  /  Recognizing locally…' if warm else 'Mic off  /  Loading speech model…'))
            self.events.put((stop,'text',recognize(audio,lang,stop)))
        except TimeoutError:
            self.events.put((stop,'error','Recognition timed out. Try a shorter command.'))
        except Exception:
            self.events.put((stop,'error','Check offline setup.' if audio else 'Check microphone access.'))
    def poll(self):
        self.timer=self.app.r.after(80,self.poll)
        while not self.events.empty():
            token,kind,text=self.events.get_nowait()
            if self.active is not token:continue
            if kind=='status':
                self.status(text)
                continue
            self.reset()
            if kind=='error' or not text:
                self.status(text or 'No words recognized.')
                continue
            self.finish(text)
    def finish(self,text):
        a=self.app
        floating=self.panel is not None and self.panel.state()!='withdrawn'
        if screen_local.request(text):
            if floating:self.restore()
            a.say(text,'YOU')
            a.screen_request(text)
            self.status('Mic off  /  Screen result in chat')
            return
        result=contacts.request(text,True) if a.pending else parse(text)
        a.say(text,'YOU')
        self.status('Offline  /  Mic off')
        if not result or result[0]=='blocked':
            answer='Offline: no supported match. Try again or open Help.'
            a.say(answer)
        else:
            if floating:self.restore()
            answer=a.execute(result,result[0] not in ('time','date','help'))
            if floating:self.show(expanded=True)
        self.status((answer or 'Offline  /  Ready')[:90])






