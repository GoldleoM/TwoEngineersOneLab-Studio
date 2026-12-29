"""Local review by default. --publish submits an approved Reel via Meta."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import time
from urllib.parse import urlsplit

import requests

import channel
import channel_accounts
import instagram_browser
import instagram_connect as ig
import twoeng


def now():
    return datetime.now(timezone.utc).isoformat()


def number(value):
    if type(value) is int or (isinstance(value, str) and value.isascii()
                              and value.isdecimal() and len(value) <= 20):
        return int(value)


def codes(error):
    # Meta can echo request data in error messages. Only retain numeric codes.
    if not isinstance(error, dict):
        return {}
    return {key: number(error[key]) for key in ('code', 'error_subcode', 'subcode')
            if number(error.get(key)) is not None}


def progress_report(base, container, token):
    if not isinstance(container, str) or not container.isascii() or not container.isdecimal():
        raise ValueError('Use the numeric creation ID from the existing attempt.')
    try:
        data = ig.read_graph(base, container, 'status_code,status,video_status', token)
    except ValueError:
        # Some API responses expose container state without the transfer phases.
        data = ig.read_graph(base, container, 'status_code,status', token)
    state = data.get('status_code')
    if state not in ('IN_PROGRESS', 'FINISHED', 'PUBLISHED', 'ERROR', 'EXPIRED'):
        raise ValueError('Unknown container state. Check Instagram before retrying.')
    result = {'status_code': state}
    if number(data.get('status')) is not None:
        result['status'] = number(data['status'])
    video = data.get('video_status')
    if isinstance(video, dict):
        for key in ('uploading_phase', 'processing_phase', 'publishing_phase'):
            phase = video.get(key)
            if not isinstance(phase, dict):
                continue
            details = {k: number(phase[k]) for k in ('bytes_transferred', 'source_file_size')
                       if number(phase.get(k)) is not None}
            if phase.get('status') in ('error', 'complete', 'in_progress', 'not_started'):
                details['status'] = phase['status']
            errors = phase.get('errors')
            if isinstance(errors, list):
                details['errors'] = [codes(e) for e in errors if codes(e)]
            result[key] = details
    return result


def check_status(container):
    if not container.isascii() or not container.isdecimal():
        raise ValueError('Use the numeric creation ID from the existing attempt.')
    twoeng.resolve()
    token = ig.saved_token()
    ig.verify(token)
    base = 'https://graph.instagram.com' if token.startswith('IG') else 'https://graph.facebook.com'
    report = progress_report(base, container, token)
    print(json.dumps(report, indent=2))
    print({
        'IN_PROGRESS': 'Wait and recheck the same container. Do not create another upload.',
        'FINISHED': 'Ready for publishing. Check the release record and profile before any action.',
        'PUBLISHED': 'Already published. Verify the live Reel. Do not resubmit.',
        'ERROR': 'Failed container. Inspect the codes and local file. Do not resume.',
        'EXPIRED': 'Expired container. Check the live account and release record. Do not resume.',
    }[report['status_code']])
    return report


def prepare(episode, revision):
    expected, account_id = ig.destination()
    review, username = instagram_browser.prepare(episode, revision)
    path = channel.plans()[episode]
    options = channel.read(path).get('instagram', {})
    if (username != expected or options.get('account_id') != account_id
            or channel.digest(path) != review['plan']):
        raise ValueError('Instagram destination changed or differs from the configured channel.')
    # Before review, run python studio.py times. Compare Instagram reach and
    # follower activity separately from YouTube. Preserve the approved time window.
    timing = channel_accounts.WINDOW if 'publish_until' in options else channel_accounts.IMMEDIATE
    if options.get('timing') != timing or type(options.get('share_to_feed')) is not bool:
        raise ValueError('Review publication timing, the deadline and feed settings.')
    offset = options.get('thumb_offset')
    if type(offset) is not int or not 0 <= offset < review['checks']['seconds'] * 1000:
        raise ValueError('Review the Instagram cover frame.')
    caption = review['posts'][instagram_browser.PLATFORM]
    if len(caption) > 2200 or 'AI-generated narration' not in caption:
        raise ValueError('Review caption length and narration disclosure.')
    fields = dict(media_type='REELS', upload_type='resumable', caption=caption,
                  share_to_feed=str(options['share_to_feed']).lower(), thumb_offset=offset)
    return review, fields


def post(url, token, data, upload=False, offset=0):
    headers = {'Authorization': ('OAuth ' if upload else 'Bearer ') + token}
    if upload:
        headers.update(offset=str(offset), file_size=str(len(data)), **{'Content-Type': 'application/octet-stream'})
        data = data[offset:]
    try:
        response = requests.post(url, headers=headers, data=data, timeout=(180 if upload else 10, 180), allow_redirects=False)
        result = response.json()
    except (ValueError, requests.RequestException) as exc:
        raise ValueError(f'Meta response uncertain ({type(exc).__name__}). Reconcile before retrying.') from None
    if not isinstance(result, dict) or not response.ok or 'error' in result:
        error = result.get('error') if isinstance(result, dict) else None
        if not isinstance(error, dict):
            error = result if isinstance(result, dict) else {}
        detail = codes(error)
        if error.get('type') == 'ProcessingFailedError':
            detail['type'] = 'ProcessingFailedError'
        stage = 'binary upload' if upload else 'Graph request'
        raise ValueError(f'Meta rejected the {stage} with HTTP {response.status_code} {json.dumps(detail)}.')
    return result


def run(episode, revision, publish=False, resume=False):
    expected, account_id = ig.destination()
    review, fields = prepare(episode, revision)
    print(review['review_id'], expected, review['schedule'], fields, flush=True)
    if not publish:
        return
    if ig.destination() != (expected, account_id):
        raise ValueError('Account settings changed. Review the destination.')
    twoeng.resolve()
    token = ig.saved_token()
    ig.verify(token)
    base = 'https://graph.instagram.com' if token.startswith('IG') else 'https://graph.facebook.com'
    endpoint = f'{base}/v27.0/{account_id}'
    recent = ig.read_graph(base, account_id + '/media', 'id,caption', token)
    if any(item.get('caption') == fields['caption'] for item in recent['data']):
        raise ValueError('Matching caption already on Instagram. Check for a duplicate.')
    video = (channel.OUT / episode / channel.MOVIE).read_bytes()
    if hashlib.sha256(video).hexdigest() != review['files'][channel.MOVIE]:
        raise ValueError('Master changed.')
    folder = channel.ROOT / 'releases' / episode / revision
    attempt = folder / 'instagram-attempt.json'
    log = folder / (instagram_browser.PLATFORM + '.json')
    record = dict(review_id=review['review_id'], account_id=account_id, username=expected,
                  master=review['files'][channel.MOVIE], time=now(), status='creating container')
    if prepare(episode, revision) != (review, fields):
        raise ValueError('Review changed before upload.')
    offset = 0
    if resume:
        # A partial upload may be resumed only for the same approved media.
        saved = channel.read(attempt)
        if (saved['status'] not in ('uploading', 'processing')
                or any(record[key] != saved[key] for key in ('review_id', 'account_id', 'master'))):
            raise ValueError('The existing attempt cannot be resumed.')
        record = saved
        container = record['container_id']
        uri = f'https://rupload.facebook.com/ig-api-upload/v27.0/{container}'
        progress = progress_report(base, container, token)
        if progress['status_code'] not in ('FINISHED', 'IN_PROGRESS'):
            raise ValueError('Check the existing container before proceeding.')
        # FINISHED marks a ready Reel even if the temporary upload has been discarded.
        if progress['status_code'] == 'FINISHED':
            offset = len(video)
        else:
            phase = progress.get('uploading_phase', {})
            offset = phase.get('bytes_transferred')
            if (type(offset) is not int or not 0 < offset <= len(video)
                    or phase.get('source_file_size', len(video)) != len(video)
                    or phase.get('status') == 'error'):
                raise ValueError('Unverified transfer progress. Check instagram-status before retrying.')
        print('Existing container:', progress['status_code'], flush=True)
    else:
        with attempt.open('x', encoding='utf8') as stream:
            json.dump(record, stream)
        created = post(endpoint + '/media', token, fields)
        container = str(created['id'])
        uri = created['uri']
    if (not container.isdecimal() or urlsplit(uri).scheme != 'https'
            or urlsplit(uri).netloc != 'rupload.facebook.com' or urlsplit(uri).path.split('/')[-1] != container):
        raise ValueError('Unexpected Meta upload endpoint.')
    record.update(container_id=container, status='uploading')
    channel.save(attempt, record)
    if offset < len(video):
        try:
            if post(uri, token, video, upload=True, offset=offset).get('success') is not True:
                raise ValueError('Upload unconfirmed.')
        except ValueError:
            try:
                record['diagnostics'] = progress_report(base, container, token)
                channel.save(attempt, record)
                print(json.dumps(record['diagnostics'], indent=2), flush=True)
            except (OSError, ValueError):
                print('Transfer status unavailable. Check the saved attempt.', flush=True)
            print('Read-only check: python studio.py upload instagram-status', container, flush=True)
            raise
    record.update(status='processing')
    channel.save(attempt, record)
    print('Reel uploaded. Waiting for Meta processing.', flush=True)
    for _ in range(30):
        state = ig.read_graph(base, container, 'status_code', token)['status_code']
        if state == 'FINISHED':
            break
        if state != 'IN_PROGRESS':
            raise ValueError(f'Meta container status {state}. Check the attempt.')
        time.sleep(10)
    else:
        raise ValueError('Processing timed out. Check the container before retrying.')
    ig.verify(token)
    if prepare(episode, revision) != (review, fields):
        raise ValueError('Review changed before publishing.')
    record.update(status='unconfirmed', time=now())
    # Reserve the release before the irreversible call. Never blindly retry it.
    with log.open('x', encoding='utf8') as stream:
        json.dump(record, stream)
    result = post(endpoint + '/media_publish', token, {'creation_id': container})
    record.update(id=str(result['id']), time=now())
    channel.save(log, record)
    info = ig.read_graph(base, record['id'], 'id,username,permalink,caption,media_product_type,timestamp', token)
    if (info['username'].lower() != expected or info['id'] != record['id']
            or info['media_product_type'] != 'REELS' or info['caption'] != fields['caption']):
        raise ValueError('Published media needs verification. Do not resubmit.')
    record.update(status='published', url=info['permalink'], time=info['timestamp'])
    channel.save(log, record)
    channel.save(attempt, record)
    print('Verified', record['url'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', choices=channel.plans())
    parser.add_argument('revision')
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--resume', action='store_true', help='Continue the same verified container')
    try:
        run(**vars(parser.parse_args()))
    except (ValueError, OSError, KeyError) as exc:
        raise SystemExit(f'{exc} Check the release log before any retry.') from None
