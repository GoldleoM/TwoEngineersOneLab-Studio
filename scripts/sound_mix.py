"""Mix already licensed interface/impact recordings with the aligned speech."""
import json
from functools import lru_cache
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

@lru_cache(None)
def clip(name):
    a,sr=sf.read(Path(__file__).resolve().parents[1]/'assets/sfx'/(name+'.ogg'),always_2d=True)
    mono=resample_poly(a.mean(axis=1),48000,sr)
    return mono/max(1e-6,np.max(abs(mono)))

def mix_voice(out,voice,sr,unused,shots):
    v=resample_poly(voice,48000,sr)
    fx=np.zeros((len(v),2))
    log=[]
    for i,s in enumerate(shots):
        for cue,name in s['fx']:
            when=s['start']+s['cues'][cue]
            a=round(when*48000)
            y=clip(name)[:len(v)-a]
            pan=.18*(-1)**i
            fx[a:a+len(y)]+=y[:,None]*np.sqrt([1-pan,1+pan])*.125
            log.append(dict(time=round(when,3),sound=name))
    fx[-1440:]*=np.linspace(1,0,min(len(fx),1440))[:,None]
    sf.write(out/'mix.wav',.88*np.tanh(1.38*(v[:,None]+fx)),48000)
    sf.write(out/'effects.wav',fx,48000)
    (out/'effects.json').write_text(json.dumps(log,indent=2))
