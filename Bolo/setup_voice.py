import json, subprocess,sys,hashlib,urllib.request
from pathlib import Path
base=Path(__file__).resolve().parent
env=base/'offline_env'
py=env/'Scripts'/'python.exe'
if not py.exists():subprocess.check_call([sys.executable,'-m','venv',str(env)])
subprocess.check_call([str(py),'-m','pip','install','--disable-pip-version-check','--timeout','120','faster-whisper==1.2.1'])
directory=base/'model'
directory.mkdir(exist_ok=True)
repo='Systran/faster-whisper-small'
with urllib.request.urlopen('https://huggingface.co/api/models/'+repo+'?blobs=true',timeout=60) as r:
    meta=json.load(r)
for name in ['config.json','tokenizer.json','vocabulary.txt','model.bin']:
    entry=next(x for x in meta['siblings'] if x['rfilename']==name)
    target=directory/name
    part=directory/(name+'.part')
    size=entry['size']
    def verified(p):
        if not p.exists() or p.stat().st_size!=size:return False
        if 'lfs' not in entry:return True
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
        return h.hexdigest()==entry['lfs']['sha256']
    if verified(target):continue
    url='https://huggingface.co/'+repo+'/resolve/'+meta['sha']+'/'+name
    if not verified(part):
        subprocess.check_call(['curl.exe','-fL','--retry','3','--speed-limit','512','--speed-time','240',url,'-o',str(part)])
    if not verified(part):raise RuntimeError('Incomplete file '+name+'. Run setup again.')
    part.replace(target)
subprocess.check_call([str(py),'-I',str(base/'recognize.py'),'check'])
print('Offline speech ready. Reopen Bolo and click Offline mic.')
