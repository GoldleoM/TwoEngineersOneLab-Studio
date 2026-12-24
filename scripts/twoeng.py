"""Launch only the dedicated Brave profile, by its current display name."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

DESTINATIONS={'youtube':'https://studio.youtube.com/','instagram':'https://www.instagram.com/'}

def resolve():
    local=Path(os.environ['LOCALAPPDATA'])/'BraveSoftware'/'Brave-Browser'
    info=json.loads((local/'User Data'/'Local State').read_text(encoding='utf8'))['profile']['info_cache']
    matches=[k for k,v in info.items() if v.get('name')=='TwoEng']
    if len(matches)!=1 or not re.fullmatch(r'Default|Profile [0-9]+',matches[0]):
        raise SystemExit('Expected exactly one TwoEng profile. No browser was opened.')
    if not (local/'User Data'/matches[0]).is_dir():
        raise SystemExit('Missing TwoEng profile directory')
    candidates=[local,Path(os.environ['ProgramFiles'])/'BraveSoftware'/'Brave-Browser']
    for base in candidates:
        exe=base/'Application'/'brave.exe'
        if exe.is_file():
            return exe,matches[0]
    raise SystemExit('Brave executable not found')

def launch(destination):
    exe,profile=resolve()
    subprocess.Popen([str(exe),'--profile-directory='+profile,'--new-window',DESTINATIONS[destination]])

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('destination',choices=['check',*DESTINATIONS])
    args=parser.parse_args()
    if args.destination=='check':
        resolve()
    else:
        launch(args.destination)
    print('TwoEng profile located. Verify the active account on the site before channel actions.')
