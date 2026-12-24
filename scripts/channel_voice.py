"""Offline English speech worker. Run in .turbo via channel.py."""
import hashlib
import json
import sys
import os, random
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
import torch
from chatterbox.tts_turbo import ChatterboxTurboTTS
ROOT=Path(__file__).resolve().parents[1]

def synthesize(plans):
    torch.set_num_threads(4)
    model = None
    current = None
    for plan in plans:
        data = json.loads(plan.read_text(encoding='utf8'))
        style=data.get('narrator','default')
        if style not in ('default','M1','M3','M5'):
            raise ValueError('Use a local synthetic narrator')
        ref=ROOT/'local'/'narrator'/(style+'.wav') if style!='default' else ROOT/'models/chatterbox-turbo/conds.pt'
        profile=hashlib.sha256(ref.read_bytes()).hexdigest()
        if data['language'] != 'en':
            raise ValueError('Only English narration is enabled')
        folder = ROOT/'renders'/'channel'/plan.parent.name/'takes'
        folder.mkdir(parents=True, exist_ok=True)
        for i, shot in enumerate(data['shots']):
            text = shot.get('say') or ' '.join(s.strip() for s in shot['line'].split('|'))
            seed, temp = shot.get('seed', 421+i), shot.get('temp', .73)
            key = json.dumps([profile, text, seed, temp, 'turbo-en-v1'])
            if shot.get('take'):
                src = plan.parent/(shot['take']+'.wav')
                if src.resolve().parent != plan.parent.resolve():
                    raise ValueError("Use a take in the episode directory")
                (folder/f'{i:02}.key').unlink(missing_ok=True)
                (folder/f'{i:02}.wav').write_bytes(src.read_bytes())
                continue
            target = folder/f'{i:02}.wav'
            stamp = target.with_suffix('.key')
            if target.exists() and stamp.exists() and stamp.read_text()==key:
                continue
            if model is None:
                device = 'cuda' if torch.cuda.is_available() else 'cpu'
                model = ChatterboxTurboTTS.from_local(ROOT/'models'/'chatterbox-turbo',device)
                original=model.conds
            if current!=profile:
                if style=='default':
                    model.conds=original
                else:
                    model.prepare_conditionals(str(ref))
                current=profile
            random.seed(seed)
            np.random.seed(seed)
            torch.manual_seed(seed)
            with torch.inference_mode():
                a = model.generate(text,temperature=temp,top_p=.94).flatten().cpu().numpy()
            sr = model.sr
            nz = np.flatnonzero(abs(a)>.008)
            if not len(nz) or nz[-1]-nz[0]<.2*sr or not np.isfinite(a).all():
                raise ValueError(f'Bad voice take for {text}')
            a = a[max(0,nz[0]-round(sr*.048)):nz[-1]+round(sr*.075)].copy()
            a[:100] *= np.linspace(0,1,100)
            a[-100:] *= np.linspace(1,0,100)
            level = pyln.Meter(sr).integrated_loudness(np.pad(a, (0,max(0,sr//2-len(a)))))
            a *= min(10**((-17-level)/20), .91/max(abs(a)))
            stamp.unlink(missing_ok=True)
            sf.write(target,a,sr)
            stamp.write_text(key)
            print(plan.parent.name,i, round(len(a)/sr,2),text,flush=True)

if __name__ == '__main__':
    from pathlib import Path
    synthesize([Path(p) for p in sys.argv[1:]])
