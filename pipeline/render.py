"""Render AirDocter shorts from script files.

Usage:
  python3 render.py ../scripts/*.json --out ../renders --models ~/airdocter-models

Each script file -> <id>.mp4 (1080x1920, 30 fps) and <id>.txt (title, description, hashtags).
Voiceover: Kokoro TTS, runs locally, free, Apache-2.0 licensed model.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import urllib.request

import cairo
import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes as S  # noqa: E402

FPS = 30
SR = 24000
GAP = 0.3          # silence between scenes, seconds
LEAD = 0.2         # silence before the first line
TAIL = 0.6         # hold on the last scene
# Free calculators site; a script's "post": {"tool": "<name>"} adds a link line to its description.
SITE_URL = "https://nefariousbredd42.github.io/airdocter"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def ensure_models(d):
    os.makedirs(d, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(d, f)
        if not os.path.exists(p) or os.path.getsize(p) < 1000:
            print("downloading", f)
            urllib.request.urlretrieve(MODEL_URL + f, p)
    from kokoro_onnx import Kokoro
    return Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))


def word_times(say, start, dur):
    """Spread words across the spoken duration, weighted by length (+ pauses at punctuation)."""
    words = say.split()
    weights = [len(re.sub(r"\W", "", w)) + 2 + (3 if re.search(r"[.,?!]$", w) else 0) for w in words]
    tot = sum(weights) or 1
    out, t = [], start
    for w, k in zip(words, weights):
        span = dur * k / tot
        out.append((w, t, t + span))
        t += span
    return out


def chunk_words(wt, max_words=4, max_chars=22):
    chunks, cur = [], []
    for w in wt:
        cur.append(w)
        n = sum(len(x[0]) + 1 for x in cur)
        if len(cur) >= max_words or n >= max_chars or re.search(r"[.,?!]$", w[0]):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def background():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S.W, S.H)
    ctx = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, S.H)
    g.add_color_stop_rgb(0, *S.rgb("bg2")[:3])
    g.add_color_stop_rgb(1, *S.rgb("bg")[:3])
    ctx.set_source(g)
    ctx.paint()
    for x in range(0, S.W, 60):
        S.line(ctx, x, 0, x, S.H, "grid", 2, 0.35, cairo.LINE_CAP_BUTT)
    for y in range(0, S.H, 60):
        S.line(ctx, 0, y, S.W, y, "grid", 2, 0.35, cairo.LINE_CAP_BUTT)
    return surf


def draw_caption(ctx, chunk, t):
    S.font(ctx, 76)
    words = [w for w, _, _ in chunk]
    widths = [ctx.text_extents(w + " ").x_advance for w in words]
    total = sum(widths)
    scale = min(1.0, 960 / total)
    S.font(ctx, 76 * scale)
    x = 540 - total * scale / 2
    y = 1480
    for (w, a, b), wd in zip(chunk, widths):
        ctx.move_to(x, y)
        ctx.text_path(w)
        ctx.set_source_rgb(0, 0, 0)
        ctx.set_line_width(12 * scale)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        S.src(ctx, "yellow" if a <= t < b else "white")
        ctx.fill()
        x += wd * scale


def draw_header(ctx, script, t, total):
    S.pill(ctx, script.get("pillar", "HVAC TIP").upper(), 540, 150, "cool", "bg", 32)
    title = script["title"]
    size = 62
    S.font(ctx, size)
    while ctx.text_extents(title).x_advance > 960 and size > 36:
        size -= 2
        S.font(ctx, size)
    S.text(ctx, title, 540, 270, size, "white")
    S.box(ctx, 0, 0, S.W * t / total, 10, "cool", r=0)
    S.text(ctx, "AirDocter", 540, 1820, 34, "muted")


def render(script_path, out_dir, tts, voice, speed):
    script = json.load(open(script_path))
    sid = script["id"]
    print("==", sid)
    # 1. voiceover per scene
    audio, timeline, cursor = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    for sc in script["scenes"]:
        say = sc.get("say", "").strip()
        if say:
            samples, sr = tts.create(say, voice=voice, speed=speed, lang="en-us")
            assert sr == SR
            dur = len(samples) / SR
        else:
            samples, dur = np.zeros(0, np.float32), sc.get("hold", 1.5)
        start = cursor
        scene_len = dur + GAP
        timeline.append(dict(sc, start=start - (LEAD if start == LEAD else 0), speech=(start, dur),
                             end=start + scene_len))
        audio += [samples.astype(np.float32), np.zeros(int(scene_len * SR) - len(samples), np.float32)]
        cursor += scene_len
    total = cursor + TAIL
    timeline[0]["start"] = 0
    timeline[-1]["end"] = total
    audio.append(np.zeros(int(TAIL * SR), np.float32))
    wav = os.path.join(out_dir, sid + ".wav")
    sf.write(wav, np.concatenate(audio), SR)

    # 2. captions
    chunks = []
    for sc in timeline:
        if sc.get("say"):
            for ch in chunk_words(word_times(sc["say"], *sc["speech"])):
                chunks.append(ch)

    # 3. frames -> ffmpeg
    mp4 = os.path.join(out_dir, sid + ".mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{S.W}x{S.H}",
         "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4],
        stdin=subprocess.PIPE)
    bg = background()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S.W, S.H)
    ctx = cairo.Context(surf)
    nframes = int(math.ceil(total * FPS))
    for f in range(nframes):
        t = f / FPS
        ctx.set_source_surface(bg)
        ctx.paint()
        sc = next((s for s in timeline if s["start"] <= t < s["end"]), timeline[-1])
        lt, d = t - sc["start"], sc["end"] - sc["start"]
        ctx.push_group()
        S.SCENES[sc["scene"]](ctx, lt, d, sc.get("args", {}))
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(min(1.0, lt / 0.25, (d - lt) / 0.15 if sc is not timeline[-1] else 1.0))
        draw_header(ctx, script, t, total)
        ch = next((c for c in chunks if c[0][1] - 0.05 <= t < c[-1][2] + 0.1), None)
        if ch:
            draw_caption(ctx, ch, t)
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close()
    ff.wait()
    os.remove(wav)

    # 4. posting text
    post = script.get("post", {})
    desc = post.get("description", "")
    if post.get("tool"):
        desc += f"\n\nFree calculator: {SITE_URL}/tools/{post['tool']}/"
    with open(os.path.join(out_dir, sid + ".txt"), "w") as fh:
        fh.write(post.get("title", script["title"]) + "\n\n" + desc + "\n\n"
                 + " ".join(post.get("hashtags", [])) + "\n")
    print(f"   {mp4}  {total:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scripts", nargs="+")
    ap.add_argument("--out", default="renders")
    ap.add_argument("--models", default=os.path.expanduser("~/airdocter-models"))
    ap.add_argument("--voice", default="am_michael")
    ap.add_argument("--speed", type=float, default=1.05)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tts = ensure_models(a.models)
    for p in a.scripts:
        render(p, a.out, tts, a.voice, a.speed)


if __name__ == "__main__":
    main()
