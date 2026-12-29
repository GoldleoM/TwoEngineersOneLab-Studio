"""Run from a clone with Python 3.9+ and a coding agent. No account needed."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
WIN = sys.platform == 'win32'
PY = 'Scripts/python.exe' if WIN else 'bin/python'
MAIN = ROOT/'.venv'/PY
TTS = ROOT/'.turbo'/PY
STAMP = ROOT/'.venv/ready.json'

def run(*args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)

def uv():
    found = shutil.which('uv')
    if found:
        return found
    folder = ROOT/'.bootstrap'
    exe = folder/('Scripts/uv.exe' if WIN else 'bin/uv')
    if not exe.exists():
        venv.create(folder, with_pip=True)
        run(folder/PY, '-m', 'pip', 'install', 'uv==0.14.0')
    return exe

def fingerprint():
    files = ['requirements.txt','voice.txt','models.json','studio.py','scripts/models.py']
    return hashlib.sha256(b''.join((ROOT/x).read_bytes() for x in files)).hexdigest()

def setup(backend):
    if backend not in ('cpu','cu124'):
        raise SystemExit('Use setup or setup --cuda')
    tool = uv()
    STAMP.unlink(missing_ok=True)
    for py,req in [(MAIN,'requirements.txt'), (TTS,'voice.txt')]:
        if not py.is_file():
            run(tool,'venv','--python','3.11',py.parents[1])
        cmd = [tool,'pip','install','--python',py,'-r',req]
        if py == TTS:
            cmd.extend(['--torch-backend',backend])
            pinned='2.6.0'+('+'+backend if sys.platform!='darwin' else '')
            cmd.extend(['torch=='+pinned,'torchaudio=='+pinned])
        run(*cmd)
    run(MAIN,'scripts/models.py')
    run(MAIN,'-c','import faster_whisper,skia,av,soundfile,imageio_ffmpeg,scipy,PIL')
    run(TTS,'-c','from chatterbox.tts_turbo import ChatterboxTurboTTS; import torch; print("Speech device", "CUDA" if torch.cuda.is_available() else "CPU")')
    STAMP.write_text(json.dumps(dict(backend=backend,key=fingerprint())))
    print('Setup complete. Local generation is ready.')

def account_tools():
    """Set up just the publishing runtime, even on a PC without the video models."""
    marker = ROOT/'.venv/accounts-ready'
    version = hashlib.sha256((ROOT/'accounts.txt').read_bytes()).hexdigest()
    if MAIN.is_file() and marker.is_file() and marker.read_text()==version:
        return
    tool = uv()
    if not MAIN.is_file():
        run(tool,'venv','--python','3.11',MAIN.parents[1])
    run(tool,'pip','install','--python',MAIN,'-r','accounts.txt')
    marker.write_text(version)

def main(args):
    os.chdir(ROOT)
    os.environ.update(PYTHONUTF8='1', PYTHONNOUSERSITE='1')
    os.environ.pop('PYTHONPATH',None)
    if not args or args[0] in ('-h','--help','help'):
        print('python studio.py setup [--cuda] | demo | status | ideas | times | new SLUG | check SLUG | preview SLUG | build SLUG | review SLUG | audition SLUG | doctor | accounts | upload --help | test')
        return
    action=args[0]
    if action=='times':
        # Read-only, standard library only. Works before setup on an upload-only PC.
        sys.path.insert(0,str(ROOT/'scripts'))
        from channel_learning import upload_times
        for note in upload_times(ROOT):
            print(note)
        return
    if action in ('accounts','upload'):
        account_tools()
        if action=='accounts':
            if len(args)>1:
                raise SystemExit('Use python studio.py accounts for local setup. Read ACCOUNTS.md for login.')
            return run(MAIN,'scripts/channel_accounts.py')
        return run(MAIN,'scripts/uploader.py',*args[1:])
    if action=='setup':
        if args[1:] not in ([],['--cuda']):raise SystemExit('Use setup or setup --cuda')
        return setup('cu124' if '--cuda' in args else 'cpu')
    if action not in ('status','ideas','new','check','preview','build','review','audition','demo','doctor','accounts','test','inventory'):
        raise SystemExit('Unknown command. Run python studio.py help')
    state=json.loads(STAMP.read_text()) if STAMP.exists() else {}
    missing=any(not (ROOT/'models'/key/name).is_file() for key,spec in
                json.loads((ROOT/'models.json').read_text()).items() for name in spec['files'])
    if not (MAIN.is_file() and TTS.is_file()) or missing or state.get('key')!=fingerprint():
        setup(state.get('backend','cpu'))
    if action=='doctor':
        run(MAIN,'scripts/models.py','--verify')
        run(MAIN,'scripts/channel.py','status')
        return
    if action=='test':
        account_tools()
        os.environ['PYTHONPATH']=str(ROOT/'scripts')
        return run(MAIN,'-m','unittest','discover','-s','tests')
    if action=='demo':
        dest=ROOT/'episodes/000-demo/episode.json'
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and dest.read_bytes()!=Path('examples/episode.json').read_bytes():
            raise SystemExit('000-demo has local edits. Use another slug or move the local demo first.')
        shutil.copyfile('examples/episode.json',dest)
        args=['build','000-demo']
    run(MAIN,'scripts/channel.py',*args)
    if args[0]=='build':
        for slug in args[1:]:
            print(ROOT/'renders/channel'/slug/'TwoEngineersOneLab.mp4')

if __name__=='__main__':
    try:main(sys.argv[1:])
    except subprocess.CalledProcessError as exc:sys.exit(exc.returncode)
