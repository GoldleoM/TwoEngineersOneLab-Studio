"""TwoEngineersOneLab local workflow. Nothing here uploads or publishes."""
import argparse
import hashlib
import json
from html import escape
from datetime import datetime
from pathlib import Path
import re
import subprocess
import time
import channel_learning as learning
import sys
from channel_metrics import PLATFORMS, summary
import channel_memory as memory
import channel_accounts

ROOT=Path(__file__).resolve().parents[1]
EP=ROOT/'episodes'
OUT=ROOT/'renders'/'channel'
MOVIE='TwoEngineersOneLab.mp4'
FILES=[MOVIE,'English.srt','edit.json','voice.wav','storyboard.jpg','cover.jpg']
MEDIA_KEYS=['language','shots','wpm','narrator','delivery']

def release_records(slug):
    folder=ROOT/'releases'/slug
    return [p for platform in PLATFORMS for p in folder.glob('*/'+platform+'.json')]

def save(file,obj):
    file.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

def read(file):
    return json.loads(file.read_text(encoding='utf8'))

def plans():
    return {p.parent.name:p for p in sorted(EP.glob('*/episode.json'))}

def digest(file):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def profiles():
    return ['default']+[k for k in ('M1','M3','M5') if (ROOT/'local/narrator'/(k+'.wav')).is_file()]

def media_id(plan,p):
    parts=[plan.get(k) for k in MEDIA_KEYS+['cover_second']]
    files=[ROOT/'scripts'/(x+'.py') for x in ('channel_audio','channel_voice','channel_render',
        'channel_art','channel_scenes','mirror_stage','pilot','sound_mix')]
    if any(s['scene']=='custom' for s in plan['shots']):
        files.append(ROOT/'scripts/custom_scenes.py')
        if any('module' in s.get('props',{}) for s in plan['shots']):
            files.append(p.parent/'scene.py')
    files.extend([ROOT/'assets/hosts/hosts_v1.py',ROOT/'models.json'])
    files.extend(sorted((ROOT/'assets/sfx').glob('*.ogg')))
    if plan['narrator']!='default':files.append(ROOT/'local/narrator'/(plan['narrator']+'.wav'))
    for shot in plan['shots']:
        if shot.get('take'):files.append(p.parent/(shot['take']+'.wav'))
    parts.extend(digest(f) for f in files)
    return hashlib.sha256(json.dumps(parts,sort_keys=True).encode()).hexdigest()

def validate(data,p):
    from channel_art import SCENES
    if not re.fullmatch(r'[0-9]{3}-[a-z0-9]+(?:-[a-z0-9]+)*',p.parent.name):
        raise ValueError('Invalid episode slug')
    if not 0<=data.get('cover_second',0)<180:
        raise ValueError('Check cover_second')
    if data.get('language')!='en' or data.get('format') not in ('story','build'):
        raise ValueError('Use English and a story or build plan')
    if data.get('stage','test') not in ('test','production'):
        raise ValueError('Choose test or production')
    if data.get('narrator') not in profiles() or data.get('delivery','paced') not in ('native','paced'):
        raise ValueError('Check the synthetic voice or delivery setting')
    if not 90<=data.get('wpm',142)<=200:
        raise ValueError('Check the planned narration speed')
    if not all(data.get(k) for k in ['title','question','hypothesis','sources','shots','posts','review']):
        raise ValueError(f'Finish research, planning and review notes for {p.parent.name}')
    for location,claim in data['sources']:
        if not claim or not (location.startswith('https://') or (ROOT/location).is_file()):
            raise ValueError('Include a source URL or local evidence and the supported claim')
    if not data['posts'].keys()<=set(PLATFORMS) or any('AI-generated narration' not in v for v in data['posts'].values()):
        raise ValueError('Check destinations and include the AI-generated narration disclosure')
    if data.get('schedule') and datetime.fromisoformat(data['schedule']).tzinfo is None:
        raise ValueError('Include a timezone in the schedule')
    for s in data['shots']:
        n=len(s['line'].split('|'))
        if 'module' in s.get('props',{}):
            if s['scene']!='custom' or s['props']['module']!=p.parent.name or not (p.parent/'scene.py').is_file():
                raise ValueError('Custom art needs this episode slug and a local scene.py')
        from mirror_stage import SCENES as mirror
        if s['scene'] in [*mirror,'vote','track','pause','freeze','control','dark'] and n<3:
            raise ValueError('Use at least three caption groups for '+s['scene'])
        if s['scene']=='timeline' and not 2<=len(s.get('nodes',[]))<=4:
            raise ValueError('Use two to four timeline labels')
        if s.get('pose','smile') not in ('smile','gasp','laugh','smirk'):
            raise ValueError('Check the face pose')
        for cue,name in s.get('fx',[]):
            if not isinstance(cue,int) or not 0<=cue<n or not re.fullmatch('[a-zA-Z0-9_]+',name) or not (ROOT/'assets/sfx'/(name+'.ogg')).is_file():
                raise ValueError('Use a valid caption index and local foley name')
        cut=s.get('punch')
        if cut and (len(cut)!=4 or not isinstance(cut[0],int) or not 0<=cut[0]<len(s['line'].split('|')) or
                    not 1<=cut[1]<=1.5 or not 0<=cut[2]<=720 or not 0<=cut[3]<=1280):
            raise ValueError('Use a valid caption index, zoom and camera focus for a jump cut')
        if s['scene'] not in SCENES or not .02<=s['gap']<=2:
            raise ValueError(f'Invalid scene or pause {s}')
        if s.get('take') and not re.fullmatch('[a-z0-9-]+',s['take']):
            raise ValueError('Take must be an episode file stem')
        if s['scene']=='diagram' and not 1<=len(s.get('nodes',[]))<=3:
            raise ValueError('Provide one to three diagram labels')
        if any(not block.strip() or len(block.strip())>36 for block in s['line'].split('|')):
            raise ValueError('Split captions into short phrases with |')
    if re.search('[\u0900-\u097f]',json.dumps(data,ensure_ascii=False)):
        raise ValueError('Use English copy and English display text')

def new_episode(slug,kind,idea=None,stage='production'):
    if stage not in ('production','test'):raise ValueError('Choose production or test')
    if not re.fullmatch(r'[0-9]{3}-[a-z0-9]+(?:-[a-z0-9]+)*',slug):
        raise ValueError('Use a slug like 004-tv-pixels')
    parent=None
    if idea is not None:
        queue=memory.publish_index(ROOT)['next_ideas']
        if idea<1 or idea>len(queue):raise ValueError('Choose a number from the ideas list')
        parent=queue[idea-1]
    accounts=channel_accounts.load(ROOT)
    folder=EP/slug
    folder.mkdir(parents=True)
    shots=[dict(scene='lab',label='',line='',gap=.17),
           dict(scene='diagram',label='',nodes=[],line='',gap=.25),
           dict(scene='lab',label='',line='',gap=.45)]
    for shot,beat in zip(shots,['hook','mechanism','payoff']):shot['beat']=beat
    brief=parent.get('brief',{}) if parent else {}
    save(folder/'episode.json',dict(language='en',format=kind,stage=stage,narrator='default',delivery='paced',wpm=155,
        youtube_channel_id=accounts.get('youtube_channel_id',''),instagram_username=accounts.get('instagram_username',''),
        instagram=channel_accounts.reel_defaults(accounts),
        topic_parent=parent['parent'] if parent else None,question=parent['idea'] if parent else '',
        hypothesis=brief.get('experiment',''),sources=[],followups=[],review=[brief['caveat']] if brief else [],
        title=brief.get('title',''),posts=brief.get('posts',{k:'' for k in PLATFORMS}),schedule=None,shots=shots))
    if brief:
        save(folder/'research.json',brief)
        if brief.get('cover'):
            plan=read(folder/'episode.json')
            plan['review'].append('Check the cover frame. '+brief['cover'])
            save(folder/'episode.json',plan)
    print(folder/'episode.json')

def package(p,plan,out,report):
    # Bind review to the exact plan, decoded master and supporting files.
    if read(p)!=plan:raise ValueError('Plan changed during rendering. Check the new plan before review.')
    manifest=dict(episode=p.parent.name,profile='TwoEng',plan=digest(p),media=media_id(plan,p),
        files={f:digest(out/f) for f in FILES},checks=report)
    review_id=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    save(out/'review.json',dict(manifest,review_id=review_id,title=plan['title'],posts=plan['posts'],
                                 schedule=plan.get('schedule'),status='unpublished'))
    memory.remember(p,out)
    print('Draft',p.parent.name,review_id[:12])

def current(p):
    out=OUT/p.parent.name
    manifest=out/'review.json'
    if not manifest.exists():return None
    data=read(manifest)
    core={k:data[k] for k in ('episode','profile','plan','media','files','checks')}
    if hashlib.sha256(json.dumps(core,sort_keys=True).encode()).hexdigest()!=data['review_id']:return None
    if any(data[k]!=read(p).get(k) for k in ('title','posts','schedule')):return None
    if data['plan']!=digest(p) or data['media']!=media_id(read(p),p):return None
    if any(not (out/f).exists() or digest(out/f)!=data['files'][f] for f in FILES):return None
    return data

def build(paths,mode):
    from channel_audio import assemble
    from channel_render import encode,sheet,verify
    before={}
    for p in paths:
        validate(read(p),p)
        before[p]=digest(p)
    start=time.perf_counter()
    batch=[p.parent.name for p in paths]
    if mode!='review':
        subprocess.run([str(ROOT/'.turbo'/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')),str(ROOT/'scripts/channel_voice.py'),*map(str,paths)],check=True)
        learning.timing(ROOT,batch,mode,'voice batch',time.perf_counter()-start)
    for p in paths:
        plan=read(p)
        if before[p]!=digest(p):raise ValueError('Plan changed during voice generation. Rebuild.')
        out=OUT/p.parent.name
        start=time.perf_counter()
        if mode=='review':
            prev=read(out/'review.json')
            if prev['media']!=media_id(plan,p) or any(prev['files'][f]!=digest(out/f) for f in FILES):
                raise ValueError('Changed media or scene instructions. Rebuild the episode.')
            report=verify(out/MOVIE,read(out/'edit.json'))
            learning.timing(ROOT,[p.parent.name],mode,'verify',time.perf_counter()-start)
        else:
            cuts=assemble(plan,out)
            if 'cover_second' in plan:
                if plan['cover_second']>=cuts['duration']:raise ValueError('Choose a cover time inside the video')
                cuts['cover_second']=plan['cover_second']
                save(out/'edit.json',cuts)
            sheet(cuts,out)
            learning.timing(ROOT,[p.parent.name],mode,'caption mix storyboard',time.perf_counter()-start)
            if mode=='preview':continue
            start=time.perf_counter()
            report=encode(out,cuts)
            learning.timing(ROOT,[p.parent.name],mode,'encode and verify',time.perf_counter()-start)
        package(p,plan,out,report)

def audition(p):
    """Compare the same two opening lines with three synthetic references."""
    plan=read(p)
    shots=plan['shots'][:2]
    if plan['language']!='en' or len(shots)!=2 or any(s.get('take') or not s['line'].strip() for s in shots):
        raise ValueError('Provide two English opening lines with no fixed recordings.')
    work=OUT/p.parent.name/'audition'
    scripts=[]
    for name in profiles():
        # The speech worker writes takes in OUT/<plan parent name>.
        script=work/(p.parent.name+'-cast-'+name)/'read.json'
        script.parent.mkdir(exist_ok=True,parents=True)
        save(script,dict(language='en',narrator=name,shots=shots))
        scripts.append(script)
    subprocess.run([str(ROOT/'.turbo'/('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')),str(ROOT/'scripts/channel_voice.py'),*map(str,scripts)],check=True)
    combine(work,[(name,OUT/script.parent.name/'takes') for name,script in zip(profiles(),scripts)])

def combine(work,entries):
    import numpy as np
    import soundfile as sf
    work.mkdir(exist_ok=True,parents=True)
    clips=[]
    marks={}
    for name,folder in entries:
        marks[name]=round(sum(map(len,clips))/24000,2)
        for i,gap in enumerate((.2,.96)):
            clip,sr=sf.read(folder/f'{i:02}.wav')
            if sr!=24000 or clip.ndim!=1:raise ValueError('Expected mono 24 kHz audition clips')
            clips.extend([clip,np.zeros(round(gap*sr))])
    sf.write(work/'comparison.wav',np.concatenate(clips),24000)
    save(work/'starts.json',marks)
    print(work/'comparison.wav',marks)

def dashboard():
    OUT.mkdir(exist_ok=True,parents=True)
    library=memory.publish_index(ROOT)
    backlog=''.join(f"<li>{escape(x['idea'])} · {escape(x['parent'])}</li>" for x in library['next_ideas'])
    sections=[]
    for slug,p in plans().items():
        plan=read(p)
        if plan.get('stage')!='production':continue
        records=release_records(slug)
        if records:
            states=[]
            for log in records:
                try:state=read(log).get('status','unconfirmed')
                except (ValueError,OSError):state='unconfirmed'
                states.append(f'{log.stem} · {state} · {log.parent.name}')
            print(slug,*states)
            sections.append('<article><div><small>RELEASE HISTORY</small><h2>'+escape(slug)+'</h2></div><p>'+escape(' / '.join(states))+'</p></article>')
        info=current(p)
        title=escape(plan.get('title') or slug)
        print(slug,'production','review' if info else 'needs build')
        if not info:
            sections.append(f'<article><div><small>PLANNING / REBUILD NEEDED</small><h2>{title}</h2></div></article>')
            continue
        cuts=read(OUT/slug/'edit.json')
        checks=info['checks']
        def lis(items):return ''.join('<li>'+escape(str(i))+'</li>' for i in items)
        destinations = []
        for platform, copy in info['posts'].items():
            label = platform
            if platform == 'Instagram Reels':
                handle = plan.get('instagram_username')
                label += ' @' + handle if handle else ' (account pending)'
                options = plan.get('instagram', {})
                if options:
                    label += ' · feed ' + ('yes' if options.get('share_to_feed') else 'no')
                    label += ' · cover at ' + str(options.get('thumb_offset')) + ' ms'
                    if 'publish_until' in options:
                        label += ' · submit before ' + (options.get('publish_until') or 'time pending')
            if platform == 'YouTube Shorts':
                label += ' · '+(plan.get('youtube_channel_id') or 'channel ID pending')
            for record in records:
                if record.stem==platform:label+=' · release on file, check before retry'
            destinations.append(f'<h3>{escape(label)}</h3><p>{escape(copy)}</p>')
        posts = ''.join(destinations)
        warnings=[f"Check take {i+1}. Whisper heard “{c['heard']}”" for i,c in enumerate(cuts['checks']) if c['match']<1]
        warnings.extend(learning.caption_checks(plan['posts']))
        pace=cuts['pace']
        warnings.extend(f"Read caption {i} on a phone. It may be too fast." for i in pace['quick'])
        if pace['wpm']>160:warnings.append('Average delivery exceeds 160 words per minute. Check the densest lines.')
        if any(c.get('alignment_shift',0)>.40 for c in cuts['checks']):warnings.append('Check subtitle transitions that moved by over 0.4 seconds for reading time.')
        for other in library['episodes']:
            if other['id'] not in (slug,plan.get('topic_parent')) and memory.near(other['question'],plan['question']):
                warnings.append('Similar question in '+other['id']+'. Check that this story adds a new finding.')
        beats=lis([f"{s['start']:.1f}s • {s['beat']} — {shot['line'].replace('|','')}" for s,shot in zip(cuts['shots'],plan['shots'])])
        refs=lis([' — '.join(row) for row in plan['sources']])
        schedule=escape(info.get('schedule') or 'No time selected')
        casting=''
        audition_dir=OUT/slug/'audition'
        if (audition_dir/'comparison.wav').exists() and (audition_dir/'starts.json').exists():
            times=' · '.join(f'{name} at {sec:g}s' for name,sec in read(audition_dir/'starts.json').items())
            casting=f'''<details><summary>Compare narrator auditions</summary>
              <p>{escape(times)}. This cut uses {escape(plan.get('narrator','M1'))}.</p>
              <audio controls preload="none" src="{slug}/audition/comparison.wav"></audio></details>'''
        sections.append(f"""<article><div><video controls preload="metadata" src="{slug}/{MOVIE}"></video>
        <p><a href="{slug}/English.srt">English SRT</a> · <a href="{slug}/voice.wav">Voice only</a> · <a href="{slug}/storyboard.jpg">Shots</a></p></div>
        <div><small>PRODUCTION · REVIEW &nbsp; / &nbsp; {escape(slug)} &nbsp; / &nbsp; {checks['seconds']} s</small>
        <h2>{title}</h2><b>{schedule}</b> · TwoEng · Review {info['review_id'][:12]}
        <p>{pace['wpm']} words/min · {pace['median_caption']} s median caption · {pace['jump_cuts']} jump cuts</p>
        <a href="{slug}/cover.jpg">Vertical cover</a>
        {casting}
        <details><summary>Script and timing</summary><ul>{beats}</ul></details>
        {posts}<h3>Before release</h3><ul>{lis(plan['review']+warnings)}</ul>
        <details><summary>Evidence and test</summary><ul>{refs}</ul>{escape(plan['hypothesis'])}</details>
        <p>{checks['frames']} frames · {checks['captions']} captions · 1080 × 1920</p></div></article>""")
    insights=''.join('<li>'+escape(x)+'</li>' for x in summary(ROOT/'metrics.csv'))
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>TwoEngineersOneLab | Review</title><style>
    body{margin:5vh auto;width:min(94%,1000px);background:#111427;color:#f7f5ee;font:16px/1.5 Segoe UI,sans-serif}
    h1,h2{line-height:1.12;letter-spacing:-.035em}h2{font-size:32px} h3{font-size:16px;margin-bottom:5px;color:#ffcd60}
    p{margin:4px 0 14px}small,a,summary{color:#65eddb}summary{cursor:pointer}article{display:grid;grid-template-columns:32% 1fr;
    gap:4%;background:#1c2039;padding:3%;margin:22px 0;border-radius:18px}video{width:100%;aspect-ratio:9/16;border-radius:12px}
    li{margin-bottom:5px}a{font-size:14px}@media(max-width:700px){article{display:block;padding:6%}video{max-height:62vh}}
    </style><body><small>TWOENGINEERSONELAB &nbsp; / &nbsp; ENGLISH</small><h1>Channel review</h1>
    <p>Production mode. Publishing requires Aaron’s approval of the video, copy, destinations and time.</p>"""
    if not sections:
        page+='<h2>No production drafts yet</h2><p>Test cuts stay in the <a href="../../episodes/library.json">episode library</a>.</p>'
        print('Production mode. No production drafts yet. Test cuts remain in the library.')
    dest=OUT/'index.html'
    patterns=''.join('<li>'+escape(s)+'</li>' for s in learning.upload_times(ROOT)+learning.signals(ROOT)+learning.experiment(ROOT))
    page+='<p><a href="../../LEARNING.md">Growth research</a> · <a href="../../learning/calendar.csv">28-day test calendar (IST)</a> · <a href="../../learning/NEXT.md">Planning brief</a></p>'
    dest.write_text(page+''.join(sections)+'<h2>Performance</h2><ul>'+insights+patterns+'</ul><h2>Follow-up ideas</h2><a href="../../learning/NEXT.md">Research, hooks and experiments</a><ol>'+backlog+'</ol></body></html>',encoding='utf8')
    print(dest)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['new','check','preview','build','review','status','ideas','inventory','audition'])
    parser.add_argument('--idea',type=int)
    parser.add_argument('--test',action='store_true',help='Create a local-only experiment with new')
    parser.add_argument('episodes',nargs='*')
    parser.add_argument('--format',choices=['story','build'],default='story')
    args=parser.parse_args()
    EP.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True,parents=True)
    if not (ROOT/'metrics.csv').is_file():
        (ROOT/'metrics.csv').write_bytes((ROOT/'examples/metrics.csv').read_bytes())
    if args.test and args.action!='new':parser.error('--test is only for new drafts')
    if args.action=='inventory':
        rows=memory.inventory(ROOT)
        OUT.mkdir(exist_ok=True,parents=True)
        save(OUT/'cleanup-candidates.json',rows)
        print(len(rows),'possible intermediate files. Nothing deleted.')
        return
    if args.action=='ideas':
        for i,x in enumerate(memory.publish_index(ROOT)['next_ideas'],1):
            print(i,x['parent'],x['idea'])
        return
    if args.action=='new':
        if len(args.episodes)!=1:parser.error('Provide one new episode slug')
        new_episode(args.episodes[0],args.format,args.idea,'test' if args.test else 'production')
    elif args.action!='status':
        all_plans=plans()
        ids=args.episodes
        if not ids:parser.error('Specify episode slugs explicitly')
        if not set(ids)<=all_plans.keys():parser.error('Choose existing episodes')
        selected=[all_plans[i] for i in ids]
        if args.action=='audition':
            for p in selected:audition(p)
        elif args.action=='check':
            for p in selected:validate(read(p),p)
        else:build(selected,args.action)
    dashboard()

if __name__=='__main__':main()
