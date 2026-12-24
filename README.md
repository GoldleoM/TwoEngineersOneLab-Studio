# TwoEngineersOneLab Studio

Turn a science question or a project into a narrated 2D Short with Aaron and Jayant. A coding assistant researches the story, writes the script and draws new scenes. This repository handles speech, caption timing, animation, sound effects, video encoding, review and local episode history.

![Aaron and Jayant in the four saved expressions](assets/hosts/model-sheet.jpg)

## Make your first Short

Install Git and Python 3.9 or newer with pip and venv. Windows x64 is the tested environment. Clone the repository and open the folder in a coding assistant that can read files, write Python and run terminal commands.

~~~sh
git clone https://github.com/GoldleoM/TwoEngineersOneLab-Studio.git
cd TwoEngineersOneLab-Studio
~~~

Paste this into the assistant. Change the topic whenever you like.

> Read AGENTS.md and make a 45-second Short about why a phone camera can see a TV remote blink. Let Jayant challenge Aaron to prove it. Research the explanation, animate the experiment, render and check the English video. Give me the finished local MP4 and cover. Don't publish.

The assistant provides the writing and coding. There is no API key field and no built-in prompt chatbot. Your choice of assistant may have its own fees or limits. The renderer, speech and transcription run locally. A browser or web search tool helps the assistant check sources.

The first command prepares isolated Python 3.11 environments, FFmpeg, Skia, [Chatterbox Turbo](https://huggingface.co/ResembleAI/chatterbox-turbo) and [Whisper base](https://huggingface.co/Systran/faster-whisper-base). Allow several GB of downloads and room for models, caches and video revisions. Keep the terminal open during setup. File revisions and SHA-256 digests are in [models.json](models.json). No social account, Blender or GPU is required to render.

## Try it without an assistant

~~~sh
python studio.py demo
~~~

This renders a short binary counting example in test mode. Open [the example plan](examples/episode.json) to see how the script controls the picture. The demo stays out of the production dashboard. Its output is `renders/channel/000-demo/TwoEngineersOneLab.mp4`.

| Command | Purpose |
| --- | --- |
| `python studio.py setup` | Prepare or repair the CPU installation. Interrupted model downloads can resume. |
| `python studio.py setup --cuda` | Optional PyTorch CUDA 12.4 build for a compatible NVIDIA system. Check the reported speech device. |
| `python studio.py doctor` | Verify model checksums and refresh the dashboard. |
| `python studio.py status` | Refresh local history, review notes and learning brief. |
| `python studio.py new 001-camera` | Create a private working plan. Fill the fields before rendering. |
| `python studio.py check 001-camera` | Validate the script, cues and evidence. |
| `python studio.py preview 001-camera` | Create narration, timed captions, cover and storyboard. |
| `python studio.py build 001-camera` | Encode and decode-check a vertical 1080 × 1920, 30 fps MP4. |
| `python studio.py test` | Install the optional account libraries and run local tests with mocked platform calls. |

Open `renders/channel/index.html` for production drafts, captions, covers, research notes and review IDs. Every successful build saves a revision under `episodes/<slug>/history/`. The review tool flags possible speech mistakes and fast captions. Listen and inspect before approving a release.

## Working together

Pull updates with `git pull --ff-only`. Each checkout has its own drafts, learning records, voice cache, models and account configuration. These files stay off GitHub. To collaborate on a particular draft, privately share that episode's plan, original scene code and cleared sources. Review any received Python before running it. To review only, share the MP4 and cover privately. Pulling the repo does not synchronize private work or confer access to the channel.

- [Agent guide and shot format](AGENTS.md)
- [Episode memory and analytics](LEARNING.md)
- [Optional YouTube and Instagram setup](ACCOUNTS.md)
- [Character reference](assets/hosts/README.md) and [sound credits](assets/sfx/README.md)

No personal voice recordings, account sessions, previous releases or model weights are distributed here. The built-in Chatterbox voice is the default. Keep the model watermark and narration disclosure. Check the upstream terms of the models and supplied assets before publishing. The channel name and characters identify TwoEngineersOneLab. This repository does not grant permission to represent the channel or post on its behalf.
