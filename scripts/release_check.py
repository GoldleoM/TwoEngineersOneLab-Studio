"""Read-only preflight. The owner supplies approval in chat. Never upload here."""
import argparse
from datetime import datetime, timedelta
from channel import current, plans, read, ROOT

def check_time(when,plan,now,platform):
    if not when or datetime.fromisoformat(when).tzinfo is None:
        raise ValueError('Schedule missing or expired. Set a future time and review again.')
    start=datetime.fromisoformat(when)
    if platform=='Instagram Reels' and 'publish_until' in plan.get('instagram',{}):
        if not plan['instagram']['publish_until']:
            raise ValueError('Set instagram.publish_until and review again.')
        end=datetime.fromisoformat(plan['instagram']['publish_until'])
        if end.tzinfo is None or not start < end <= start+timedelta(minutes=10):
            raise ValueError('Invalid Instagram publishing window.')
        if not start <= now < end:
            raise ValueError('Outside the approved Instagram publishing window.')
    elif start<=now:
        raise ValueError('Schedule missing or expired. Set a future time and review again.')

def check(episode,revision,now,platform=None):
    p=plans()[episode]
    review=current(p)
    if not review or revision!=review['review_id'][:12]:
        raise ValueError('Missing or changed draft. Review the new revision.')
    plan=read(p)
    check_time(review['schedule'],plan,now,platform)
    if plan.get('stage','test')!='production':
        raise ValueError('Waiting for a production revision. Test episodes stay local.')
    folder=ROOT/'releases'/episode/revision
    approval=folder/'approval.json'
    if not approval.is_file():
        raise ValueError('Waiting for explicit owner approval for this exact revision.')
    record=read(approval)
    if (record.get('review_id')!=review['review_id'] or record.get('owner')!='Aaron' or
        record.get('approved') is not True or record.get('checks_resolved') is not True or
        not isinstance(record.get('confirmation'),str) or not record['confirmation'].strip()):
        raise ValueError('Missing approval details or unresolved checks.')
    if platform and platform not in review['posts']:
        raise ValueError('Destination is outside the approved plan.')
    for destination in [platform] if platform else review['posts']:
        if any(folder.parent.glob('*/'+destination+'.json')):
            raise ValueError('Publishing record exists. Check platform status before any retry.')
    return review

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode',choices=plans())
    parser.add_argument('revision')
    parser.add_argument('--platform',choices=['Instagram Reels','YouTube Shorts'])
    args=parser.parse_args()
    try:
        checked=check(args.episode,args.revision,datetime.now().astimezone(),args.platform)
    except ValueError as e:
        raise SystemExit(str(e))
    print('Local checks passed. Verify the signed-in account and the owner message before proceeding.')
