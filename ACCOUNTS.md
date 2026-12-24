# Optional channel setup

Making videos requires no credentials. Keep distribution on the authorized operator's computer. Only the channel owner can authorize a release. A clone contains no login or posting access.

## Windows setup

Run `python studio.py accounts` to install the optional account libraries and create `local/accounts.json` if missing. Fill in only the verified YouTube channel ID and Instagram username without @. They are copied into new episode plans. Update older plans explicitly before review. Keep secrets, desktop OAuth client files and browser sessions outside the repository. Never share a password with an assistant.

The helpers expect a dedicated Brave profile named TwoEng. Sign in yourself and verify the visible identity on each platform. Check the profile path with `.venv\Scripts\python.exe scripts\twoeng.py check`. Do not use another profile as a fallback.

For YouTube, use an authorized desktop OAuth client for the YouTube Data API. Keep its file at `%LOCALAPPDATA%\TwoEngineersOneLab\youtube-desktop.json`. The uploader checks both the ID and channel name. For Instagram, the supervised helper uses the Windows clipboard and asks the operator to verify the active handle.

## Approval for one release

1. Select only the approved destinations in posts. Set a future ISO 8601 schedule including its UTC offset. For a YouTube cover request, set youtube.cover_sha256 to the SHA-256 of the reviewed cover.jpg. The separate youtube object can also hold tags, categoryId, defaultLanguage, defaultAudioLanguage and selfDeclaredMadeForKids. Verify those choices with the owner.
2. Run `python studio.py review 001-topic` after changes to metadata. Build again for any media change. Show the exact master, cover, title, copy, account, time and review ID to Aaron. Resolve all checks. Test drafts cannot be published.
3. Only after explicit owner confirmation for that revision, record it locally at `releases/<slug>/<first 12 characters of review ID>/approval.json`. Record the full review_id, owner Aaron, booleans approved and checks_resolved, and the actual confirmation text in confirmation. A file on disk cannot establish the owner's consent. Check the original message. Never create a confirmation on the owner's behalf.
4. Use the preflight below with the actual slug, short revision and platform. Without the extra flags the platform commands only perform local checks.

~~~powershell
.venv\Scripts\python.exe scripts\release_check.py 001-topic SHORT_ID --platform "YouTube Shorts"
.venv\Scripts\python.exe scripts\youtube_upload.py 001-topic SHORT_ID
.venv\Scripts\python.exe scripts\instagram_browser.py 001-topic SHORT_ID
~~~

Only an authorized operator may add `--schedule` to the YouTube command or `--open` to the Instagram command after approval. The latter opens a supervised flow. The operator reviews the Reel and clicks Share once at the approved time. A cover request and a video upload have separate results. Check the platform and release log after any interruption. Never retry an uncertain upload or duplicate a video to repair a cover. Reconcile shared channel activity with the other operator because local histories are independent.
