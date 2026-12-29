"""Local destination identifiers only. No secrets, shell expansion or network access."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    'YOUTUBE_CHANNEL_ID': r'UC[A-Za-z0-9_-]{22}',
    'INSTAGRAM_USERNAME': r'[A-Za-z0-9_.]{1,30}',
    'INSTAGRAM_ACCOUNT_ID': r'[0-9]{1,30}',
}
WINDOW = 'Start Instagram at the scheduled time. Submit only before publish_until, after processing.'
IMMEDIATE = 'Publish immediately after approval and processing. Schedule is the deadline for submitting the publish request.'


def load(root=ROOT):
    """Keep earlier accounts.json checkouts working. Conflicting targets fail closed."""
    result = {}
    legacy = root/'local/accounts.json'
    if legacy.is_file():
        old = json.loads(legacy.read_text(encoding='utf-8-sig'))
        result = {k.lower(): old.get(k.lower(), '') for k in FIELDS}
    path = root/'.env'
    if path.is_file():
        seen = set()
        for i, raw in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
            if not raw.strip() or raw.lstrip().startswith('#'):
                continue
            name, sep, value = raw.partition('=')
            name, value = name.strip(), value.strip()
            if not sep or name not in FIELDS or name in seen:
                raise ValueError(f'Check .env line {i}. Use only the three names in .env.example, once each.')
            seen.add(name)
            key = name.lower()
            if value and result.get(key) and result[key] != value:
                raise ValueError(f'Conflicting {name} in .env and local/accounts.json. Verify the destination.')
            if value:
                result[key] = value
    for name, pattern in FIELDS.items():
        value = result.get(name.lower(), '')
        if not isinstance(value, str) or (value and not re.fullmatch(pattern, value)):
            raise ValueError(f'Invalid {name}. See ACCOUNTS.md.')
    if result.get('instagram_username'):
        result['instagram_username'] = result['instagram_username'].lower()
    return result


def reel_defaults(settings):
    if not settings.get('instagram_account_id'):
        return {}
    # An empty end time deliberately requires an explicit publishing decision.
    return dict(account_id=settings['instagram_account_id'], timing=WINDOW,
                publish_until='', share_to_feed=True, thumb_offset=800)


def initialize(root=ROOT):
    path = root/'.env'
    if not path.exists():
        with path.open('xb') as output:
            output.write((root/'.env.example').read_bytes())
    settings = load(root)
    for name in FIELDS:
        print(name, 'configured' if settings.get(name.lower()) else 'blank')
    print('Edit .env for your destinations. See ACCOUNTS.md. No login or upload performed.')


if __name__ == '__main__':
    try:
        initialize()
    except ValueError as error:
        raise SystemExit(str(error)) from None
