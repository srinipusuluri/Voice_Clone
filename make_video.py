"""Console version of Voice Studio: your saved voice + an image + a script -> MP4 (no UI, fully local).
  ./make_video.sh                                   (asks for image path, then lets you paste the script)
  ./make_video.sh image.png script.txt              (script from a file)
  ./make_video.sh image.png script.txt -o out.mp4 --no-captions --voice other.wav --expr 0.6 --cfg 0.4"""
import argparse, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("image", nargs="?"); ap.add_argument("script", nargs="?", help="text file, or the script text itself")
ap.add_argument("--voice", default=os.path.join(HERE, "my_voice.mp3")); ap.add_argument("-o", "--out")
ap.add_argument("--expr", type=float, default=0.5); ap.add_argument("--cfg", type=float, default=0.5); ap.add_argument("--no-captions", action="store_true")
a = ap.parse_args()
img = a.image or input("Image path: ").strip().strip("'\"")
if a.script: text = open(a.script).read() if os.path.exists(a.script) else a.script
else:
    print("Paste your script, then press Enter on an empty line (or Ctrl-D):"); lines = []
    while True:
        try: l = input()
        except EOFError: break
        if not l.strip() and lines: break
        lines.append(l)
    text = "\n".join(lines)
if not os.path.exists(img): sys.exit(f"Image not found: {img}")
if not os.path.exists(a.voice): sys.exit(f"Voice sample not found: {a.voice}")
if len(text.split()) < 10: sys.exit("Script is too short (about 150 words = 1 minute).")
import app
print(f"{len(text.split())} words ≈ {len(text.split()) / app.WPM * 60:.0f}s · voice: {os.path.basename(a.voice)}")
def prog(x): print(f"  [{int(x[0] * 100):3d}%] {x[1]}", flush=True)
t0 = time.time(); chunks = app.split_script(text)
audio, sr, times = app.synth(chunks, app.prep_voice(a.voice), a.expr, a.cfg, prog)
out = a.out or os.path.join(app.OUT, time.strftime("video_%Y%m%d_%H%M%S.mp4"))
app.render_video(img, audio, sr, times, not a.no_captions, out, prog)
print(f"\nDone in {time.time() - t0:.0f}s · narration {len(audio) / sr:.0f}s\n{out}")
