"""Voice Studio - your voice + one image + a script -> ~1 minute narrated MP4.
Runs fully on this Mac (Chatterbox voice cloning, MIT licence). Your voice never leaves the machine.
Start:  ./run.sh   then open http://127.0.0.1:7860"""
import os, re, math, subprocess, tempfile, time, wave
import numpy as np
import gradio as gr
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "outputs"); os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1280, 720, 24
WPM = 150  # rough speaking speed, used only for the duration estimate

# ------------------------------------------------------------------ voice model (loaded once)
_model = None
def get_model():
    global _model
    if _model is None:
        import torch
        from chatterbox.tts import ChatterboxTTS
        dev = "mps" if torch.backends.mps.is_available() else "cpu"
        try: _model = ChatterboxTTS.from_pretrained(device=dev)
        except Exception as e:
            print("Falling back to CPU:", e); _model = ChatterboxTTS.from_pretrained(device="cpu")
    return _model

def prep_voice(path):
    """Mono 24 kHz wav, max 30 s, light loudness normalisation."""
    out = os.path.join(tempfile.mkdtemp(), "voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-t", "30", "-ac", "1", "-ar", "24000",
                    "-af", "highpass=f=70,loudnorm=I=-20:TP=-2", out], check=True)
    return out

def split_script(text, maxlen=220):
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if s.strip()]
    chunks, cur = [], ""
    for s in sents:
        if cur and len(cur) + 1 + len(s) > maxlen: chunks.append(cur); cur = s
        else: cur = (cur + " " + s).strip()
    if cur: chunks.append(cur)
    return chunks

def synth(chunks, voice_path, exaggeration, cfg, progress):
    import torch
    m = get_model(); m.prepare_conditionals(voice_path, exaggeration=exaggeration)
    sr = m.sr; parts, times, t = [], [], 0.0; gap = np.zeros(int(sr * 0.28), np.float32)
    for i, c in enumerate(chunks):
        progress((i / max(1, len(chunks)), f"Speaking {i + 1}/{len(chunks)}"))
        with torch.inference_mode(): wav = m.generate(c, exaggeration=exaggeration, cfg_weight=cfg)
        a = wav.squeeze().cpu().numpy().astype(np.float32)
        parts += [a, gap]; times.append((t, t + len(a) / sr, c)); t += (len(a) + len(gap)) / sr
    audio = np.concatenate(parts); audio /= max(1.0, np.abs(audio).max() / 0.95)
    return audio, sr, times

def write_wav(path, audio, sr):
    w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((audio * 32767).astype(np.int16).tobytes()); w.close()

# ------------------------------------------------------------------ video
def _font(size):
    import matplotlib
    return ImageFont.truetype(os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans-Bold.ttf"), size)

def wrap(draw, text, font, maxw):
    lines, cur = [], ""
    for w_ in text.split():
        t = (cur + " " + w_).strip()
        if draw.textlength(t, font=font) > maxw and cur: lines.append(cur); cur = w_
        else: cur = t
    return lines + [cur] if cur else lines

def render_video(img_path, audio, sr, times, captions, out_mp4, progress):
    dur = len(audio) / sr + 0.6
    src = Image.open(img_path).convert("RGB")
    bg = src.copy(); s = max(W / bg.width, H / bg.height); bg = bg.resize((math.ceil(bg.width * s), math.ceil(bg.height * s)))
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.eval(bg, lambda v: int(v * 0.45))
    fit = min(W / src.width, H / src.height) * 0.97; fw, fh = src.width * fit, src.height * fit
    font = _font(30); wav = os.path.join(tempfile.mkdtemp(), "a.wav"); write_wav(wav, audio, sr)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "-", "-i", wav,
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.2f}", out_mp4], stdin=subprocess.PIPE)
    N = int(dur * FPS)
    for n in range(N):
        t = n / FPS; z = 1.0 + 0.07 * (t / dur)              # slow zoom-in
        cw, ch = src.width / z, src.height / z; cx, cy = src.width / 2, src.height / 2 + src.height * 0.01 * (t / dur)
        fg = src.resize((int(fw), int(fh)), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
        fr = bg.copy(); fr.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
        if captions:
            cur = next((c for a, b, c in times if a - 0.05 <= t <= b + 0.2), None)
            if cur:
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); lines = wrap(d, cur, font, W - 160)[-3:]
                hh = len(lines) * 40 + 24; d.rounded_rectangle((60, H - 30 - hh, W - 60, H - 30), 18, fill=(0, 0, 0, 170))
                for i, l in enumerate(lines): d.text((W / 2, H - 30 - hh + 12 + i * 40 + 20), l, font=font, fill=(255, 255, 255, 255), anchor="mm")
                fr = Image.alpha_composite(fr.convert("RGBA"), ov).convert("RGB")
        p.stdin.write(fr.tobytes())
        if n % 48 == 0: progress((0.55 + 0.4 * n / N, "Rendering video"))
    p.stdin.close(); p.wait()

# ------------------------------------------------------------------ UI callbacks
def _wrap(progress): return lambda x: progress(x[0], desc=x[1])

def count(text):
    words = len(text.split()); sec = words / WPM * 60
    return f"{words} words ≈ {sec:.0f} s of speech   (aim for 140–170 words for about 1 minute)"

def preview(voice, text, expr, cfg, progress=gr.Progress()):
    progress = _wrap(progress)
    if not voice: raise gr.Error("Upload or record your voice sample first.")
    first = split_script(text or "Hello! This is a quick test of my cloned voice.")[0]
    audio, sr, _ = synth([first], prep_voice(voice), expr, cfg, progress)
    path = os.path.join(tempfile.mkdtemp(), "preview.wav"); write_wav(path, audio, sr); return path

def make_video(voice, image, text, expr, cfg, captions, progress=gr.Progress()):
    progress = _wrap(progress)
    if not voice: raise gr.Error("Upload or record your voice sample first (10–30 seconds of clear speech).")
    if not image: raise gr.Error("Upload an image.")
    if not text or len(text.split()) < 10: raise gr.Error("Paste a script (about 150 words for one minute).")
    t0 = time.time(); progress((0, "Loading voice model (first run downloads ~2 GB)"))
    chunks = split_script(text); audio, sr, times = synth(chunks, prep_voice(voice), expr, cfg, progress)
    out = os.path.join(OUT, time.strftime("video_%Y%m%d_%H%M%S.mp4")); render_video(image, audio, sr, times, captions, out, progress)
    return out, f"Done in {time.time() - t0:.0f}s · narration {len(audio) / sr:.0f}s · saved to {out}"

with gr.Blocks(title="Voice Studio") as ui:
    gr.Markdown("# 🎙️ Voice Studio\nYour voice + an image + a script → a narrated MP4. Everything runs on this Mac.")
    with gr.Row():
        with gr.Column():
            voice = gr.Audio(sources=["upload", "microphone"], type="filepath", label="1 · Your voice sample (10–30 s, quiet room, natural speaking tone)")
            image = gr.Image(type="filepath", label="2 · Image for the video")
        with gr.Column():
            script = gr.Textbox(lines=12, label="3 · Script (≈150 words ≈ 1 minute)", placeholder="Paste or write your narration here…")
            info = gr.Markdown("0 words")
            with gr.Accordion("Voice settings", open=False):
                expr = gr.Slider(0.25, 1.2, value=0.5, step=0.05, label="Expressiveness (higher = more emotional / dramatic)")
                cfg = gr.Slider(0.1, 1.0, value=0.5, step=0.05, label="Pace / guidance (lower = slower, more deliberate)")
                caps = gr.Checkbox(value=True, label="Burn captions into the video")
    with gr.Row():
        pbtn = gr.Button("🔊 Preview my voice (first sentence)"); gbtn = gr.Button("🎬 Generate 1-minute MP4", variant="primary")
    prev = gr.Audio(label="Voice preview", interactive=False)
    vid = gr.Video(label="Result"); status = gr.Markdown()
    script.change(count, script, info)
    pbtn.click(preview, [voice, script, expr, cfg], prev)
    gbtn.click(make_video, [voice, image, script, expr, cfg, caps], [vid, status])

if __name__ == "__main__":
    ui.queue().launch(server_name="127.0.0.1", server_port=7860, inbrowser=True)
