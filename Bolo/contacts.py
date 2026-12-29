"""Local, opt-in address book. No cloud/API imports."""
import json,os,re,quopri,unicodedata
from pathlib import Path
import tkinter as tk
from tkinter import messagebox,filedialog
from urllib.parse import quote
from extras import WA

def norm(s):
    return ' '.join(unicodedata.normalize('NFC',s).casefold().split())

def number(s,prefix=''):
    s=re.sub(r'^tel:','',s.strip(),flags=re.I)
    s=re.sub(r'[ ().-]','',s)
    if s.startswith('00'):s='+'+s[2:]
    if not s.startswith('+') and re.fullmatch(r'\+?[1-9][0-9]{0,2}',prefix):
        s='+'+prefix.lstrip('+')+s
    if re.fullmatch(r'\+[1-9][0-9]{7,14}',s):return s[1:]

def good(name):
    return 0<len(name)<=100 and name.isprintable() and bool(name.strip())

def cards(text,prefix=''):
    text=re.sub(r'=\r?\n(?=[A-Fa-f0-9=])','',text)
    text=re.sub(r'\r?\n[ \t]','',text)
    rows=[]
    skipped=0
    for block in re.findall(r'(?ims)^BEGIN:VCARD\s*$(.*?)^END:VCARD\s*$',text):
        fn=n=''
        phones=[]
        for line in block.splitlines():
            key,sep,val=line.partition(':')
            if not sep:continue
            tag=key.split(';')[0].split('.')[-1].upper()
            if 'QUOTED-PRINTABLE' in key.upper():
                val=quopri.decodestring(val.encode()).decode('utf8','replace')
            val=val.replace(r'\,',',').replace(r'\;',';').strip()
            if tag=='FN':fn=val
            if tag=='N':
                fields=val.split(';')
                n=' '.join(x for x in fields[1:3]+fields[:1] if x)
            if tag=='TEL':phones.append(number(val,prefix))
        for phone in phones or [None]:
            if good(fn or n) and phone:rows.append((fn or n,phone))
            else:skipped+=1
    return rows,skipped

def merge(rows,more):
    return sorted({(norm(n),p):(n,p) for n,p in rows+more}.values(),key=lambda r:norm(r[0]))

def matches(rows,name):
    q=norm(name)
    return list({p:(n,p) for n,p in rows if q and (norm(n)==q or norm(n).startswith(q+' '))}.values())

class Book:
    def __init__(self,path=None):
        self.path=path or Path(os.environ['LOCALAPPDATA'])/'Bolo'/'contacts.json'
    def load(self):
        if not self.path.exists():return []
        rows=json.loads(self.path.read_text('utf8'))
        if not isinstance(rows,list):raise ValueError()
        return [(n,p) for n,p in rows if good(n) and number('+'+p)==p]
    def save(self,rows):
        self.path.parent.mkdir(exist_ok=True,parents=True)
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
        tmp.replace(self.path)

def request(s,pending=False):
    raw=s.strip()
    s=s.strip().rstrip('।.!?').strip()
    if pending and norm(s) in ('cancel','never mind','रद्द','रहने दो','cancel karo'):return ('contact_cancel','')
    if re.fullmatch(r'(?:select|choose|open|pick) (?:a )?'+WA+r' (?:contact|chat)|'+WA+r' (?:contact|chat|चैट|कॉन्टैक्ट) (?:select karo|kholo|चुनो|खोलो)',s,re.I):
        return 'contact_ask',''
    s=re.sub(r'^(?:please|can you|could you|जरा|कृपया) +','',s,flags=re.I)
    body=re.fullmatch(r'(?:(?:open|select) +)?'+WA+r' +(?:(?:pe|par|पर|में|me|mein) +)?(.+)',s,re.I)
    if body:
        part=body[1]
        m=re.fullmatch(r'(?:chat with |chat for |open chat with )?(.+?) +(?!$)(?:(?:ki|की|ka|का) +)?(?:chat|चैट)(?: +(?:kholo|khol do|open karo|खोलो|खोल दो|ओपन करो))?',part,re.I)
        if m:return 'contact',(m[1],'')
        m=re.fullmatch(r'(?:open )?chat with (.+)',part,re.I)
        if m:return 'contact',(m[1],'')
        m=re.fullmatch(r'(.+?) +(?:ko|को) +(?:message|मैसेज|संदेश|draft)(?: *: *| +)(.+)',part,re.I)
        if m and not re.match(r'[+0-9]',m[1]):
            return 'contact',(m[1],m[2]+raw[len(raw.rstrip('\u0964.!?')):])
    m=re.fullmatch(r'open (?:a )?(?:chat with (.+?)|(.+?)(?:\'s)? chat) (?:in|on) '+WA,s,re.I)
    if m:return 'contact',(m[1] or m[2],'')
    if pending:return 'contact',(s,'')

def launch(phone,draft):
    if number('+'+phone)!=phone or not re.fullmatch('[1-9][0-9]{7,14}',phone):raise ValueError()
    if draft and (not draft.isprintable() or len(draft)>500):raise ValueError()
    os.startfile('https://wa.me/'+phone+('?text='+quote(draft,safe='') if draft else ''))

def pick(root,rows):
    result=[]
    w=tk.Toplevel(root)
    w.title('Choose the correct WhatsApp number')
    w.transient(root)
    box=tk.Listbox(w,width=52,height=8,exportselection=False)
    box.pack(padx=14,pady=12)
    for name,p in rows:box.insert('end',name+'   +'+p)
    def use():
        if box.curselection():
            result.append(rows[box.curselection()[0]])
            w.destroy()
    tk.Button(w,text='Review selected contact',command=use).pack(pady=8)
    tk.Button(w,text='Cancel',command=w.destroy).pack(pady=4)
    w.grab_set()
    root.wait_window(w)
    return result[0] if result else None

def manage(root,book):
    w=tk.Toplevel(root)
    w.title('Bolo  /  Local contacts')
    w.transient(root)
    tk.Label(w,text='Saved on this PC only  •  Import a phone export or add a name').pack(padx=16,pady=10)
    def field(title):
        f=tk.Frame(w)
        f.pack(fill='x',padx=14,pady=3)
        tk.Label(f,text=title,width=22,anchor='w').pack(side='left')
        e=tk.Entry(f,width=32)
        e.pack(side='right')
        return e
    country=field('Local prefix (e.g. +91)')
    name=field('Name or alias')
    phone=field('Phone with +code')
    bar=tk.Frame(w)
    bar.pack(pady=8)
    query=field('Filter by name')
    box=tk.Listbox(w,width=60,height=10,exportselection=False)
    box.pack(padx=16,pady=12)
    visible=[]
    def refresh(*args):
        visible[:]=[(n,p) for n,p in book.load() if norm(query.get()) in norm(n)]
        box.delete(0,'end')
        for n,p in visible:box.insert('end',n+'    +'+p)
    def action(which):
        try:
            rows=book.load()
            if which=='Add':
                n=name.get().strip()
                p=number(phone.get(),country.get().strip())
                if not good(n) or not p:raise ValueError()
                if not messagebox.askokcancel('Save locally?',n+'    +'+p,parent=w):return
                book.save(merge(rows,[(n,p)]))
                name.delete(0,'end')
                phone.delete(0,'end')
            elif which=='Import VCF':
                path=filedialog.askopenfilename(parent=w,filetypes=[('vCard','*.vcf')])
                if not path:return
                new,skipped=cards(Path(path).read_text('utf-8-sig'),country.get().strip())
                combined=merge(rows,new)
                info=f'{len(combined)-len(rows)} new entries. {skipped} skipped. Check the prefix for local numbers.\n'+'\n'.join(n+'   +'+p for n,p in new[:4])
                if not messagebox.askokcancel('Import into Bolo?',info,parent=w):return
                book.save(combined)
            elif box.curselection():
                item=visible[box.curselection()[0]]
                if not messagebox.askyesno('Remove from Bolo only?',item[0]+'   +'+item[1],parent=w):return
                rows.remove(item)
                book.save(rows)
            query.delete(0,'end')
            refresh()
        except (ValueError,OSError,TypeError):messagebox.showerror('Contacts','Check the name, international number, UTF-8 VCF or local file permissions.',parent=w)
    for label in ['Add','Import VCF','Remove selected']:
        tk.Button(bar,text=label,command=lambda x=label:action(x)).pack(side='left',padx=4)
    query.bind('<KeyRelease>',refresh)
    refresh()
