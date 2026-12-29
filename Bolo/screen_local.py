"""Explicit, local screen commands. No model or key events."""
import json,re,subprocess,tkinter as tk
from tkinter import messagebox
from pathlib import Path
EXE=str(Path(__file__).with_name('ScreenBridge.exe'))

def request(s):
    # Preserve the literal message. Only normalize the spoken instruction.
    s=re.sub(r'^(?:(?:hey bolo|bolo|बोलो|please|kindly|can you|could you|कृपया|प्लीज|जरा|ज़रा|zara)(?:[,:，：] *| +))+','',s.strip(),flags=re.I)
    typing=r'(?:screen[,，]? +type|type +into +(?:the +)?(?:empty +)?field|field +(?:mein|me) +likho|फील्ड +में +लिखो|स्क्रीन +पर +लिखो)'
    m=re.fullmatch(typing+r'(?: *[:,，：] *| +)(.+)',s,re.I)
    if m and m[1] not in (':',',','，','：'):return 'type',m[1]
    if re.fullmatch(typing+r'[ :，,：]*',s,re.I):return 'help',''
    s=re.sub(r' *[,，] *| +',' ',s.casefold().rstrip(' ?।!.…？！'))
    s=re.sub(r' +(?:please|प्लीज|कृपया|ना|na)$','',s)
    for op,terms in [
        ('pick','select window|choose window|screen|window chuno|विंडो चुनो'),
        ('inspect','read screen|read my screen|read the screen|read selected window|show controls|screen padh kar dikhao|स्क्रीन पढ़कर दिखाओ|स्क्रीन पढ़ कर दिखाओ|स्क्रीन पढ़ दो|screen padh do|show buttons|read window|screen padho|screen dikhao|स्क्रीन पढ़ो|स्क्रीन दिखाओ'),
        ('down','scroll down|neeche scroll karo|niche scroll karo|niche scroll kar do|नीचे स्क्रोल करो|नीचे स्क्रॉल करें|नीचे स्क्रॉल करो|neeche scroll kar do'),
        ('up','scroll up|upar scroll karo|ऊपर स्क्रोल करो|ऊपर स्क्रॉल करें|ऊपर स्क्रॉल करो|upar scroll kar do'),
        ('forget','disconnect window|forget window|विंडो हटाओ')]:
        if s in terms.split('|'):return op,''
    for label,names in [('Next','next|अगला|नेक्स्ट'),('Previous','previous|पिछला|पिछला पेज|प्रीवियस')]:
        if re.fullmatch(r'(?:(?:click (?:on )?|press |go to )(?:the )?)?(?:'+names+r')(?: page| button| बटन)?(?: pe click karo| par click karo| click karo| पर क्लिक करो| दबाओ)?',s):return 'click',label
    if re.match(r'^(?:screen |click |scroll |type into |स्क्रीन |फील्ड )',s):return 'help',''

def call(**data):
    x=subprocess.run([EXE],input=json.dumps(data).encode(),capture_output=True,
                     timeout=7,creationflags=subprocess.CREATE_NO_WINDOW)
    if x.returncode:raise OSError()
    return json.loads(x.stdout)

def choose(root,title,rows,fmt):
    win=tk.Toplevel(root)
    win.title(title)
    win.transient(root)
    tk.Label(win,text=title,padx=15,pady=10).pack()
    lb=tk.Listbox(win,width=65,height=7,exportselection=False)
    lb.pack(padx=16)
    for row in rows:lb.insert('end',fmt(row))
    selection=[]
    def accept():
        if lb.curselection():
            selection.append(rows[lb.curselection()[0]])
            win.destroy()
    tk.Button(win,text='Select',command=accept).pack(pady=6)
    tk.Button(win,text='Cancel',command=win.destroy).pack(pady=4)
    win.grab_set()
    root.wait_window(win)
    return selection[0] if selection else None

class Screen:
    def __init__(self,app):
        self.app=app
        self.window=None

    def run(self,op,arg):
        a=self.app
        if a.live or a.recording or a.busy or a.offline.active:
            return 'Finish voice recording or Live before using Screen.'
        try:return self.execute(op,arg)
        except subprocess.TimeoutExpired:
            self.window=None
            return 'Windows did not respond in time. Check the result before retrying and select the window again.'
        except (OSError,ValueError):
            self.window=None
            return 'Window changed or control unavailable. Check the app and select the window again.'

    def execute(self,op,arg):
        root=self.app.r
        if op=='forget':
            self.window=None
            return 'Window disconnected.'
        if op=='pick':
            windows=call(op='list')
            practice=dict(title='Open a new Bolo practice window')
            target=choose(root,'Select a non-sensitive Notepad or practice window',windows+[practice],
                lambda w:w['title']+'   #'+str(w['pid'])+' / '+str(w['hwnd']) if 'pid' in w else w['title'])
            if not target:return 'Cancelled.'
            if target is practice:
                self.window=None
                subprocess.Popen([EXE,'practice'],creationflags=subprocess.CREATE_NO_WINDOW)
                return 'Click Screen again once the practice window appears, then select Bolo practice.'
            self.window=target
            return 'Selected '+target['title']+'. Try “read screen”, “screen type Hello” or “scroll down”.'
        w=self.window
        if op=='help' or not w:return 'Click Screen to select Notepad or Bolo practice. Try “read screen” or “screen type Hello”.'
        title=w['title']+'   #'+str(w['pid'])+(' / '+str(w['hwnd']) if 'hwnd' in w else '')
        if op=='inspect':
            if not messagebox.askokcancel('Read accessible text?',title+'\nOnly use non-sensitive windows. The preview stays in local chat.',default='cancel'):return 'Cancelled.'
        if op=='type':
            if not arg.strip() or len(arg)>400 or not arg.isprintable() or re.search(r'password|passcode|credential|api.key|private.key|bank|credit.card|token|secret|पासवर्ड|\bpin\b|otp',arg,re.I):return 'Use short, non-sensitive plain text only.'
        rows=call(**w,op='inspect')
        if op=='inspect':
            rows=sorted(rows,key=lambda x:not x.get('editor'))
            return title+'\n'+('\n'.join(x['kind']+'  '+x['name']+('  '+x['sample'] if x['sample'] else '') for x in rows[:30])[:2500] or 'No supported visible controls.')
        if op=='click':options=[x for x in rows if x['clickable'] and x['name']==arg]
        elif op=='type':
            options=[x for x in rows if x['writable']]
        elif op in ('up','down'):options=[x for x in rows if x['editor']]
        else:return 'Unsupported screen action.'
        if op=='type' and not options and any(x.get('editor') and x.get('sample') for x in rows):return 'The editor contains text. Bolo will not overwrite it. Select an empty document.'
        if not options:return 'No eligible control. Typing needs an empty writable editor. Next and Previous work only in Bolo practice.'
        item=options[0] if len(options)==1 else choose(root,'Choose the target control',options,lambda x:x['name']+'   '+x['id'])
        if not item:return 'Cancelled.'
        action={'click':'Click','type':'Fill empty field','up':'Scroll up','down':'Scroll down'}[op]
        preview=title+'\n'+action+' — '+item['name']+('\n\n'+arg if op=='type' else '')
        if not messagebox.askokcancel('Confirm local control',preview,default='cancel'):return 'Cancelled.'
        call(**w,op=op,id=item['id'],arg=item['name'],before=item['sample'],input=arg if op=='type' else '')
        return 'Requested '+action.lower()+' in '+w['title']+'.'
