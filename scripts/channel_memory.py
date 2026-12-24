"""Preserve each reviewed plan and master. Suggest follow-ups from previous episodes."""
from pathlib import Path
from difflib import SequenceMatcher
import csv, json, re, shutil, tempfile
import channel_learning as learning

def read(p):
    return json.loads(p.read_text(encoding='utf8'))

def remember(p,out):
    review=read(out/'review.json')
    parent=p.parent/'history'
    parent.mkdir(exist_ok=True)
    target=parent/review['review_id'][:12]
    if target.is_dir():return
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        stage=Path(temp)/'revision'
        stage.mkdir()
        shutil.copy2(p,stage)
        for name in ('scene.py','STORY.md','research.json'):
            if (p.parent/name).is_file():shutil.copy2(p.parent/name,stage)
        for name in [*review['files'],'review.json','effects.json','mix.wav','effects.wav']:
            if (out/name).is_file():shutil.copy2(out/name,stage)
        if (out/'takes').is_dir():shutil.copytree(out/'takes',stage/'takes')
        for shot in read(p)['shots']:
            if shot.get('take'):shutil.copy2(p.parent/(shot['take']+'.wav'),stage)
        stage.rename(target)

def tokens(s):
    return re.findall('[a-z0-9]+',s.lower())

def near(a,b):
    return bool(a and b) and SequenceMatcher(None,tokens(a),tokens(b)).ratio()>=.80

def catalog(root):
    ep=root/'episodes'
    library=[]
    for folder in sorted(ep.iterdir()):
        if not folder.is_dir():continue
        p=folder/'episode.json'
        if not p.is_file():
            if (folder/'post.json').exists():
                library.append(dict(id=folder.name,stage='test',title=read(folder/'post.json')['youtube']['title'],
                    question='Why does the light stay off?',hook='A bulb puzzle with an unplugged board',revisions=[],followups=[]))
            continue
        d=read(p)
        revisions=[]
        for f in sorted((folder/'history').glob('*/episode.json')):
            old=read(f)
            revisions.append(dict(id=f.parent.name,title=old['title'],question=old['question'],
                hook=old['shots'][0]['line'],source=f.relative_to(root).as_posix()))
        library.append(dict(id=folder.name,stage=d.get('stage','test'),title=d['title'],question=d['question'],
            hook=d['shots'][0]['line'],revisions=revisions,followups=d.get('followups',[]),
            hypothesis=d['hypothesis'],topic_parent=d.get('topic_parent'),narrator=d.get('narrator','M1')))
    return library

def ideas(root,library):
    candidates=list(learning.candidates(root))
    viewer=[x for x in candidates if 'brief' not in x]
    research=[x for x in candidates if 'brief' in x]
    if (root/'metrics.csv').is_file():
        with (root/'metrics.csv').open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                if row.get('viewer_question'):
                    viewer.append(dict(parent=row['episode'],idea=row['viewer_question'],kind='Viewer question'))
    followups=[dict(parent=e['id'],idea=s,kind='Follow-up') for e in library for s in e['followups']]
    done=[x[k] for item in library for x in [item,*item['revisions']] for k in ['question','title']]
    queue=[]
    for item in viewer+research+followups:
        idea=item['idea']
        variants=[idea]
        related=item.get('brief',{}).get('related_question')
        if related:variants.append(related)
        if not any(near(q,prior) for prior in done for q in variants):
            queue.append(item)
            done.extend(variants)
    return queue

def publish_index(root):
    library=catalog(root)
    queue=ideas(root,library)
    data=dict(episodes=library,next_ideas=queue)
    (root/'episodes'/'library.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    if (root/'metrics.csv').exists():learning.write_brief(root,queue)
    return data

def inventory(root):
    # Only generated working files. Nothing here removes files or guesses at user assets.
    rows=[]
    experiments={p.parent.name for p in (root/'episodes').glob('*/episode.json')
                 if read(p).get('stage')=='test'}
    for folder in (root/'renders').iterdir():
        if not folder.is_dir():continue
        for f in folder.rglob('*'):
            if not f.is_file() or f.is_symlink():continue
            if folder.name=='channel' and len(f.relative_to(folder).parts)>1:
                slug=f.relative_to(folder).parts[0]
                if slug not in experiments:continue
            if (re.fullmatch(r'section_?\d+\.mp4',f.name) or f.name in ('silent.mp4','cuts.txt','legacy-preview.jpg','voice-run.log')
                or (folder.name=='channel' and f.parent.name=='takes' and f.name.endswith('.alignment.json'))):
                if any(x.startswith('tmp') for x in f.relative_to(folder).parts):continue
                rows.append(dict(file=f.relative_to(root).as_posix(),bytes=f.stat().st_size))
    return rows
