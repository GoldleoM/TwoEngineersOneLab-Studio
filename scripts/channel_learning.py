"""Local channel research, anonymized viewer themes and comparable outcomes."""
import csv
import json
import re
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from channel_metrics import PLATFORMS, compare, drop_note

IST=timezone(timedelta(hours=5,minutes=30))
# India-first experiments, not proven peak hours. See LEARNING.md and run
# python studio.py times before proposing a date. Never auto-fill a release.
EVENINGS=('18:30','21:30')
TRIAL_SLOTS=('13:00',*EVENINGS)


def nearest_slot(stamp, times=TRIAL_SLOTS):
    if stamp.tzinfo is None:
        raise ValueError('Include the UTC offset in published_at')
    local=stamp.astimezone(IST)
    minute=local.hour*60+local.minute
    return next((s for s in times if abs(minute-int(s[:2])*60-int(s[3:]))<=30),None)


def upload_times(root):
    """Compare observed time slots separately from the complete-day cadence experiment."""
    notes=['India time (IST, UTC+05:30). Test 18:30 and 21:30 first. Optional lunchtime test at 13:00.',
           'Check audience activity and scheduled posts on both platforms before proposing an available time.']
    data=compare(root/'metrics.csv') if (root/'metrics.csv').is_file() else {}
    for platform,metric in [('YouTube Shorts','engaged_views'),('Instagram Reels','reach')]:
        found=False
        for (destination,age,kind),rows in sorted(data.items()):
            if destination!=platform:
                continue
            # A thin sample, missing metric or unverified revision must not decide the slot.
            # Require comparable posts on separate dates. Never combine 24h and 7d rows.
            groups=defaultdict(lambda:defaultdict(list))
            for row in rows:
                if row[metric] is None or not row.get('published_at') or not snapshot(root,row):
                    continue
                stamp=datetime.fromisoformat(row['published_at'])
                slot=nearest_slot(stamp)
                if slot:
                    groups[slot][stamp.astimezone(IST).date()].append(row[metric])
            if not groups:
                continue
            found=True
            scores={}
            summaries=[]
            for slot,days in sorted(groups.items()):
                score=statistics.median(statistics.median(values) for values in days.values())
                summaries.append(f'{slot} {score:g} ({len(days)} days)')
                if len(days)>=3:
                    scores[slot]=score
            label=f'{platform} / {kind} / {age}'
            notes.append(f"{label} | median daily {metric.replace('_',' ')} per post. "+', '.join(summaries)+'.')
            if len(scores)<2:
                notes.append('Insufficient history. Test two slots on at least three dates each.')
            elif list(scores.values()).count(max(scores.values()))>1:
                notes.append('The leading slots are tied. Alternate them for the next test.')
            else:
                notes.append(f'Highest observed median among eligible slots for {label} was {max(scores,key=scores.get)} IST. Retest with similar topics.')
        if not found:
            notes.append(f'{platform} | no comparable local data. Use the test times above.')
    notes.append('Suggestions only. Confirm the exact date, time zone, account and revision with Aaron before posting.')
    return notes

def slots(day):
    if not 1<=day<=28:raise ValueError('Use experiment day 1 through 28')
    week,weekday=divmod(day-1,7)
    extra=(weekday%2==1) != (week in (1,2))
    return ('13:00',*EVENINGS) if extra else EVENINGS

def experiment(root):
    groups=defaultdict(lambda:defaultdict(dict))
    starts=set()
    for (platform,age,_),rows in compare(root/'metrics.csv').items():
        for r in rows:
            if not r.get('experiment_day') or not snapshot(root,r):continue
            day=int(r['experiment_day'])
            times=slots(day)
            stamp=datetime.fromisoformat(r.get('published_at') or '')
            if stamp.tzinfo is None:raise ValueError('Include UTC offset in published_at')
            stamp=stamp.astimezone(IST)
            starts.add(stamp.date()-timedelta(days=day-1))
            group=groups[platform,age][day]
            slot=nearest_slot(stamp,times)
            if slot is None or slot in group:
                group['off schedule']=r
            else:group[slot]=r
    if len(starts)>1:raise ValueError('Check publication dates against the experiment start')
    notes=[]
    for (platform,age),days in sorted(groups.items()):
        complete={d:g for d,g in days.items() if set(g)==set(slots(d))}
        label=f'{platform} · {age}'
        notes.append(f'{label} · {len(complete)} complete days. Excluded {len(days)-len(complete)} partial or off-schedule days.')
        metric='reach' if platform=='Instagram Reels' else 'engaged_views'
        for slot in ('13:00',*EVENINGS):
            vals=[g[slot][metric] for g in complete.values() if slot in g and g[slot][metric] is not None]
            if len(vals)>=3:
                notes.append(f'{slot} IST · median {statistics.median(vals):g} {metric} across {len(vals)} posts.')
        # Compare adjacent weeks, same weekday. Require both sides and complete data.
        for field,base in [(metric,False),(metric,True),('follows',False)]:
            differences=[]
            for d in (*range(1,8),*range(15,22)):
                if d not in complete or d+7 not in complete:continue
                two,three=sorted((complete[d],complete[d+7]),key=len)
                a,b=([g[s][field] for s in (EVENINGS if base else g)] for g in (two,three))
                if None not in a+b:differences.append(sum(b)-sum(a))
            if len(differences)>=3:
                scope='evening posts' if base else 'all posts'
                notes.append(f'Three vs two · {scope} · median difference {statistics.median(differences):+g} summed {field} across {len(differences)} weekday pairs.')
    return notes or ['No production days logged. The calendar is a proposal only.']

def timing(root,episodes,mode,stage,seconds):
    path=root/'learning'/'timings.jsonl'
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('a',encoding='utf8') as log:
        log.write(json.dumps(dict(at=datetime.now().astimezone().isoformat(),episodes=episodes,
            mode=mode,stage=stage,seconds=round(seconds,3)))+'\n')

def recent(root, today=None):
    today=today or date.today()
    for path in sorted((root/'learning').glob('????-??-??.json'),reverse=True):
        age=(today-date.fromisoformat(path.stem)).days
        if not 0<=age<=14:continue
        report=json.loads(path.read_text(encoding='utf8'))
        if report['date']!=path.stem:raise ValueError('Research date does not match filename')
        yield report

def feedback(root):
    path=root/'learning'/'comments.csv'
    if not path.exists():return []
    rows=[]
    keys=set()
    with path.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            key=r['episode'],r['platform'],r['topic'].strip().casefold(),r['kind']
            if (key in keys or not key[2] or key[1] not in PLATFORMS or
                key[3] not in ('question','confusion','request','praise','correction') or
                int(r['count'])<1 or not r['summary'].strip()):
                raise ValueError(f'Check viewer theme {key}')
            keys.add(key)
            rows.append(r)
    return sorted(rows,key=lambda r:(r['kind']!='correction',-int(r['count'])))

def caption_checks(posts):
    warnings=[]
    for platform,copy in posts.items():
        tags=re.findall(r'(?<!\w)#(\w+)',copy.casefold())
        if len(tags)>5 or len(tags)!=len(set(tags)):
            warnings.append(f'{platform} • trim to a few distinct, relevant hashtags.')
        if {'viral','fyp','followforfollow','explorepage','likeforlike'} & set(tags):
            warnings.append(f'{platform} • replace generic reach tags with the actual topic.')
    return warnings

def snapshot(root,row):
    slug,rev=row['episode'],row.get('revision','')
    if not re.fullmatch('[a-z0-9-]+',slug) or not re.fullmatch('[a-f0-9]{12}',rev or ''):return None
    folder=root/'episodes'/slug/'history'/rev
    if not all((folder/f).is_file() for f in ('episode.json','edit.json')):return None
    plan=json.loads((folder/'episode.json').read_text(encoding='utf8'))
    if plan.get('stage')!='production' or plan.get('format')!=row.get('format'):return None
    duration=json.loads((folder/'edit.json').read_text(encoding='utf8'))['duration']
    return duration,plan

def signals(root):
    result=[]
    for (platform,age,kind),rows in compare(root/'metrics.csv').items():
        items=[(row,snapshot(root,row)) for row in rows]
        valid=[(row,item) for row,item in items if item and item[0]>0]
        if len(valid)<len(items):
            result.append(f'{platform} {age} • Skipped observations without matching production revisions.')
        for row,(duration,plan) in valid:
            prefix=f"{row['episode']} · {platform} · {age}"
            note=drop_note(root,row)
            if note:result.append(prefix+' • '+note)
            peers=[r for r,(d,_) in valid if r is not row and abs(d-duration)<=duration*.2]
            ig=platform=='Instagram Reels'
            indicators=[('skip_pct' if ig else 'stayed_pct','opening'),('end_retention_pct','ending'),
                        ('average_watch_seconds','watch time'),('sends' if ig else 'shares','sharing'),('likes','likes')]
            for field,label in indicators:
                def number(r):
                    if field not in ('sends','likes','shares'):return r[field]
                    denom=r['reach' if ig else 'views']
                    return 1000*r[field]/denom if denom and r[field] is not None else None
                x=number(row)
                baseline=[number(r) for r in peers if number(r) is not None]
                if x is None or len(baseline)<3:continue
                delta=x-statistics.median(baseline)
                if abs(delta)<.05:continue
                unit='pp' if field.endswith('_pct') else ('s' if field=='average_watch_seconds' else (' per 1k reached' if ig else ' per 1k views'))
                direction='stronger' if (delta>0)!=(field=='skip_pct') else 'weaker'
                result.append(f"{prefix} • {direction} {label} ({field} {delta:+.1f}{unit} vs median of {len(baseline)} peers).")
    return result or ['No comparable production results yet. Use research and owner feedback for the next test.']

def candidates(root):
    for r in feedback(root):
        if r['question'].strip():
            yield dict(parent=r['episode'],idea=r['question'].strip(),kind='Viewer '+r['kind'])
    for report in recent(root):
        for i,lead in enumerate(report.get('ideas',[])):
            if not lead.get('sources') or any(not u.startswith('https://') for u in lead['sources']):
                raise ValueError('Research leads need direct HTTPS sources')
            yield dict(parent=lead.get('parent','research-'+report['date']),idea=lead['question'],kind=lead['kind'],
                       brief=lead,ref=report['date']+'-'+str(i+1))

def write_brief(root,queue):
    folder=root/'learning'
    folder.mkdir(exist_ok=True)
    with (folder/'calendar.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['proposed_day','unique_videos','both_platforms_IST','evening_order'])
        for day in range(1,29):
            order='software / hardware' if ((day-1)//7+(day-1)%7)%2 else 'hardware / software'
            writer.writerow([day,len(slots(day)),' | '.join(slots(day)),order])
    lines=['# TwoEngineersOneLab • next planning session','',
           '[Research and method](../LEARNING.md) · [Proposed calendar](calendar.csv)','',
           '## Posting time and cadence','',
           'Read summed reach as post totals. The same viewer may count more than once. These comparisons are descriptive.','']
    lines.extend('- '+s for s in upload_times(root))
    lines.extend('- '+s for s in experiment(root))
    lines+=['','## Audience evidence','']
    lines.extend('- '+s for s in signals(root))
    for row in feedback(root):
        lines.append(f"- {row['platform']} · {row['episode']} · {row['kind']} ({row['count']}) — {row['summary']}")
    if not feedback(root):lines.append('- No viewer comments recorded yet.')
    lines+=['','## Lessons to carry forward','']
    for report in list(recent(root))[:7]:
        for entry in report.get('lessons',[]):
            lines.append(f"- {report['date']} · {entry['basis']} — {entry['finding']} {entry['action']}")
    lines+=['','## Questions and follow-ups','']
    for i,item in enumerate(queue,1):
        if not item.get('brief'):lines.append(f"- Idea {i} · {item['parent']} · {item['idea']}")
    lines+=['','## Active research leads','']
    for i,item in enumerate(queue,1):
        lead=item.get('brief')
        if not lead:continue
        lines.extend([f"### Idea {i} · {item['idea']}",'',lead['evidence'],'',
            '**Shorts title**  ',lead['title'],'','**Cover frame**  ',lead.get('cover','Choose an unresolved action in the cut.'),'',
            '**Opening**  ',lead['hook'],'','**Demonstration**  ',lead['visual'],'',lead['caveat'],'',
            '**Experiment**  ',lead['experiment'],''])
        for platform,copy in lead['posts'].items():lines.extend([f'**{platform}**  ',copy,''])
        lines.extend([f'[Source {j}]({url})' for j,url in enumerate(lead['sources'],1)])
        lines.append('')
    (folder/'NEXT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
