"""Prepare an approved Reel for supervised posting in Brave TwoEng."""
import argparse
from datetime import datetime
import json
import re
import time

import channel
import channel_accounts
import release_check
import twoeng

PLATFORM = 'Instagram Reels'


def prepare(episode, revision):
    review = release_check.check(episode, revision, datetime.now().astimezone(), PLATFORM)
    plan = channel.plans()[episode]
    handle = channel.read(plan).get('instagram_username')
    configured = channel_accounts.load(channel.ROOT).get('instagram_username')
    if configured and configured != str(handle).lower():
        raise ValueError('The configured Instagram account differs from this review.')
    if (review['profile'] != 'TwoEng' or review['episode'] != episode
            or channel.digest(plan) != review['plan']):
        raise ValueError('Review changed or wrong profile. Stop and review again.')
    if not isinstance(handle, str) or not re.fullmatch(r'[a-zA-Z0-9_.]{1,30}', handle):
        raise ValueError('Set instagram_username without @ in episode.json and review again.')
    return review, handle.lower()


def copy_text(text):
    import win32clipboard as clipboard
    clipboard.OpenClipboard()
    try:
        clipboard.EmptyClipboard()
        clipboard.SetClipboardText(text, clipboard.CF_UNICODETEXT)
    finally:
        clipboard.CloseClipboard()


def run(episode, revision, open_browser=False):
    review, handle = prepare(episode, revision)
    movie = channel.OUT / episode / channel.MOVIE
    caption = review['posts'][PLATFORM]
    when = datetime.fromisoformat(review['schedule'])
    print(review['review_id'], '@' + handle, when.isoformat(), movie, caption, sep='\n')
    if not open_browser:
        return
    # The manual flow needs lead time before the scheduled click. Windowed
    # API releases should use instagram_upload.py instead, never both routes.
    if 'publish_until' in channel.read(channel.plans()[episode]).get('instagram', {}):
        raise ValueError('Use the approved API window or review a separate manual release.')

    def recheck():
        if prepare(episode, revision) != (review, handle):
            raise ValueError('Release changed. Discard the draft.')

    twoeng.launch('instagram')
    active = input('Check the active Instagram profile. Type its username here > ')
    if active.strip().removeprefix('@').lower() != handle:
        raise ValueError('Account mismatch. Stop here.')
    recheck()
    copy_text(str(movie))
    input('Choose Create, select a file from your computer and paste the copied path. '
          'Keep the original vertical frame. Press Enter here when ready for the caption. ')
    recheck()
    copy_text(caption)
    input('Paste the copied caption. Verify the entire caption, preview, settings and account. '
          'Leave Share untouched and press Enter here for the final check. ')

    # Keep the shared preflight strictly before the scheduled time.
    remaining = (when - datetime.now().astimezone()).total_seconds()
    if remaining > 5:
        print('Waiting for the final check. Leave the draft open.')
        time.sleep(remaining - 5)
    recheck()
    if not 0 < (when - datetime.now().astimezone()).total_seconds() <= 6:
        raise ValueError('Schedule missed or clock changed. Review a new time.')

    log = channel.ROOT / 'releases' / episode / revision / (PLATFORM + '.json')
    record = dict(review_id=review['review_id'], username=handle, schedule=review['schedule'],
                  status='unconfirmed', time=datetime.now().astimezone().isoformat())
    # Reserve the attempt before Share. A crash or ambiguous outcome blocks retries.
    with log.open('x', encoding='utf8') as stream:
        json.dump(record, stream, indent=2)
    print(f'Click Share once at {when.isoformat()} on @{handle}. Skip if the time passes.')
    url = input('After verifying the live Reel, paste its permalink here, or leave blank if unsure > ').strip()
    match = re.fullmatch(r'https://(?:www\.)?instagram\.com/reel/([\w-]+)/?(?:\?[^#\s]*)?', url, re.ASCII)
    if not match:
        raise ValueError('Unconfirmed. Check Instagram and reconcile the log before any retry.')
    code = match.group(1)
    record.update(status='published', shortcode=code, url=f'https://www.instagram.com/reel/{code}/',
                  time=datetime.now().astimezone().isoformat())
    channel.save(log, record)
    print('Recorded', record['url'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', choices=channel.plans())
    parser.add_argument('revision')
    parser.add_argument('--open', action='store_true', help='Open Instagram and use the Windows clipboard')
    args = parser.parse_args()
    try:
        run(args.episode, args.revision, args.open)
    except (ValueError, OSError, EOFError, KeyboardInterrupt) as exc:
        raise SystemExit(f'Stopped. Check the release record before retrying. {exc}') from None
