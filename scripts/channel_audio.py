"""Align English caption groups to the actual audio. Keep uncertain transcriptions for review."""
import hashlib, json, re, subprocess, statistics
from imageio_ffmpeg import get_ffmpeg_exe
from difflib import SequenceMatcher
from functools import lru_cache
import numpy as np
import soundfile as sf
from pathlib import Path
from sound_mix import mix_voice

@lru_cache(None)
def recognizer():
    from faster_whisper import WhisperModel
    return WhisperModel(str(Path(__file__).resolve().parents[1]/'models/whisper'),device='cpu',compute_type='int8',local_files_only=True,cpu_threads=4)

def words(text):
    return re.findall("[a-z0-9]+",text.lower().replace("'",'').replace("’",''))

def align(path,groups,length):
    cache = path.with_suffix('.alignment.json')
    key = hashlib.sha256(path.read_bytes()).hexdigest()
    data = json.loads(cache.read_text()) if cache.exists() else {}
    if data.get('key') != key:
        segments,_ = recognizer().transcribe(str(path),language='en',word_timestamps=True,
            temperature=0,beam_size=3,condition_on_previous_text=False,max_new_tokens=120)
        data = dict(key=key,heard=[[w.start,w.end,w.word.strip()] for seg in segments for w in seg.words])
        cache.write_text(json.dumps(data))
    heard = [(term,start) for start,_,phrase in data['heard'] for term in words(phrase)]
    script = [w for block in groups for w in words(block)]
    matcher = SequenceMatcher(None,script,[w for w,t in heard],autojunk=False)
    anchors = {i+k:heard[j+k][1] for i,j,n in matcher.get_matching_blocks() for k in range(n)}
    anchors.update({0:0,len(script):length})
    indices = sorted(anchors)
    points = np.cumsum([0]+[len(words(g)) for g in groups])
    edges = np.interp(points,indices,[anchors[k] for k in indices]).tolist()
    if length < .30*len(groups):
        raise ValueError(f'Combine caption groups in {path.name}')
    for i in range(1,len(groups)):
        edges[i] = max(edges[i-1]+.30,min(edges[i],length-.30*(len(groups)-i)))
    log = dict(heard=' '.join(w for _,_,w in data['heard']),match=round(matcher.ratio(),3))
    return edges,log

def stamp(t):
    s,ms = divmod(round(t*1000),1000)
    m,s = divmod(s,60)
    return f'{m//60:02d}:{m%60:02d}:{s:02d},{ms:03d}'

def paced(take,sr,groups,gap,wpm,delivery='paced'):
    # Keep intentional breaths. Reduce fast deliveries without pitch shifting.
    floors=[max(1.04,len(g)/18) for g in groups]
    if delivery=='native':
        return take,floors
    desired=max(sum(len(g.split()) for g in groups)*60/wpm-gap,
                sum(floors)-min(gap,.31))
    tempo=max(.79,min(1.,len(take)/sr/max(.1,desired)))
    if tempo<.986:
        raw=subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-f','f32le','-ar',str(sr),
            '-ac','1','-i','pipe:0','-af',f'atempo={tempo:.6f}','-f','f32le','pipe:1'],
            input=take.astype('<f4').tobytes(),stdout=subprocess.PIPE,check=True).stdout
        take=np.frombuffer(raw,dtype='<f4').astype(float)
    return take,floors

def fit_edges(edges,seconds,floors):
    result=[0.]
    ratio=min(1.,seconds/sum(floors))
    mins=[ratio*x for x in floors]
    for i in range(1,len(floors)):
        result.append(max(result[-1]+mins[i-1],min(edges[i],seconds-sum(mins[i:]))))
    return result+[seconds]

def assemble(plan,out):
    sr = 24000
    caps, audio, shots, checks = [],[],[],[]
    pos = 0
    for i,shot in enumerate(plan['shots']):
        f = out/'takes'/f'{i:02}.wav'
        take,rate = sf.read(f)
        if rate!=sr or take.ndim!=1:
            raise ValueError(f'Unexpected audio format {f}')
        start = pos/sr
        gap = round(sr*shot['gap'])
        groups = [g.strip() for g in shot['line'].split('|')]
        edges,log = align(f,groups,len(take)/sr)
        original=len(take)
        take,floors=paced(take,sr,groups,gap/sr,shot.get('wpm',plan.get('wpm',142)),plan.get('delivery','paced'))
        wanted=[e*len(take)/original for e in edges]
        edges=fit_edges(wanted,len(take)/sr+min(gap/sr-.015,.34),floors)
        log['alignment_shift']=round(max([abs(a-b) for a,b in zip(edges[:-1],wanted)]),3)
        checks.append(log)
        for j,phrase in enumerate(groups):
            caps.append([start+edges[j],start+edges[j+1],phrase,j==len(groups)-1])
        audio.extend([take,np.zeros(gap)])
        pos += len(take)+gap
        punch=shot.get('punch')
        shots.append(dict(scene=shot['scene'],label=shot.get('label',''),nodes=shot.get('nodes',[]),
            beat=shot.get('beat',''),pose=shot.get('pose','smile'),fx=shot.get('fx',[]),props=shot.get('props',{}),start=start,end=pos/sr,cues=edges[:-1],
            punch=[edges[punch[0]],*punch[1:]] if punch else None))
    voice = np.concatenate(audio)
    sf.write(out/'voice.wav',voice,sr)
    rates=[len(s)/(b-a) for a,b,s,_ in caps]
    pace=dict(wpm=round(sum(len(s.split()) for a,b,s,_ in caps)*60*sr/pos,1),
        median_caption=round(statistics.median(b-a for a,b,*_ in caps),2),
        min_caption=round(min(b-a for a,b,*_ in caps),2),max_cps=round(max(rates),1),
        quick=[i+1 for i,(a,b,s,_) in enumerate(caps) if b-a<.95 or len(s)/(b-a)>20.01],
        jump_cuts=sum(bool(s['punch']) for s in shots))
    cuts = dict(shots=shots,caps=caps,duration=pos/sr,checks=checks,pace=pace)
    print(out.name,round(pos/sr,2),pace,flush=True)
    (out/'edit.json').write_text(json.dumps(cuts,indent=2))
    (out/'English.srt').write_text(''.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{line}\n\n'
        for i,(a,b,line,_) in enumerate(caps)),encoding='utf8')
    mix_voice(out,voice,sr,None,shots=shots)
    return cuts
