"""Local-only action grammar. No arbitrary programs, recipients inferred by AI or typing."""
import re, os, subprocess
from pathlib import Path
from urllib.parse import quote

CAM=r'(?:camera|कैमरा|कैमरे|कैमरा ऐप)'
EXP=r'(?:(?:file |फाइल |फ़ाइल )?(?:explorer|एक्सप्लोरर)|files)'
WA=r'(?:whats ?app|व्हाट्सएप|व्हाट्सऐप|वॉट्सऐप|व्हाट्सएप्प)'
VERB=r'(?:open(?: karo| करो)?|launch|start|ओपन(?: करो| कर दो| कीजिए)?|खोलो|खोल दो|खोल दीजिए|khol do|kholo|chalao)'
ROOTS={'desktop':'desktop|डेस्कटॉप','documents':'documents?|डॉक्यूमेंट्स|दस्तावेज़','downloads':'downloads?|डाउनलोड्स|डाउनलोड'}
SPECIAL=('camera','pair','whatsapp','folder','draft')
def opened(s):
    for key,pat in [('camera',CAM),('explorer',EXP),('whatsapp',WA)]:
        if re.fullmatch(r'(?:(?:please|जरा|ज़रा|प्लीज|can you|could you|mere liye|मेरे लिए) +)*(?:'+VERB+' +)?'+pat+'(?: +(?:ko |को )?'+VERB+')?',s,re.I):return key

def pair(s):
    parts=re.split(r' +(?:and|और|aur) +',s.rstrip(' ।.!?'),flags=re.I)
    if len(parts)==2 and {opened(x.strip()) for x in parts}=={'camera','explorer'}:return 'pair',''

def valid_name(name):
    return (0<len(name)<=80 and name==name.strip() and not name.endswith('.') and
            all(ch.isalnum() or ch in ' _-().' or '\u0900'<=ch<='\u097f' for ch in name)
            and not re.match(r'^(?:con|nul|prn|aux|com[0-9¹²³]|lpt[0-9¹²³]) *(?:\.|$)',name,re.I))

def valid(k,v):
    if k in ('camera','pair','whatsapp'):return v==''
    a,sep,b=v.partition(':')
    if not sep:return False
    if k=='folder':return a in ROOTS and valid_name(b)
    if k=='draft':
        return bool((a=='choose' or re.fullmatch('[1-9][0-9]{7,14}',a)) and b.strip() and len(b)<=500 and b.isprintable())
    return False

def parse_extra(s):
    clean=s.rstrip(' ।.!?')
    k=opened(clean)
    if k:return ('open','explorer') if k=='explorer' else (k,'')
    for root,pat in ROOTS.items():
        m=re.fullmatch(r'(?:create|make) (?:a )?(?:new )?folder (?:called |named )?(.+?) (?:in|on) (?:my )?(?:'+pat+')',clean,re.I)
        if not m:m=re.fullmatch(r'(?:'+pat+r') (?:mein|me|pe|par|में|पर) (?:naya |नया )?(.+?) (?:naam ka |नाम का )?(?:folder|फोल्डर|फ़ोल्डर) (?:banao|bana do|बनाओ|बना दो|create karo)',clean,re.I)
        if m:
            name=m[1].strip()
            return ('folder',root+':'+name) if valid_name(name) else ('folder_help','')
    if re.search(r'(?:folder|फोल्डर|फ़ोल्डर)',s,re.I) and re.search(r'create|make|बना|bana',s,re.I):return 'folder_help',''
    w=re.fullmatch(r'(?:(?:draft|write|type) (?:a )?)?'+WA+r' +(.+)',s,re.I)
    if w:
        body=w[1]
        m=re.fullmatch(r'(?:(?:par|pe|पर) +)?(?:(?:draft|message|मैसेज|संदेश|type|write)(?: to)? +)?(choose|selected chat|चैट चुनो|\+?[0-9](?:[ -]?[0-9]){7,14})(?: +(?:ko|को))?(?: +(?:message|मैसेज|संदेश|likho|लिखो|type karo|टाइप करो))?(?: *: *| +)(.+)',body,re.I)
        if m:
            if m[2][0].isdigit() and ':' not in body:return 'draft_help',''
            target=re.sub('[+ -]','',m[1])
            target=target if target.isdigit() else 'choose'
            value=target+':'+m[2].strip()
            if valid('draft',value):return 'draft',value
        return 'draft_help',''

def folder_path(root):
    return Path.home()/root.capitalize()

def preview(k,v):
    a,_,b=v.partition(':')
    if k=='folder':return 'Create a new folder here?\n'+str(folder_path(a)/b)
    if k=='draft':
        target='Choose the recipient yourself in WhatsApp' if a=='choose' else '+'+a
        return ('Open a WhatsApp draft? Nothing is sent automatically.\nThe link shares the draft with WhatsApp and may appear in browser history.\n\n'+target+'\n\n'+b)
    if k=='whatsapp':return 'Open WhatsApp Web?'
    return 'Open Camera'+(' and File Explorer' if k=='pair' else '')+'? The camera preview may activate. Bolo will not take a photo or record.'

def perform_extra(k,v):
    if not valid(k,v):raise ValueError()
    a,_,b=v.partition(':')
    if k=='folder':
        parent=folder_path(a)
        if not parent.is_dir() or parent.resolve()!=parent.absolute():return 'Folder location unavailable or redirected. Nothing created.'
        try:(parent/b).mkdir()
        except FileExistsError:return 'That name already exists. Nothing changed.'
        return 'Created the folder in '+a.title()+'.'
    if k=='whatsapp':
        os.startfile('https://web.whatsapp.com/')
        return 'Opening WhatsApp Web.'
    if k=='draft':
        os.startfile('https://wa.me/'+('' if a=='choose' else a)+'?text='+quote(b,safe=''))
        return 'WhatsApp draft link opened. Verify the chat and message yourself. Nothing sent by Bolo.'
    os.startfile('microsoft.windows.camera:')
    if k=='pair':
        subprocess.Popen([str(Path(os.environ['SystemRoot'])/'explorer.exe')],shell=False)
        return 'Opening Camera and File Explorer.'
    return 'Opening Camera.'
