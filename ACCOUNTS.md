# Uploader setup for Jayant and his coding assistant

The video maker works without a social login. Use this guide on a Windows PC that will publish for TwoEngineersOneLab. One person should operate each release. Your copy of the repository cannot see another computer's release log.

## 1. Prepare the folder

Use the extracted studio folder or a clone of the public repository. Existing clones can run `git pull --ff-only` first. Use Python 3.9 or newer with pip and venv. Open PowerShell in the folder containing studio.py.

If Aaron sent the prepared ZIP, its root .env already contains the three destination identifiers. If he sent just the .env, place it beside studio.py. Do not overwrite a different operator's settings. File Explorer may hide extensions, so check for an accidental .env.txt.

~~~powershell
python studio.py accounts
python studio.py upload doctor
python studio.py upload --help
python studio.py times
~~~

The first command installs the upload libraries in a local Python 3.11 environment. It creates .env from [.env.example](.env.example) **only when missing**. It skips speech models and video generation. The doctor checks local prerequisites only. A missing OAuth file is normal before step 3. Neither command signs in or posts.

| Field | What to enter if blank |
| --- | --- |
| YOUTUBE_CHANNEL_ID | The channel ID beginning with UC, from the channel's advanced settings |
| INSTAGRAM_USERNAME | The channel handle without the @ |
| INSTAGRAM_ACCOUNT_ID | The numeric professional account ID for Meta's publishing API. A Reel ID is a different identifier. |

Use one unquoted value per line. Leave unused destinations blank. Older local/accounts.json configurations still work. Resolve conflicting destinations before proceeding. Never store tokens, passwords, cookies or client secrets in .env, episode files, chat or Git. The shared file identifies the channel. Each operator needs their own authorized access.

## 2. Set up the dedicated browser

The operator creates a Brave profile named **TwoEng** at the normal Brave installation location. Use exactly one profile with this name. Sign in manually to the channel accounts you are authorized to manage. Confirm the visible YouTube channel and Instagram handle. Run the doctor again. If the profile is missing or ambiguous, stop and fix its name. Never substitute a personal profile.

## 3. Connect YouTube when needed

Follow Google's [YouTube Data API setup](https://developers.google.com/youtube/v3/getting-started) and [desktop OAuth guide](https://developers.google.com/identity/protocols/oauth2/native-app). Use an authorized Google Cloud project with YouTube Data API v3 enabled and a Desktop app OAuth client. The operator places the downloaded client JSON outside the repository at this exact path.

~~~text
%LOCALAPPDATA%\TwoEngineersOneLab\youtube-desktop.json
~~~

The doctor checks file presence only. The approved scheduling command opens the sign-in flow in TwoEng. Choose the correct channel and complete consent there. The uploader checks the channel ID and the display name Two Engineers One Lab. If Google denies access, ask the project owner to confirm permissions. Never paste the JSON into a prompt.

## 4. Connect Instagram when needed

The operator obtains an authorized professional-account token with publishing access through the team's Meta app in TwoEng. See [Meta's Instagram publishing guide](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing/) and [Meta's Reel publishing example](https://www.postman.com/meta/instagram/request/gabnx7r/publish-reel).

**Operator only.** Run the following command in an interactive Windows terminal. Paste the token into the hidden prompt. Do not put it on the command line or send it to the assistant.

~~~powershell
.venv\Scripts\python.exe scripts\instagram_connect.py --setup
~~~

This checks the account ID, handle and publishing quota before saving the token in Windows Credential Manager for this Windows user. To repeat the read-only check without changing the saved token, run the same command without `--setup`. If access expires, repeat the interactive setup with a fresh authorized token. When the API is unavailable, the supervised browser helper remains available for a separately approved manual release.

**The setup task ends here.** Report which local checks passed and which operator steps remain. Never treat a credential or a successful connection as approval to post.

## 5. Prepare one release after a separate request

First run `python studio.py times` and follow [the timing guide](LEARNING.md). Compare audience activity and scheduled content separately for YouTube and Instagram. If the suggested times differ, use separate platform reviews and approval for each. An empty clone starts with experimental slots in IST. The command never schedules a post.

Create or open an episode on the publishing PC. New plans inherit configured IDs. Older plans must be updated explicitly. Check the actual episode.json, MP4, cover, copy, account and schedule. A file received privately from another machine may have changed. Check the live channel for duplicates.

- Keep only the requested platforms in posts. Keep the English narration disclosure in each caption. Use production stage and an ISO 8601 schedule with an explicit UTC offset. Leave tests private.
- For YouTube the schedule is the future publication time. The optional youtube object supports categoryId, tags, defaultLanguage, defaultAudioLanguage, selfDeclaredMadeForKids and cover_sha256. To request a cover, include the SHA-256 of the reviewed cover.jpg. Verify the audience setting with the owner.
- For the Instagram API, keep the generated instagram object. Confirm account_id, share_to_feed and thumb_offset in milliseconds. The frame must fall inside the clip. Keep the generated timing text. Set publish_until to a time after schedule, at most ten minutes later, also with a UTC offset. For example, a window starting at 18:30 IST can close at 18:40 IST on the same day. The CLI checks this window before upload and before submitting the post. It does not start a scheduler. An authorized operator or an explicitly configured one-time local task must run it inside the window.
- For the supervised Instagram browser flow, omit the instagram object, keep instagram_username and the future schedule, and use the manual helper below. Use one Instagram route per release.

Run `python studio.py review 001-topic` after metadata changes, or `python studio.py build 001-topic` after media changes. Substitute the real slug. Show Aaron the exact video, cover, title, captions, destinations, timing, feed choice and review ID. Wait for his explicit approval. Any change requires another review.

Only after the actual owner confirmation, record it locally at `releases/<slug>/<first 12 characters of review ID>/approval.json`. Include the full review_id, owner Aaron, booleans approved and checks_resolved, and the exact confirmation text in confirmation. Verify the original confirmation. A file cannot grant permission.

## 6. Check and publish the approved revision

Replace the slug and SHORT_ID below. Run only commands for approved destinations. The local checks enforce the approval and timing rules, including the Instagram window. Without the final action flag the uploader prints the proposed request and stops.

~~~powershell
python studio.py upload youtube 001-topic SHORT_ID
python studio.py upload instagram 001-topic SHORT_ID
~~~

For an authorized release only, append `--schedule` to the YouTube command or `--publish` to the Instagram command. For the supervised Instagram route, use `.venv\Scripts\python.exe scripts\instagram_browser.py 001-topic SHORT_ID --open` instead. The operator checks the preview and clicks Share once at the approved time.

Verify the result on the platform and in releases/. A failed thumbnail step may follow a successful video upload. Never repost to fix a thumbnail. For any uncertain outcome, check the live platform and attempt records before acting. Instagram's `--resume` is only for a verified unfinished upload of the same reviewed bytes and container, alongside `--publish`. Never retry an uncertain publish call.

The command dispatcher is [scripts/uploader.py](scripts/uploader.py). It calls [youtube_upload.py](scripts/youtube_upload.py) or [instagram_upload.py](scripts/instagram_upload.py). The shared [release check](scripts/release_check.py) protects both paths. Keep the complete folder together.

## 7. Diagnose a failed Instagram upload

Keep the originals, project files, .env and release records. For a Git checkout with local changes, preserve them before running `git pull --ff-only`. Unpack ZIP updates in a separate folder. The commands below work independently of the episode name. Run them once per affected video, replacing the path and CONTAINER_ID.

~~~powershell
python studio.py upload inspect "C:\Videos\episode.mp4"
python studio.py upload instagram-status CONTAINER_ID
~~~

The first command checks local media properties without sending the file. Warnings cover a subset of [Meta's Reel specifications](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media). Passing these checks cannot guarantee acceptance. An HTTP 400 or ProcessingFailedError alone does not establish a timeout.

The second command uses the saved Windows login for read-only checks. Find `container_id` in `releases/<slug>/<revision>/instagram-attempt.json`. For other upload scripts use the creation ID returned by POST /media for that specific attempt. Never substitute the account ID. If the ID is missing, inspect the existing local logs. Do not send another file to obtain an ID.

Compare the live profile and release records with the exact video. Follow [Meta's container state](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-container).

- PUBLISHED means verify the live link and stop. FINISHED means the upload is ready. Check whether publication was already requested before taking any action.
- IN_PROGRESS means wait and check again. A missing byte count is unknown. Zero bytes means Meta recorded no progress at that check. Never restart blindly.
- ERROR or EXPIRED means stop using that container. Preserve the failed attempt. Investigate the numeric codes before preparing a new reviewed release.
- Share only the file summary, HTTP status, numeric error codes, container state and byte counts. Keep raw responses, URLs with credentials, tokens and headers private.

If the file needs converting, this optional local command creates a **separate** H.264/AAC copy with fast start and no edit lists. It preserves the original and refuses to replace an existing output.

~~~powershell
python studio.py upload inspect "C:\Videos\episode.mp4" --output "C:\Videos\episode-review.mp4"
~~~

Watch the copy for framing and audio sync. It is a new candidate for review. The publisher still uses the reviewed master. Never swap a file under an existing approval. Even a test upload transfers media to Meta. Stop diagnosis before transmission, hosting, retries or publishing.
