from actions import *
from live import Live
from offline import Offline
import screen_local
import tkinter as tk
from tkinter import messagebox
import ctypes, tempfile, threading, queue

ink='#182943'
mint='#086956'
paper='#f4f6fa'
white='#ffffff'
base=Path(__file__).resolve().parent
win=ctypes.windll
def mci(command):
    if win.winmm.mciSendStringW(command,None,0,None): raise OSError()

class App:
    def __init__(self,r):
        self.r=r
        self.jobs=queue.Queue()
        self.recording=False
        self.busy=False
        r.title('Bolo  •  Windows assistant')
        r.geometry('820x680')
        r.minsize(740,540)
        r.configure(bg=paper)
        r.option_add('*Font','{Segoe UI} 11')
        head=tk.Frame(r,bg=ink,padx=24,pady=16)
        head.pack(fill='x')
        tk.Label(head,text='Bolo',font=('Segoe UI',22,'bold'),bg=ink,fg=white).pack(side='left')
        tk.Label(head,text='   /   Windows assistant',bg=ink,fg='#bccce2').pack(side='left')
        self.cloud=tk.BooleanVar()
        if os.getenv('OPENAI_API_KEY'):
            tk.Checkbutton(head,text='Cloud AI',variable=self.cloud,command=self.consent,bg=ink,fg=white,selectcolor=mint).pack(side='right')
        else: tk.Label(head,text='●  Local commands',fg='#83e4c3',bg=ink).pack(side='right')
        self.screen=screen_local.Screen(self)
        tk.Button(head,text='Screen',command=lambda:self.say(self.screen.run('pick','')),relief='flat',bg=white,fg=ink).pack(side='right',padx=3)
        self.book=contacts.Book()
        self.pending=False
        tk.Button(head,text='Contacts',command=self.contacts_window,relief='flat',bg=white,fg=ink).pack(side='right',padx=10)
        self.live=None
        self.events=queue.Queue()
        strip=tk.Frame(r,bg='#dcece9',padx=12,pady=6)
        strip.pack(fill='x')
        self.toggle=tk.Button(strip,text='Start Live',command=self.toggle_live,bg=mint,fg=white,relief='flat',padx=12)
        self.toggle.pack(side='right')
        self.banner=tk.Label(strip,text='Live sends speech to OpenAI • Paid API • AI voice • Use headphones',bg='#dcece9',fg=ink,font=('Segoe UI',10))
        self.banner.pack(side='left')
        r.bind('<Escape>',lambda e:self.stop_live())
        self.status=tk.StringVar(value='Mic uses Windows voice typing. Review the text and press Enter.')
        tk.Label(r,textvariable=self.status,bg=paper,fg='#50637e',font=('Segoe UI',10)).pack(side='bottom',pady=10)
        bar=tk.Frame(r,bg=white,padx=8,pady=8)
        bar.pack(side='bottom',fill='x',padx=22)
        def button(parent,label,fn,color=mint,fg=white):
            return tk.Button(parent,text=label,command=fn,bg=color,fg=fg,relief='flat',cursor='hand2',padx=12,pady=6)
        button(bar,'Send',self.send).pack(side='right')
        self.mic=button(bar,'Mic',self.listen,ink)
        self.mic.pack(side='left')
        self.offline=Offline(self,head,bar,button)
        self.entry=tk.Entry(bar,relief='flat',fg=ink,font=('Nirmala UI',13))
        self.entry.pack(fill='x',expand=True,padx=10,pady=4)
        self.entry.bind('<Return>',lambda e:self.send())
        chips=tk.Frame(r,bg=paper)
        chips.pack(side='bottom',pady=12)
        for s in ['Calculator kholo','समय बताओ','Note: Call Ravi','YouTube par yoga','Help']:
            button(chips,s,lambda x=s:self.fill(x),'#e1e9f4',ink).pack(side='left',padx=3)
        self.log=tk.Text(r,wrap='word',state='disabled',relief='flat',padx=22,pady=16,bg=white,fg=ink,font=('Nirmala UI',12),spacing3=5)
        self.log.pack(fill='both',expand=True,padx=22,pady=(20,0))
        for who,c in [('BOLO',mint),('YOU','#455ebe')]:
            self.log.tag_configure(who,foreground=c,font=('Segoe UI',9,'bold'),spacing1=10)
        self.say('Namaste!  नमस्ते!\nType or speak in Hindi, English or Hinglish.\n\nTry “Notepad खोलो” or “Google par Jaipur weather search karo”. Pick an example below to edit it.')
        self.entry.focus_set()
        r.update_idletasks()
        self.poll()
        r.bind('<Destroy>',lambda e:r.after_cancel(self.poll_timer) if e.widget is r else None,add='+')
        r.protocol('WM_DELETE_WINDOW',self.close)

    def toggle_live(self):
        if self.live:
            self.stop_live()
            return
        if self.offline.active or self.busy or self.recording:
            self.say('Finish the current request or recording first.')
            return
        if self.screen.window:
            self.say('Type disconnect window before starting cloud Live.')
            return
        if not os.getenv('OPENAI_API_KEY','').strip():
            self.say('Live needs a paid OpenAI API key. Set OPENAI_API_KEY and restart Bolo. See README.md. Mic remains off for Live.')
            return
        self.live=Live(self.events)
        self.toggle.configure(text='Stop Live',bg='#a52834')
        self.mic.configure(state='disabled')
        self.banner.configure(text='● MIC ON   /   Listening • OpenAI • Esc to stop',fg='#a52834')
        self.status.set('Say “stop live” to finish or “ruko” to interrupt. Use headphones.')
        self.live.pending=self.pending
        self.live.start()

    def stop_live(self):
        if self.live:
            self.live.close()
            self.live=None
            self.toggle.configure(text='Start Live',bg=mint)
            self.mic.configure(state='normal')
            self.banner.configure(text='Live sends speech to OpenAI • Paid API • AI voice • Use headphones',fg=ink)
            self.status.set('Live stopped. Mic button available for dictation.')

    def handle_live(self,session,t,kind,args):
        if self.live is not session or not session.valid(t):return
        if kind=='status':self.banner.configure(text='● MIC ON   /   '+args[0]+' • Esc to stop')
        elif kind=='user':self.say(args[0],'YOU')
        elif kind in ('stop','fatal'):
            self.stop_live()
            self.say(args[0] if args else 'Live stopped.')
        elif kind=='voice_error':
            self.banner.configure(text='● MIC ON   /   Listening • Esc to stop')
            self.say('Audio reply unavailable. Check the speaker and API access.')
        elif kind=='reply':
            s,result,answer=args
            if result:
                session.waiting=True
                try:
                    if not session.valid(t):return
                    answer=self.execute(result,result[0] not in ('time','date','help'))
                finally:session.waiting=False
            else:
                answer=answer or 'I can only run supported commands. Say help for examples.'
                self.say(answer)
            if session.valid(t):
                self.banner.configure(text='● MIC ON   /   Preparing audio • Esc to stop')
                private=result and (result[0].startswith('contact') or result[0] in ('draft','draft_help'))
                session.respond(t,None if private else s,answer)

    def consent(self):
        if self.cloud.get() and not messagebox.askokcancel('Cloud AI','Send mic recordings and unmatched commands to OpenAI? API charges may apply.'):
            self.cloud.set(False)
        self.status.set('Mic records up to 20 seconds for OpenAI. Click Stop to transcribe.' if self.cloud.get() else 'Windows voice typing  •  Review the text and press Enter.')

    def fill(self,s):
        self.entry.delete(0,'end')
        self.entry.insert(0,s)
        self.entry.focus_set()

    def say(self,s,who='BOLO'):
        self.log.configure(state='normal')
        self.log.insert('end',who+'\n',who)
        self.log.insert('end',s+'\n')
        self.log.configure(state='disabled')
        self.log.see('end')

    def poll(self):
        while not self.events.empty():self.handle_live(*self.events.get_nowait())
        if not self.jobs.empty():
            callback,result=self.jobs.get()
            self.busy=False
            self.entry.configure(state='normal')
            self.status.set('Ready  •  Review the text before sending.')
            if isinstance(result,Exception): self.say('Cloud request failed. Check your connection and API key. Local commands are available.')
            else: callback(result)
        self.poll_timer=self.r.after(100,self.poll)

    def background(self,fn,callback):
        self.busy=True
        self.entry.configure(state='disabled')
        self.status.set('Waiting for OpenAI…')
        def worker():
            try: result=fn()
            except Exception as e: result=e
            self.jobs.put((callback,result))
        threading.Thread(target=worker,daemon=True).start()

    def close(self):
        self.offline.stop()
        self.stop_live()
        if self.recording: win.winmm.mciSendStringW('close bolo',None,0,None)
        self.r.destroy()

    def listen(self):
        if self.screen.window and not self.recording:
            self.say('Use Offline mic for local screen commands.')
            return
        if self.offline.active or self.busy:return
        self.entry.focus_set()
        try:
            if self.recording:
                self.r.after_cancel(self.timer)
                self.recording=False
                self.mic.configure(text='Mic')
                try:
                    mci('stop bolo')
                    if not self.cloud.get():return
                    with tempfile.TemporaryDirectory() as d:
                        path=Path(d)/'voice.wav'
                        mci('save bolo "'+str(path)+'"')
                        audio=path.read_bytes()
                finally: mci('close bolo')
                self.background(lambda:transcribe(audio),self.fill)
            elif self.cloud.get():
                mci('open new type waveaudio alias bolo')
                try: mci('record bolo')
                except Exception:
                    mci('close bolo')
                    raise
                self.recording=True
                self.mic.configure(text='Stop')
                self.timer=self.r.after(20000,self.listen)
            else:
                for key,flag in [(91,0),(72,0),(72,2),(91,2)]:
                    win.user32.keybd_event(key,0,flag,0)
                self.status.set('Windows voice typing  •  Win + Space changes language. Press Enter to send.')
        except OSError:self.say('Microphone unavailable. Check Windows mic permissions or use Win + H.')

    def send(self):
        if self.offline.active or self.busy or self.recording:return
        s=self.entry.get().strip()
        if not s:return
        self.fill('')
        self.say(s,'YOU')
        if self.screen_request(s):return
        result=contacts.request(s,True) if self.pending else parse(s)
        if result is None and self.cloud.get() and not self.screen.window: self.background(lambda:interpret(s),lambda x:self.execute(x,True))
        else:self.execute(result)

    def screen_request(self,s):
        request=screen_local.request(s)
        if not request:return False
        self.say(self.screen.run(*request))
        return True

    def contacts_window(self):
        if self.offline.active or self.live or self.recording:
            self.say('Stop Live or recording before managing contacts.')
            return
        try:contacts.manage(self.r,self.book)
        except (ValueError,TypeError,OSError):self.say('Cannot read the local contacts file.')

    def lookup(self,kind,value):
        self.pending=kind=='contact_ask'
        if self.live:self.live.pending=self.pending
        if self.pending:return 'Say or type the saved contact name, or cancel.'
        if kind=='contact_cancel':return 'Cancelled.'
        name,draft=value
        if not contacts.good(name) or (draft and (not draft.isprintable() or len(draft)>500)):
            return 'Check the name and keep drafts under 501 printable characters.'
        rows=contacts.matches(self.book.load(),name)
        if not rows:
            self.pending=True
            if self.live:self.live.pending=True
            return 'No local match. Try another saved name, add one in Contacts, or say cancel. Repeat any draft in full.'
        row=rows[0] if len(rows)==1 else contacts.pick(self.r,rows)
        if not row:return 'Cancelled.'
        n,p=row
        prompt='Open this WhatsApp chat?\n'+n+'    +'+p+'\n\n'+('Draft: '+draft if draft else 'You type the message yourself.')+'\n\nThe number and any draft go into a browser link. Nothing is sent automatically.'
        if not messagebox.askokcancel('Check recipient',prompt,default='cancel'):return 'Cancelled.'
        contacts.launch(p,draft)
        return 'Opening the WhatsApp chat. Check the recipient before sending.'

    def execute(self,result,ai=False):
        if result and result[0] in ('contact','contact_ask','contact_cancel'):
            try:answer=self.lookup(*result)
            except (OSError,ValueError,TypeError):answer='Could not read local contacts or open WhatsApp.'
            self.say(answer)
            return answer
        if result and result[0] in ('draft_help','folder_help'):
            answer=('Give a full international number and message, or type "WhatsApp choose: Hello" to select a chat in WhatsApp.' if result[0]=='draft_help' else 'Try "create folder Homework in Documents". Use Desktop, Documents or Downloads and a simple new name.')
            self.say(answer)
            return answer
        if result==('download_help',''):
            self.say(downloads.HELP)
            return downloads.HELP
        if result==('topic',''):
            answer='What should I search for in Chrome? Try "Chrome pe cats search karo".'
            self.say(answer)
            return answer
        if not result or not checked(*result):
            self.say('I couldn’t match that to a supported action. Try one command at a time or type Help.')
            return 'Unsupported request.'
        k,v=result
        if k=='download':
            try:
                hits=downloads.find(v)
                if len(hits)>1:
                    self.say('Matches in Downloads: '+', '.join(x.name for x in hits[:6]))
                    answer='Multiple matches. Repeat with the exact filename including extension.'
                elif not hits:answer='No matching video or document in Downloads. Check the name and extension.'
                elif ai and not messagebox.askokcancel('Open from Downloads?',hits[0].name,default='cancel'):answer='Cancelled.'
                else:answer=perform(k,'file:'+hits[0].name,self.r,base)
            except (ValueError,OSError):answer='Could not open that file. Check the Downloads location and default app.'
            self.say(answer)
            return answer
        if k in extras.SPECIAL:
            if not messagebox.askokcancel('Review action',extras.preview(k,v),default='cancel'):
                self.say('Cancelled.')
                return 'Cancelled.'
        elif ai or k in ('copy','search','video','chrome'):
            if not messagebox.askokcancel('Confirm action',('Requested action\n' if ai else '')+{'chrome':'Search Google in Chrome','video':'Search YouTube','search':'Search Google','copy':'Replace clipboard with'}.get(k,k.title())+'\n'+v):
                self.say('Cancelled.')
                return 'Cancelled.'
        try:answer=perform(k,v,self.r,base)
        except OSError:answer='Windows could not complete this action. Check the app, folder or permissions.'
        self.say(answer)
        return answer

if __name__=='__main__':
    win.user32.SetProcessDPIAware()
    root=tk.Tk()
    App(root)
    root.mainloop()





