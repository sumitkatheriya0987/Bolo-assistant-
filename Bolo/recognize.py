"""Isolated offline recognizer. stdin = WAV, stdout = UTF-8 transcript."""
import os,sys,io,base64,json
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
from faster_whisper import WhisperModel
model=WhisperModel(str(Path(__file__).resolve().parent/'model'),device='cpu',
                   compute_type='int8',cpu_threads=4,local_files_only=True)
language=sys.argv[1]
if language=='check':sys.exit(0)
hint='कंप्यूटर कमांड: समय बताओ। कैलकुलेटर खोलो। कैमरा खोलो। नोटपैड ओपन करो। फाइल एक्सप्लोरर खोलो। गूगल पर सर्च करो।'
def decode(audio,language):
    segments,info=model.transcribe(io.BytesIO(audio),language=None if language=='auto' else language,
        initial_prompt=hint if language=='hi' else None,beam_size=3,condition_on_previous_text=False,temperature=0)
    if language=='auto' and info.language not in ('en','hi'):
        segments,_=model.transcribe(io.BytesIO(audio),language='hi',initial_prompt=hint,beam_size=3,temperature=0)
    text=' '.join(s.text.strip() for s in segments if s.no_speech_prob<.85 and s.avg_logprob>-1.1).strip()
    return text.replace(', खोलो',' खोलो').replace(', बताओ',' बताओ')

def respond(line):
    lang,encoded=json.loads(line)
    return decode(base64.b64decode(encoded),lang)

if language=='worker':
    while True:
        line=sys.stdin.buffer.readline()
        if not line:break
        output=respond(line)
        del line
        print(json.dumps(output),flush=True)
        del output
else:
    sys.stdout.buffer.write(decode(sys.stdin.buffer.read(),language).encode('utf8'))
