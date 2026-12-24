"""Install pinned public files with resume and digest verification."""
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def fetch(url,target,expected):
    partial=target.with_suffix(target.suffix+'.partial')
    for attempt in range(4):
        size=partial.stat().st_size if partial.is_file() else 0
        try:
            if size and digest(partial)==expected:
                partial.replace(target)
                return
            request=Request(url,headers={'Range':f'bytes={size}-'} if size else {})
            with urlopen(request,timeout=100) as response:
                append=response.status==206 and response.headers.get('Content-Range','').startswith(f'bytes {size}-')
                with partial.open('ab' if append else 'wb') as dest:
                    count=size if append else 0
                    while chunk:=response.read(1024*1024):
                        dest.write(chunk)
                        count+=len(chunk)
                        if count%(64*1024*1024)==0:
                            print(target.name,count//1048576,'MiB',flush=True)
            if digest(partial)!=expected:
                if not response.headers.get('Content-Length') or count>=int(response.headers['Content-Length'])+(size if append else 0):
                    partial.unlink(missing_ok=True)
                raise OSError('Download incomplete or SHA-256 mismatch')
            partial.replace(target)
            return
        except OSError as error:
            if getattr(error,'code',0)==416:partial.unlink(missing_ok=True)
            if attempt==3:raise SystemExit(f'{target.name} failed. {error}. Run setup again.')
            time.sleep(2**attempt)

def install(verify):
    for key,spec in json.loads((ROOT/'models.json').read_text()).items():
        folder=ROOT/'models'/key
        folder.mkdir(parents=True,exist_ok=True)
        for name,expected in spec['files'].items():
            dest=folder/name
            if dest.is_file() and digest(dest)==expected:continue
            if verify:raise SystemExit('Missing or modified model. Run setup again for '+name)
            print('Downloading',name,flush=True)
            fetch(f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{name}",dest,expected)
        print('Verified',key,flush=True)

if __name__=='__main__':install('--verify' in sys.argv)
