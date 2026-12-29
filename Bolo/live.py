"""Continuous Windows audio, with local turn detection and cancellable replies."""
import ctypes as c
import io, wave, winsound, threading, queue, time, math
from array import array
from collections import deque
from actions import *

mm=c.windll.winmm
class Header(c.Structure):
    _fields_=[('data',c.c_void_p),('size',c.c_uint),('used',c.c_uint),
              ('user',c.c_size_t),('flags',c.c_uint),('loops',c.c_uint),
              ('next',c.c_void_p),('reserved',c.c_size_t)]

def check(code):
    if code: raise OSError('Windows audio error '+str(code))

def capture(stop):
    # WAVEFORMATEX, 16 kHz mono PCM. Each buffer holds 30 ms.
    fmt=(c.c_ushort*9)(1,1,16000,0,32000,0,2,16,0)
    handle=c.c_void_p()
    check(mm.waveInOpen(c.byref(handle),-1,c.byref(fmt),0,0,0))
    buffers=[]
    try:
        for _ in range(12):
            buf=c.create_string_buffer(960)
            h=Header(c.addressof(buf),960)
            check(mm.waveInPrepareHeader(handle,c.byref(h),c.sizeof(h)))
            buffers.append((buf,h))
            check(mm.waveInAddBuffer(handle,c.byref(h),c.sizeof(h)))
        check(mm.waveInStart(handle))
        i=0
        while not stop.is_set():
            buf,h=buffers[i]
            if not h.flags & 1:
                stop.wait(.005)
                continue
            data=buf.raw[:h.used]
            check(mm.waveInAddBuffer(handle,c.byref(h),c.sizeof(h)))
            i=(i+1)%len(buffers)
            yield data
    finally:
        mm.waveInReset(handle)
        for _,h in buffers:mm.waveInUnprepareHeader(handle,c.byref(h),c.sizeof(h))
        mm.waveInClose(handle)

class Detector:
    def __init__(self):
        self.pre=deque(maxlen=10)
        self.frames=[]
        self.loud=self.quiet=0
    def feed(self,data):
        samples=array('h',data)
        loud=sum(x*x for x in samples)>len(samples)*430**2
        self.loud=self.loud+1 if loud else 0
        if not self.frames:
            self.pre.append(data)
            if self.loud>=3:
                self.frames=list(self.pre)
                self.pre.clear()
                self.quiet=0
                return 'start'
        else:
            self.frames.append(data)
            self.quiet=0 if loud else self.quiet+1
            if self.quiet>=24 or len(self.frames)>=600:
                frames,self.frames=self.frames,[]
                self.loud=0
                f=io.BytesIO()
                with wave.open(f,'wb') as w:
                    w.setparams((1,2,16000,0,'NONE',''))
                    w.writeframes(b''.join(frames))
                return f.getvalue()

def speak(text):
    data=json.dumps(dict(model='gpt-4o-mini-tts',voice='coral',input=text[:800],response_format='pcm')).encode()
    req=urllib.request.Request('https://api.openai.com/v1/audio/speech',data,
        {'Authorization':'Bearer '+os.environ['OPENAI_API_KEY'],'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=25) as r:return r.read()

def control(s):
    s=re.sub(r'[.,!?।]+','',s.lower()).strip()
    s=re.sub(r'^(?:please |bolo |बोलो )+','',s)
    if s in ('stop live','stop live mode','stop listening','end conversation','live band karo','live mode band karo','लाइव बंद करो','लाइव मोड बंद करो','सुनना बंद करो','लाइव बंद कर दो','stop live chat'):return 'stop'
    if s in ('stop','pause','quiet','बस','रुको','चुप','ruko','bas','interrupt','stop speaking'):return 'interrupt'

def conversation(s,history):
    prompt=('You are Bolo, a Windows voice assistant. Reply naturally in the latest language, Hindi, Hinglish or English, in one or two short sentences. Return JSON with kind, value, reply. For conversation kind chat and value empty. For a single explicit supported request use open with exact id '+','.join(APPS)+', search or video with the search query, note or copy with literal requested content, time/date/help with empty value. Understand indirect polite requests. Never infer an action from earlier conversation alone. Never claim to have performed an action. Unsupported or multiple tasks: explain limits as chat. No shell or file changes.')
    messages=[dict(role='system',content=prompt)]+history[-8:]+[dict(role='user',content=s)]
    data=dict(model='gpt-4o-mini',messages=messages,response_format={'type':'json_object'})
    obj=json.loads(api('chat/completions',json.dumps(data).encode())['choices'][0]['message']['content'])
    if obj.get('kind')=='chat' and isinstance(obj.get('reply'),str):return None,obj['reply'][:800]
    if obj.get('kind') in extras.SPECIAL+('download',):return None,None
    return checked(obj.get('kind'),obj.get('value')),None

class Live:
    def __init__(self,events):
        self.events=events
        self.stop=threading.Event()
        self.epoch=0
        self.history=[]
        self.lock=threading.Lock()
        self.waiting=False
        self.pending=False
        self.turns=queue.Queue(maxsize=1)
    def start(self):
        for fn in (self.listen,self.process):threading.Thread(target=fn,daemon=True).start()
    def valid(self,t):return not self.stop.is_set() and self.epoch==t
    def post(self,t,kind,*args):
        if self.valid(t):self.events.put((self,t,kind,args))
    def cancel(self):
        with self.lock:
            self.epoch+=1
            winsound.PlaySound(None,0)
    def close(self):
        self.stop.set()
        self.cancel()
    def listen(self):
        detector=Detector()
        try:
            for data in capture(self.stop):
                if self.waiting:
                    detector=Detector()
                    continue
                event=detector.feed(data)
                if event=='start':
                    self.cancel()
                    self.post(self.epoch,'status','Hearing speech…')
                elif event:
                    self.post(self.epoch,'status','Transcribing…')
                    try:self.turns.get_nowait()
                    except queue.Empty:pass
                    self.turns.put((self.epoch,event))
        except Exception:self.post(self.epoch,'fatal','Microphone unavailable. Check Windows permissions and the default audio device.')
    def process(self):
        while not self.stop.is_set():
            try:t,audio=self.turns.get(timeout=.2)
            except queue.Empty:continue
            if not self.valid(t):continue
            try:
                s=transcribe(audio).strip()
                if not self.valid(t):continue
                self.post(t,'user',s)
                cmd=control(s)
                if cmd=='stop':
                    self.post(t,'stop')
                    return
                if cmd or not s:
                    self.post(t,'status','Listening')
                    continue
                result=contacts.request(s,True) if self.pending else parse(s)
                answer=None
                if result and result[0]=='blocked' and re.search(extras.WA,s,re.I):result=('draft_help','')
                if not result or result[0]=='blocked':
                    self.post(t,'status','Thinking…')
                    result,answer=conversation(s,list(self.history))
                    if re.search(BLOCK,s,re.I):result=None
                self.post(t,'reply',s,result,answer)
            except Exception:self.post(t,'fatal','Live request failed. Check internet, API key, model access and billing.')
    def respond(self,t,s,answer):
        if s is not None:self.history=(self.history+[dict(role='user',content=s),dict(role='assistant',content=answer)])[-8:]
        def play():
            try:
                if not self.valid(t):return
                audio=speak(answer)
                import tempfile
                with tempfile.TemporaryDirectory() as d:
                    path=Path(d)/'reply.wav'
                    with wave.open(str(path),'wb') as out:
                        out.setparams((1,2,24000,0,'NONE',''))
                        out.writeframes(audio)
                    with self.lock:
                        if not self.valid(t):return
                        winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
                    self.post(t,'status','Speaking • talk to interrupt')
                    with wave.open(str(path)) as w:duration=w.getnframes()/w.getframerate()
                    end=time.monotonic()+duration+.15
                    while self.valid(t) and time.monotonic()<end:time.sleep(.03)
                self.post(t,'status','Listening')
            except Exception:self.post(t,'voice_error')
        threading.Thread(target=play,daemon=True).start()
