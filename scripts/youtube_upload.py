"""Check locally by default. --schedule requires a reviewed production release."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import time
import webbrowser

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

import channel
import channel_accounts
import release_check
import twoeng

PLATFORM = 'YouTube Shorts'
NAME = 'TwoEngineersOneLab'
SCOPES = ['https://www.googleapis.com/auth/youtube.' + s for s in ('readonly', 'upload')]


class TwoEngBrowser:
    def open(self, url, **kwargs):
        exe, profile = twoeng.resolve()
        subprocess.Popen([str(exe), '--profile-directory=' + profile, '--new-window', url])
        return True


def authorize():
    client = Path(os.environ['LOCALAPPDATA']) / NAME / 'youtube-desktop.json'
    if not client.is_file():
        raise ValueError(f'Missing Desktop OAuth client at {client}')
    webbrowser.register('twoeng', None, TwoEngBrowser())
    flow = InstalledAppFlow.from_client_secrets_file(
        str(client), scopes=SCOPES, autogenerate_code_verifier=True)
    credentials = flow.run_local_server(
        host='127.0.0.1', port=0, browser='twoeng', timeout_seconds=300,
        access_type='online', authorization_prompt_message=None)
    return build('youtube', 'v3', credentials=credentials)


def connect(expected):
    api = authorize()
    identity(api, expected)
    return api


def identity(api, expected=None):
    result = api.channels().list(part='snippet', mine=True).execute()
    items = result.get('items', [])
    if len(items)!=1 or result.get('nextPageToken'):
        raise ValueError('Select exactly one YouTube channel in TwoEng. Returned channels: '+str(len(items)))
    snippet=items[0]['snippet']
    title=''.join(snippet['title'].split()).casefold()
    if ((expected is not None and items[0]['id'] != expected)
            or not re.fullmatch(r'UC[\w-]{22}', items[0]['id'], re.ASCII)
            or title != NAME.casefold()):
        raise ValueError('YouTube identity mismatch. Check TwoEng in Studio.')
    return items[0]['id']


def prepare(episode, revision):
    review = release_check.check(episode, revision, datetime.now(timezone.utc), PLATFORM)
    path = channel.plans()[episode]
    plan = channel.read(path)
    expected = plan.get('youtube_channel_id', '')
    configured = channel_accounts.load(channel.ROOT).get('youtube_channel_id')
    if configured and configured != expected:
        raise ValueError('The configured YouTube channel differs from this review.')
    if (review['profile'] != 'TwoEng' or review['episode'] != episode
            or channel.digest(path) != review['plan']
            or not re.fullmatch(r'UC[\w-]{22}', expected, re.ASCII)):
        raise ValueError('Review the TwoEng destination and youtube_channel_id in episode.json.')
    # Before review, run python studio.py times. Compare Shorts engaged views
    # and YouTube Studio audience activity. Convert the approved time to UTC only here.
    when = datetime.fromisoformat(review['schedule']).astimezone(timezone.utc)
    body = dict(snippet=dict(title=review['title'], description=review['posts'][PLATFORM]),
                status=dict(privacyStatus='private', publishAt=when.isoformat()))
    options=plan.get('youtube',{})
    for key in ('categoryId','tags','defaultLanguage','defaultAudioLanguage'):
        if key in options:body['snippet'][key]=options[key]
    if 'selfDeclaredMadeForKids' in options:
        body['status']['selfDeclaredMadeForKids']=options['selfDeclaredMadeForKids']
    if 'cover_sha256' in options:
        cover=channel.OUT/episode/'cover.jpg'
        if not cover.is_file() or channel.digest(cover)!=options['cover_sha256']:
            raise ValueError('Cover has changed. Review it again.')
    return review, expected, body


def run(episode, revision, schedule=False, *, api=None):
    review, expected, body = prepare(episode, revision)
    print(NAME, expected, review['review_id'], json.dumps(body, indent=2))
    if not schedule:
        return
    if api is None:
        api = connect(expected)
    else:
        identity(api,expected)
    options=channel.read(channel.plans()[episode]).get('youtube',{})
    cover=(channel.OUT/episode/'cover.jpg').read_bytes() if 'cover_sha256' in options else None
    if cover is not None and hashlib.sha256(cover).hexdigest()!=options['cover_sha256']:
        raise ValueError('Thumbnail changed before upload.')
    # Freeze the approved bytes for the full resumable transfer.
    data = (channel.OUT / episode / channel.MOVIE).read_bytes()
    if hashlib.sha256(data).hexdigest() != review['files'][channel.MOVIE]:
        raise ValueError('Master changed.')
    request = api.videos().insert(
        part='snippet,status', body=body,
        media_body=MediaIoBaseUpload(io.BytesIO(data), mimetype='video/mp4',
                                     chunksize=8 * 1024 * 1024, resumable=True))
    if prepare(episode, revision) != (review, expected, body):
        raise ValueError('Release changed during sign-in.')
    log = channel.ROOT / 'releases' / episode / revision / (PLATFORM + '.json')
    record = dict(review_id=review['review_id'], channel_id=expected,
                  time=datetime.now(timezone.utc).isoformat(), status='unconfirmed',
                  publishAt=body['status']['publishAt'])
    # Exclusive reservation prevents concurrent sends and blind retries after a timeout.
    with log.open('x', encoding='utf8') as f:
        json.dump(record, f)
    result = request.execute(num_retries=0)
    video = result['id']
    record.update(id=video, url='https://youtu.be/' + video)
    channel.save(log, record)
    status = result.get('status', {})
    if (result.get('snippet', {}).get('channelId') != expected
            or status.get('privacyStatus') != 'private'
            or status.get('uploadStatus') not in ('uploaded', 'processed')
            or not status.get('publishAt')
            or datetime.fromisoformat(status['publishAt']) != datetime.fromisoformat(review['schedule'])):
        raise ValueError('Schedule unconfirmed. Check Studio before any retry.')
    record.update(status='scheduled', time=datetime.now(timezone.utc).isoformat())
    channel.save(log, record)
    print('Scheduled', record['url'],flush=True)
    if cover is not None:
        finish(api,log,record,body,cover)
    return record


def finish(api,log,record,body,cover):
    record.update(thumbnail='pending',processing='pending')
    channel.save(log,record)
    for attempt in range(41):
        if attempt:time.sleep(6)
        result=api.videos().list(part='snippet,status,processingDetails',id=record['id']).execute()
        if not result.get('items'):continue
        item=result['items'][0]
        status=item['status']
        if (item['id']!=record['id'] or item['snippet']['channelId']!=record['channel_id']
                or status.get('privacyStatus')!='private' or not status.get('publishAt')
                or datetime.fromisoformat(status['publishAt'])!=datetime.fromisoformat(record['publishAt'])):
            record.update(status='unconfirmed')
            channel.save(log,record)
            raise ValueError('Upload exists but schedule or destination needs checking. Do not upload again.')
        record['metadata_verified']=all(item['snippet'].get(k)==body['snippet'][k] for k in ('title','description'))
        record['processing']=item.get('processingDetails',{}).get('processingStatus','pending')
        channel.save(log,record)
        if record['processing']=='succeeded':break
        if record['processing'] in ('failed','terminated') or status.get('uploadStatus') in ('failed','rejected'):
            record.update(status='processing failed')
            channel.save(log,record)
            raise ValueError('YouTube processing failed. Inspect Studio before any retry.')
    else:
        raise ValueError('Upload accepted. Processing still pending, cover not applied.')
    response=api.thumbnails().set(videoId=record['id'],
        media_body=MediaIoBaseUpload(io.BytesIO(cover),mimetype='image/jpeg')).execute(num_retries=0)
    if not response.get('items'):raise ValueError('Thumbnail not confirmed.')
    record.update(thumbnail='accepted',cover_sha256=hashlib.sha256(cover).hexdigest())
    channel.save(log,record)
    print('Processing complete. Thumbnail accepted. Metadata verified:',record['metadata_verified'],flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', choices=channel.plans())
    parser.add_argument('revision')
    parser.add_argument('--schedule', action='store_true')
    args = parser.parse_args()
    try:
        run(args.episode, args.revision, args.schedule)
    except (ValueError, FileExistsError) as exc:
        raise SystemExit(str(exc)) from None
    except Exception as exc:
        raise SystemExit(f'{type(exc).__name__}. Check credentials, release log and Studio before retrying.') from None
