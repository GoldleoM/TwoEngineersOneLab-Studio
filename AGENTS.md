# Make a TwoEngineersOneLab Short

## If the user asks for upload setup

Read [ACCOUNTS.md](ACCOUNTS.md) first. Use the Windows setup checklist there. Run `python studio.py accounts` and `python studio.py upload doctor` in this folder. Preserve a supplied .env. Report missing settings by **name only**. The three destination identifiers are the only allowed fields. Keep the user's token, OAuth file contents and browser session out of chat, logs and Git. The operator completes interactive authentication privately. Do not render, create approval files, schedule or upload anything for a setup request. Stop after the local checks unless the operator explicitly requests a live account check.

## When an Instagram upload fails

Follow section 7 of [ACCOUNTS.md](ACCOUNTS.md). Inspect each local file separately. For a requested live diagnosis, read the existing container for that exact file. Save no raw error bodies. Report numeric codes, transfer progress and file warnings. Separate observations from guesses. Never perform a test upload, retry, host a file publicly or publish during diagnosis. A replacement encode needs fresh review.

## Before recommending an upload time

Run `python studio.py times` and read the timing section of [LEARNING.md](LEARNING.md). If available, also check the signed-in channel's audience activity and existing schedule on each platform. Compare Shorts engaged views and Reels reach separately. Never assume another checkout has the same private history. If evidence is thin, alternate **6:30 PM and 9:30 PM IST** on comparable posts. Use **1 PM IST** as an optional third test. Explain the evidence or uncertainty behind the proposed slot. Show an exact future date, platform, local time and UTC offset. A calendar suggestion never grants approval. Keep the schedule blank during draft creation.

## For a video request

When asked to make a video, carry the request through research, script, custom visuals, render and review in this working directory. Deliver files. A script alone is incomplete unless the user only requested writing. Use the existing local tools and free assets. Never publish, sign in, open a profile or set a schedule as a side effect of video creation.

## Start with the story

1. Run `python studio.py status` from the repository root. Setup is automatic. On systems where Python is called python3 or py, substitute the available launcher. Read `learning/NEXT.md`, `episodes/library.json` and [LEARNING.md](LEARNING.md). Check for repeats. Choose the next unused three-digit number and a short lowercase slug. Leave 000-demo alone.
2. Use `python studio.py new 001-topic --format story` or `--format build` for a real project. Use the actual new slug throughout. Use `--test` for experiments. Keep stage production for ordinary drafts. This only affects the review dashboard.
3. Inspect relevant user-provided code and original documentation. For science or technology, check primary sources, including limitations. Save the links and exactly what each supports. Do not imply Aaron or Jayant built, tested or observed something without evidence. If a premise cannot be verified, narrow the claim or present a clearly labeled thought experiment. Never fabricate a source.
4. Save `STORY.md` inside the episode with three opening ideas, the chosen visual question, key evidence, caveats, one retention hypothesis and a follow-up. Write a natural English script for curious, non-specialist viewers. Use a visible surprise, a moment to predict, one clear explanation and a payoff. Give jokes and answers room to land. Try 35–60 seconds unless the user specifies another length. Vary the rhythm. Avoid long introductions, generic hype, filler and repeated logos.
5. Aaron studies computer science and wears brown. Jayant studies electronics and wears mint. His name sounds like “Juh-yunt”. Keep the [original faces and proportions](assets/hosts/model-sheet.jpg). Use a narrator in English and English subtitles. Keep the synthetic narration disclosure in the post copy only. No host voice cloning.

## Write the plan

Fill `episodes/<slug>/episode.json` using [the working example](examples/episode.json) as a schema. Keep the new plan's stage, account fields and empty schedule. Include title, question, hypothesis, sources as pairs of HTTPS link or local evidence path and supported claim, review caveats, followups, and destination copy. Write separate copy for YouTube Shorts and Instagram Reels. Both need the exact words “AI-generated narration”. Prefer a few specific topical tags. Avoid clickbait and misleading claims.

Use `narrator` set to `default`, `delivery` set to `paced` and about 145–155 wpm to start. Optional cleared synthetic references named M1.wav, M3.wav or M5.wav in local/narrator must be longer than five seconds. Only select one that exists. Compare available readings with `python studio.py audition 001-topic`. Never request passwords, browser cookies or personal voice samples.

Each shot is a JSON object. Here is a single shot.

~~~json
{
  "beat": "prediction",
  "scene": "jayant",
  "pose": "smirk",
  "label": "WHICH ONE BLINKS?",
  "line": "Make your guess. | Now watch the tip.",
  "gap": 0.58,
  "punch": [1, 1.12, 355, 520],
  "fx": [[1, "click_001"]]
}
~~~

- Split spoken lines into caption groups with a vertical bar. Each group has a 36-character maximum. Aim for one short readable thought per group. Keep the gap between 0.02 and 2 seconds. Use optional say for phonetic spellings, with the same meaning and timing. Change the seed to retry a weak take.
- A punch is a zero-based caption index, zoom from 1 to 1.5, and focal x and y. Anchor each effect to a zero-based caption index and a clip stem from assets/sfx. Choose sounds for real actions. Avoid constant clicks.
- Choose a plan-level cover_second inside the clip. The cover omits captions, so the scene should communicate the hook on its own.

## Animate the explanation

Use different shots for the challenge, action and proof. Show the mechanism moving and match its timing to the narration. Build subject-specific animation when the available scenes do not demonstrate the idea. Use cuts, poses, brief holds, anticipation and camera motion where they help. Avoid slideshows.

| Scene | Use |
| --- | --- |
| lab, aaron, jayant | Both hosts or a close-up. Single-host poses include smile, smirk, laugh and gasp. |
| board, cursor, camera, remote, eye, compare, spectrum, filter | Hardware and light demonstrations |
| diagram, timeline | Supply nodes with one to three steps for diagram, two to four short labels for timeline |
| custom | The example animates binary lamps. Use private scene code below for a new subject. |

More specialized scenes are in scripts/channel_scenes.py and scripts/mirror_stage.py. Inspect their specific subject and cue requirements before using them. Keep the shared renderer and character designs stable.

For original animation write a trusted local `episodes/001-topic/scene.py` with `def draw(shot, now, t, u)`. Set scene to custom and props to `{"module":"001-topic","action":"reveal"}`, replacing 001-topic with this episode's slug. Use props.action to dispatch different shots. The file runs as Python. Inspect any code you did not write before use. Keep new work inside the private episode directory.

Use scripts/custom_scenes.py for an example of Skia drawing on the shared pilot canvas. Coordinates are 720 × 1280. now is absolute seconds, t is shot seconds and u is normalized progress. Use shot['cues'] for aligned phrase start times. The default stage provides a heading around y=214 and subtitles around y=997. Keep key details between y=290 and 880 and away from the right edge. Use pilot.begin and pilot.end in matched pairs. Use pilot.hero for the saved host art.

## Verify and deliver

Run `python studio.py check 001-topic`, then `python studio.py preview 001-topic`. Inspect storyboard.jpg, cover.jpg, edit.json and English.srt under renders/channel/001-topic. Review misheard words, alignment shifts above 0.4 seconds, captions flagged quick and long silences. Inspect the voice and mix when playback is available. Revise and rerun as necessary.

Run `python studio.py build 001-topic`. Check the decoded report, representative frames and review page. Give the user direct local links to TwoEngineersOneLab.mp4, cover.jpg and the review dashboard, plus duration, sources and unresolved checks. Disclose any part you could not verify. Stop at review. For a separate explicit channel release request follow [ACCOUNTS.md](ACCOUNTS.md). A previous approval never covers a new revision.
