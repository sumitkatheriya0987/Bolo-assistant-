"""Resolve only direct, ordinary files in the standard Downloads directory."""
from pathlib import Path
import os,re,stat,unicodedata

VIDEO={'.mp4','.m4v','.mkv','.webm','.avi','.mov','.wmv'}
DOC={'.pdf','.txt','.docx','.xlsx','.pptx','.odt','.ods','.odp'}
TYPES={'file':VIDEO|DOC,'document':DOC,'video':VIDEO,'pdf':{'.pdf'}}
PLACE=r'(?:(?:my|मेरे|मेरी|mere) +)?(?:downloads?|डाउनलोड्स|डाउनलोड)(?: +(?:folder|फोल्डर|फ़ोल्डर))?'
VERB=r'(?:open(?: karo| kar do)?|play(?: karo| kar do)?|show(?: me)?|kholo|khol do|chalao|chala do|चला दो|चलाओ|खोलो|खोल दो|खोल दीजिए|ओपन करो|ओपन कर दो|प्ले करो)'
LABEL=r'(?:videos?|वीडियो|documents?|डॉक्यूमेंट|दस्तावेज़|दस्तावेज|file|फाइल|फ़ाइल|pdf|पीडीएफ)'
HELP='Include the name of a video or document. Try “open Project Report.pdf from Downloads”.'
def valid(value):
    if not isinstance(value,str):return False
    kind,sep,name=value.partition(':')
    return bool(kind in TYPES and sep and 0<len(name)<=255 and name.isprintable()
        and name==name.strip(' .') and '..' not in name and not re.search(r'[\\/:*?"<>|;&]',name)
        and not re.match(r'^(?:con|nul|prn|aux|com[0-9¹²³]|lpt[0-9¹²³]) *(?:\.|$)',name,re.I)
        and ('.' not in name or Path(name).suffix.lower() in TYPES[kind]))

def request(s):
    s=s.rstrip('?!। ').removesuffix('.').strip()
    if not re.search(r'(?<!\w)'+PLACE+r'(?!\w)',s,re.I):return
    folder_verb=r'(?:open|show me|show|open karo|open kar do|kholo|khol do|खोलो|खोल दो|खोल दीजिए|ओपन करो|ओपन कर दो)'
    if re.fullmatch(r'(?:'+folder_verb+' +)?'+PLACE+r'(?: +(?:ko |को )?'+folder_verb+')?',s,re.I):
        return 'open','downloads'
    where=r'(?:in|from|inside|under|में से|में|से|mein se|me se|me|mein|se|की|का|ki|ka)'
    forms=[VERB+' +(.+?) +'+where+' +'+PLACE,
           PLACE+' +'+where+r' +(?:jo |जो )?(.+?) +(?:ko |को )?'+VERB,
           PLACE+' +'+where+' +'+VERB+' +(.+)',
           r'(.+?) +'+where+' +'+PLACE+' +'+VERB,
           VERB+' +'+PLACE+' +'+where+' +(.+)']
    for pat in forms:
        m=re.fullmatch(pat,s,re.I)
        if m:break
    else:
        if re.search(r'(?:^| +)'+VERB+r'(?: +|$)',s,re.I):return 'download_help',''
        return
    name=m[1].strip()
    kind='file'
    if re.fullmatch(r'(?:the |a )?'+LABEL,name,re.I):return 'download_help',''
    label=re.fullmatch(r'(?:the |a )?('+LABEL+r') +(?:called |named )?(.+?)|(.+?) +(?:naam ka |naam ki |नाम का |नाम की )?('+LABEL+')',name,re.I)
    if label:
        name=(label[2] or label[3]).strip()
        word=(label[1] or label[4]).casefold()
        if word in ('video','videos','वीडियो'):kind='video'
        elif word in ('pdf','पीडीएफ'):kind='pdf'
        elif word not in ('file','फाइल','फ़ाइल'):kind='document'
    if re.search(r'(?:^| )(?:play|चलाओ|chalao|प्ले करो)(?: |$)',s,re.I) and kind=='file':kind='video'
    if not key(name):return 'download_help',''
    if name.startswith('"') and name.endswith('"'):name=name[1:-1]
    value=kind+':'+name
    return ('download',value) if valid(value) else ('download_help','')

def key(s):
    return re.sub(r'[ _-]+',' ',unicodedata.normalize('NFC',s).casefold()).strip()

def regular(p,root):
    try:
        info=p.lstat()
        return (stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
            not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT and
            p.resolve(strict=True).parent==root and valid('file:'+p.name))
    except OSError:return False

def find(value):
    if not valid(value):raise ValueError()
    kind,name=value.split(':',1)
    root=Path.home()/'Downloads'
    if (root.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT or
        root.resolve(strict=True)!=root or not root.is_dir()):raise OSError()
    hits=[]
    for p in root.iterdir():
        if p.suffix.lower() not in TYPES[kind]:continue
        if '.' in name:
            if p.name.casefold()!=name.casefold():continue
        elif key(p.stem)!=key(name):continue
        if regular(p,root):hits.append(p)
    return sorted(hits,key=lambda p:p.name.lower())

def launch(value):
    hits=find(value)
    if not hits:return 'No supported file matched in Downloads. Check the exact name and extension.'
    if len(hits)>1:return 'Multiple matches. Repeat with the exact filename including extension.'
    p=hits[0]
    if not regular(p,p.parent):raise OSError()
    os.startfile(str(p),'open')
    return 'Opening the file from Downloads.'

