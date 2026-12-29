"""One entry point for a reviewed release. The default path never logs in or posts."""
import argparse
import os
from pathlib import Path
import sys

import channel_accounts
import twoeng


def doctor():
    settings = channel_accounts.load()
    for name in channel_accounts.FIELDS:
        print(name, 'configured' if settings.get(name.lower()) else 'blank')
    if sys.platform != 'win32':
        print('Windows is required for the dedicated Brave profile and credential store.')
        return
    try:
        twoeng.resolve()
        print('Brave TwoEng found.')
    except (SystemExit, OSError, KeyError, ValueError):
        print('Check the Brave installation and dedicated TwoEng profile.')
    folder = Path(os.environ['LOCALAPPDATA'])/'TwoEngineersOneLab'
    print('YouTube desktop client file', 'present' if (folder/'youtube-desktop.json').is_file() else 'missing')
    print('Local checks only. No access token read, login, API request or upload.')


def main(argv=None):
    # Before setting a schedule run python studio.py times and read LEARNING.md.
    # 18:30 and 21:30 IST are experiments. A suggestion cannot authorize release.
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('doctor', help='check destination configuration and local prerequisites')
    inspect = sub.add_parser('inspect', help='check a local Reel without uploading it')
    inspect.add_argument('file', type=Path)
    inspect.add_argument('--output', type=Path, help='write a separate 1080p MP4 for review')
    status = sub.add_parser('instagram-status', help='read an existing Meta container without posting')
    status.add_argument('container', help='numeric creation ID from the failed attempt')
    for platform, flag in [('youtube','--schedule'), ('instagram','--publish')]:
        command = sub.add_parser(platform, allow_abbrev=False, help='check one approved release')
        command.add_argument('episode')
        command.add_argument('revision', help='first 12 characters of the approved review ID')
        command.add_argument(flag, action='store_true', help='perform the approved upload')
        if platform == 'instagram':
            command.add_argument('--resume', action='store_true',
                                 help='continue an identified, unfinished upload of the same bytes')
    args = parser.parse_args(argv)
    if args.action == 'doctor':
        return doctor()
    if args.action == 'inspect':
        import reel_check
        return reel_check.inspect(args.file, args.output)
    if args.action == 'instagram-status':
        import instagram_upload
        return instagram_upload.check_status(args.container)
    import channel
    if args.episode not in channel.plans():
        raise ValueError('Unknown local episode. Check the slug and clone.')
    if args.action == 'youtube':
        import youtube_upload
        return youtube_upload.run(args.episode, args.revision, schedule=args.schedule)
    if args.resume and not args.publish:
        parser.error('--resume requires --publish and an existing unfinished attempt')
    import instagram_upload
    return instagram_upload.run(args.episode, args.revision, publish=args.publish, resume=args.resume)


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        # Third-party exception bodies may contain authorization URLs.
        raise SystemExit(f'{type(error).__name__}. Inspect release records and platform before retrying.') from None
