"""Keep platform denominators and observation ages separate. Never invent missing data."""
import csv
import math
import json
from collections import defaultdict
from pathlib import Path
import re

PLATFORMS=['YouTube Shorts','Instagram Reels']
NUMERIC=('views','average_watch_seconds','shares','saves','follows','payout_inr','expenses_inr',
         'likes','comments','sends','reach','engaged_views','stayed_pct','average_viewed_pct',
         'end_retention_pct','first_dip_seconds','replays','skip_pct')

def compare(path):
    buckets=defaultdict(list)
    seen=set()
    with path.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            key=(row['episode'],row['platform'],row['age'])
            if key in seen or key[1] not in PLATFORMS or key[2] not in ('24h','7d'):
                raise ValueError(f'Check duplicate or invalid snapshot {key}')
            seen.add(key)
            for k in NUMERIC:
                value=row.get(k)
                row[k]=float(value) if value else None
                if row[k] is not None and (row[k]<0 or not math.isfinite(row[k]) or
                    (k in ('stayed_pct','skip_pct') and row[k]>100)):
                    raise ValueError(f'Check measurement {k} in {key}')
            buckets[(*key[1:],row.get('format') or 'unclassified')].append(row)
    return buckets

def drop_note(root,row):
    at=row['first_dip_seconds']
    revision=row.get('revision','') or ''
    slug=row['episode']
    if at is None:return ''
    if not re.fullmatch('[a-z0-9-]+',slug) or not re.fullmatch('[a-f0-9]{12}',revision):
        return 'Add the published revision ID to locate the dip.'
    file=root/'episodes'/slug/'history'/revision/'edit.json'
    if not file.is_file():return 'No archived edit for that revision.'
    edit=json.loads(file.read_text(encoding='utf8'))
    for shot in edit['shots']:
        if shot['start']<=at<shot['end']:
            phrase=next((s for a,b,s,_ in edit['caps'] if a<=at<b),'pause')
            return f"Inspect {at:g}s in {shot['scene']} ({phrase}). Check the preceding sentence and the next visual."
    return 'Check the dip time against the archived duration.'

def summary(path):
    notes=[]
    for (platform,age,kind),rows in sorted(compare(path).items()):
        notes.append(f'{platform} · {age} · {kind} · {len(rows)} episodes')
        for r in rows:
            ig=platform=='Instagram Reels'
            display=[('average_watch_seconds','s average'),('end_retention_pct','% at end')]
            display+=([('skip_pct','% skipped'),('replays',' replays')] if ig else
                      [('stayed_pct','% stayed'),('average_viewed_pct','% average viewed'),('engaged_views',' engaged views')])
            items=[f'{r[k]:g}{label}' for k,label in display if r[k] is not None]
            denom='reach' if ig else 'views'
            if r[denom]:
                for metric in ['likes','comments','sends','saves','shares','follows']:
                    if r[metric] is not None:
                        items.append(f"{1000*r[metric]/r[denom]:.1f} {metric} per 1,000 {denom}")
            if items:notes.append(r['episode']+' — '+', '.join(items))
            if r.get('viewer_question'):notes.append(r['episode']+' — '+r['viewer_question'])
            check=drop_note(path.parent,r)
            if check:notes.append(check)
        denom='reach' if platform=='Instagram Reels' else 'views'
        for metric in ['likes','shares','sends','saves','follows']:
            rates=[(1000*r[metric]/r[denom],r['episode']) for r in rows if r[denom] and r[metric] is not None]
            if len(rates)>1 and max(rates)[0]!=min(rates)[0]:
                rate,episode=max(rates)
                notes.append(f'{episode} led with {rate:.1f} {metric} per 1,000 {denom}. Compare similar lengths before testing one change.')
    return notes or ['No published results yet. Compare snapshots at 24 hours and 7 days.']
