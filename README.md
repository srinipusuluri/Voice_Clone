# Voice Clone — your voice + an image + a script → a narrated MP4

Record about 30 seconds of your voice once. Then give the app an image and a script, and it produces
a ~1-minute MP4: your image with a slow zoom, burned-in captions, and **narration in your own voice**.

Everything runs **locally on your computer** using [Chatterbox](https://github.com/resemble-ai/chatterbox)
(MIT licence). Your voice and images are never uploaded, there is no API key, and it costs nothing to run.
(The model files, about 2 GB, are downloaded from Hugging Face the first time you use it.)

![Voice Studio UI](docs/ui.png)

## Flow diagram

```mermaid
flowchart TD
A["🎙️ 1. Select a voice<br/>record or upload a 10–30 s sample"] --> C
B["🖼️ 2. Select an image<br/>slide, infographic or photo"] --> C
C["🧬 3. Clone the voice<br/>Chatterbox learns your tone, pace and energy"] --> D
D["📝 4. Paste your script<br/>about 150 words = 1 minute"] --> E
E["▶️ 5. Run: Generate 1-minute MP4"] --> F
subgraph P["Under the hood - all local, nothing uploaded"]
direction TB
F["Script split into sentences"] --> G["Each sentence spoken in YOUR cloned voice"]
G --> H["Image + slow zoom + burned-in captions"]
H --> I["ffmpeg joins video + audio"]
end
I --> J(["🎬 1-minute MP4 narrated in your own voice<br/>saved to outputs/"])
J --> K["📤 Share it: explain simple ideas, teach, post anywhere"]
```

## Requirements
- macOS on Apple Silicon (uses the GPU via MPS; it also falls back to CPU, just slower)
- [Homebrew](https://brew.sh), then: `brew install ffmpeg python@3.11`
- About 5 GB of free disk space (PyTorch + model)

> Python **3.11** is needed because Chatterbox does not support newer Python versions yet.

## Install
```bash
git clone https://github.com/srinipusuluri/Voice_Clone.git
cd Voice_Clone
./setup.sh
```

## Use it — the web UI
```bash
./run.sh
```
Open <http://127.0.0.1:7860> (it opens automatically), then:

1. **Your voice sample** — record with the microphone, or upload a 10–30 second clip. Use a quiet room
   and speak naturally in the tone you want your narration to have.
2. **Image** — drop in any picture (a slide, infographic, photo…).
3. **Script** — paste your narration. About **150 words ≈ 1 minute**; the page shows a live estimate.
4. *(optional)* **Preview my voice** to hear the first sentence before the full render.
5. **Generate 1-minute MP4** — the finished video appears on the page and is saved in `outputs/`.

Voice settings (open the accordion):
| Setting | Effect |
|---|---|
| Expressiveness | Higher = more emotion / drama. Raise it if the clone sounds flat. |
| Pace / guidance | Lower = slower, more deliberate delivery. |
| Burn captions | Shows the spoken sentence at the bottom of the video. |

## Use it — the console (no UI)
Save your voice once as `my_voice.mp3` (or `.wav`) in this folder — the UI's recording can be downloaded with
the download icon on the audio player. Then:

```bash
./make_video.sh                         # asks for the image path, then lets you paste the script
./make_video.sh image.png script.txt    # script from a file (or pass the text itself in quotes)
```
Options: `-o out.mp4`, `--no-captions`, `--voice other.wav`, `--expr 0.6`, `--cfg 0.4`.

## Try the included example
```bash
./make_video.sh examples/images/entanglement.png examples/script_entanglement.txt
```
`examples/images/` has three sample images; `examples/script_entanglement.txt` is a ~135-word script for the
entanglement image (about 54 s of speech).

## Tips for a good clone
- Record in a quiet room, a hand's width from the mic, no background music.
- Speak the way you want the video to sound — the model copies your tone, pace and energy.
- Clean 20–30 s works better than a long noisy clip. Only the first 30 s are used.
- Write scripts the way you speak: short sentences, spell out numbers and acronyms ("A I" if "AI" sounds odd).
- A 1-minute video takes a few minutes to generate on an M-series Mac (longer the first time, while the model downloads).

## How it works
1. Your sample is converted to mono 24 kHz and loudness-normalised.
2. The script is split into sentences and spoken one by one by Chatterbox, conditioned on your voice.
3. The image is placed over a blurred copy of itself with a slow zoom, captions are timed to each sentence,
   and ffmpeg muxes video + audio into an H.264/AAC MP4.

## Files
| File | Purpose |
|---|---|
| `app.py` | Gradio web UI and the voice/video pipeline |
| `make_video.py`, `make_video.sh` | Console version of the same pipeline |
| `run.sh`, `setup.sh` | Start the UI / one-time install |
| `requirements.txt` | Pinned Python dependencies |
| `examples/` | Sample images and a sample script |

## Responsible use
Only clone **your own voice**, or a voice you have explicit permission to use. Don't use cloned voices to
impersonate or mislead people. Chatterbox adds an inaudible watermark to generated audio.

## Licence
Code in this repo: MIT. Chatterbox (MIT) and the other dependencies keep their own licences.

---

## 📬 Connect with me

Suggestions, questions or job opportunities? Reach me on LinkedIn: **[Srinivasa Pusuluri](https://www.linkedin.com/in/pusulurisrinivasa/)**
