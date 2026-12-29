"""Verify the TwoEngineersOneLab Instagram identity and publishing quota, read-only."""
import argparse
from getpass import getpass
import sys

import requests
import channel_accounts

import twoeng


def destination():
    settings = channel_accounts.load()
    username = settings.get('instagram_username')
    account = settings.get('instagram_account_id')
    if not username or not account:
        raise ValueError('Set INSTAGRAM_USERNAME and INSTAGRAM_ACCOUNT_ID in .env first.')
    return username, account


def credential_name(account):
    return 'TwoEngineersOneLab/Studio/Instagram/' + account


def read_graph(base, path, fields, token):
    try:
        response = requests.get(
            f'{base}/v27.0/{path}', params={'fields': fields},
            headers={'Authorization': 'Bearer ' + token},
            allow_redirects=False, timeout=(5, 15))
        data = response.json()
    except (requests.RequestException, ValueError):
        raise ValueError('Meta request failed. Check connectivity and try again.') from None
    if not isinstance(data, dict):
        raise ValueError('Unexpected response from Meta.')
    if response.status_code != 200 or 'error' in data:
        error = data.get('error')
        code = error.get('code') if isinstance(error, dict) else None
        detail = f' (Meta error {code})' if isinstance(code, int) else ''
        raise ValueError(f'Meta rejected the {path} check{detail}. Check the token and permissions.')
    return data


def verify(token):
    username, account_id = destination()
    if not token or not token.isascii() or any(c.isspace() for c in token):
        raise ValueError('Paste only the access token.')
    # The prefix selects a host. Only the live identity response establishes the account.
    if token.startswith('IG'):
        base = 'https://graph.instagram.com'
        profile = read_graph(base, 'me', 'user_id,username', token)
        account = profile.get('user_id')
    else:
        base = 'https://graph.facebook.com'
        profile = read_graph(base, account_id, 'id,username', token)
        account = profile.get('id')
    if str(account) != account_id or str(profile.get('username')).lower() != username:
        raise ValueError('Instagram account mismatch. Check the TEOL account in TwoEng.')
    quota = read_graph(base, account_id + '/content_publishing_limit', 'quota_usage', token)
    rows = quota.get('data')
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise ValueError('Meta did not return publishing quota data.')
    used = rows[0].get('quota_usage')
    if type(used) is not int or used < 0:
        raise ValueError('Invalid publishing quota response.')
    return used


def saved_token():
    import pywintypes
    import win32cred
    _, account_id = destination()
    try:
        saved = win32cred.CredRead(credential_name(account_id), win32cred.CRED_TYPE_GENERIC)
    except pywintypes.error:
        raise ValueError('No readable Instagram credential. Run instagram_connect.py --setup.') from None
    blob = saved['CredentialBlob']
    return blob.decode('utf-16-le') if isinstance(blob, bytes) else blob


def connect(setup):
    if sys.platform != 'win32':
        raise ValueError('The uploader uses Windows Credential Manager and Brave TwoEng.')
    import win32cred
    import pywintypes
    username, account_id = destination()
    twoeng.resolve()
    if setup:
        if not sys.stdin.isatty():
            raise ValueError('Run setup in an interactive Windows terminal.')
        # Never accept tokens in an argument or in .env. A human operates the terminal.
        token = getpass('Paste the Instagram access token (hidden), then press Enter: ').strip()
    else:
        token = saved_token()
    used = verify(token)
    if destination() != (username, account_id):
        raise ValueError("Account settings changed. Recheck before setup.")
    if setup:
        try:
            win32cred.CredWrite({
                'Type': win32cred.CRED_TYPE_GENERIC,
                'TargetName': credential_name(account_id),
                'UserName': username,
                'CredentialBlob': token,
                'Persist': win32cred.CRED_PERSIST_LOCAL_MACHINE,
            }, 0)
        except pywintypes.error:
            raise ValueError('Unable to save the credential in Windows Credential Manager.') from None
        print('Saved in Windows Credential Manager for this Windows user.')
    print(f'Account verified: @{username}. Publishing quota usage: {used}.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup', action='store_true', help='Verify and store a new access token')
    try:
        connect(parser.parse_args().setup)
    except (EOFError, KeyboardInterrupt):
        raise SystemExit('Cancelled.') from None
    except ValueError as error:
        raise SystemExit(str(error)) from None
