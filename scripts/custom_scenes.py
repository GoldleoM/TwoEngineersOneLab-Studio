"""Example bespoke cutaway. Extend this dispatcher with original subjects."""
from math import sin
from functools import lru_cache
from pathlib import Path
import re
import runpy
from pilot import rr, el, glow, txt, ease, ivory, ink, aqua, coral, gold

@lru_cache(None)
def episode_art(slug):
    if not re.fullmatch(r'[0-9]{3}-[a-z0-9]+(?:-[a-z0-9]+)*',slug):
        raise ValueError('Invalid local art folder')
    root=Path(__file__).resolve().parents[1]/'episodes'
    art=root/slug/'scene.py'
    if art.resolve()!=art:
        raise ValueError('Use a regular episode file for scene.py')
    return runpy.run_path(str(art))['draw']

def draw(shot, now, t, u):
    if 'module' in shot['props']:
        return episode_art(shot['props']['module'])(shot,now,t,u)
    bits = shot['props'].get('bits', 3)
    if bits not in (2,3,4):
        raise ValueError('Use two to four lamps')
    count = min(2**bits-1, int(u*2**bits/.91))
    y = 545+9*sin(t*3)
    rr(57,y-155,606,310,50,'312A52',9,ink)
    rr(65,y-164,590,305,44,'59468C',7,ink)
    for i in range(bits):
        x = 360+(i-(bits-1)/2)*(548/bits)
        state = (count >> (bits-i-1)) & 1
        el(x,y-37,57,57,ink)
        el(x,y-37,48,48,aqua if state else '322A4F')
        if state:
            glow(x,y-37,105,aqua,.72)
        el(x-15,y-54,10,8,ivory if state else '524977')
        txt(x,y+76,str(state),59,ivory,0,1)
    txt(360,810,str(count),115,gold,10)
