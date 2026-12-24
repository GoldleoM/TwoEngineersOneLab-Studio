"""Read-only preflight. The owner supplies approval in chat. Never upload here."""
import argparse
from datetime import datetime
from channel import current, plans, read, ROOT

def check(episode,revision,now,platform=None):
    p=plans()[episode]
    review=current(p)
    if not review or revision!=review['review_id'][:12]:
        raise ValueError('Missing or changed draft. Review the new revision.')
    when=review['schedule']
    if not when or datetime.fromisoformat(when).tzinfo is None or datetime.fromisoformat(when)<=now:
        raise ValueError('Schedule missing or expired. Set a future time and review again.')
    if read(p).get('stage','test')!='production':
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
