"""'In the club, but the voice in your head' edit: Edison's club clip at normal speed, then a hard
switch into smooth slow-motion (motion-interpolated) with the club audio slowed and muffled, a
motivational voice on top with word-timed captions, slow push-in, draining colour, CTD end card.

    python3 -I tools/build_ea_club_voice.py BASE.mp4 VOICE_WORDS.json MIX.wav OUT.mp4 [--no-top]
"""
import json
import subprocess
import sys
import pathlib

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_ea_50_more_days import (BARLOW, MONT_B, MONT_M, IVORY, PALE_GOLD, OBSIDIAN, ROOT,  # noqa: E402
                                   font, over, plain, render_caption)

W, H, FPS = 720, 1280, 30
SWITCH, VOICE_AT, END_CARD = 1.5, 1.6, 0.0  # Edison: no end card on this one
CENSOR = {"fucking": "F*CKING", "fuck": "F*CK"}


def top_text(s="thoughts while in the club", emoji="\U0001F602"):
    """TikTok-style top caption: white bold text with a dark outline + a colour emoji."""
    from PIL import ImageDraw, ImageFont
    f = font(MONT_B, 44)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = int(tmp.textlength(s, font=f))
    ef = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    em = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(em).text((0, 0), emoji, font=ef, embedded_color=True)
    em = em.crop(em.getbbox()).resize((52, 52), Image.LANCZOS)
    im = Image.new("RGBA", (tw + 14 + 52 + 20, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((8, 40), s, font=f, fill=(255, 255, 255, 255), anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0, 255))
    im.alpha_composite(em, (8 + tw + 14, 14))
    return im


def main():
    base, words_p, mix, out = sys.argv[1:5]
    words = json.load(open(words_p))
    ws = []
    for i, w in enumerate(words):
        txt = w["w"]
        core = txt.strip(".,?!").lower()
        if core in CENSOR:
            txt = CENSOR[core] + txt[len(core):]
        t = w["t"] + VOICE_AT
        e = (words[i + 1]["t"] + VOICE_AT) if i + 1 < len(words) else t + 0.6
        ws.append(dict(w=txt, t=t, e=min(e, t + 0.9)))
    # one caption per spoken phrase (word index ranges), not fixed 4-word chunks
    PHRASES = [(0, 1), (2, 4), (5, 10), (11, 15), (16, 21), (22, 25), (26, 29), (30, 34)]
    caps = []
    for gi, (a, b) in enumerate(PHRASES):
        g = ws[a:b + 1]
        t1 = ws[PHRASES[gi + 1][0]]["t"] - 0.05 if gi + 1 < len(PHRASES) else g[-1]["e"] + 0.5
        caps.append(dict(t0=g[0]["t"] - 0.05, t1=t1, words=g))
    capf = font(BARLOW, 84)
    top = top_text()
    if top.width > W - 40:
        top = top.resize((W - 40, int(top.height * (W - 40) / top.width)), Image.LANCZOS)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base],
                               capture_output=True, text=True).stdout)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", mix, "-map", "0:v", "-map", "1:a",
                            "-af", "volume=2.3dB,aresample=192000,alimiter=limit=0.7:attack=1:release=60:level=false,aresample=48000",
                            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    rng = np.random.default_rng(5)
    k, last = 0, None
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = k / FPS
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
        if t >= SWITCH:
            u = min(1.0, (t - SWITCH) / max(0.1, dur - SWITCH))
            z = 1.0 + 0.09 * u                     # slow push-in
            im = Image.fromarray(f.astype(np.uint8))
            cw, ch = W / z, H / z
            f = np.asarray(im.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) * 0.42, (W + cw) / 2, (H - ch) * 0.42 + ch)), np.float32)
            g = f.mean(2, keepdims=True)
            v = min(1.0, (t - SWITCH) / max(0.1, dur - SWITCH - 1.0))
            sat = 1 - (v * v * (3 - 2 * v))                  # slowly descends into full black and white
            f = g + (f - g) * sat
            f = f * (1 - 0.10 * min(1.0, (t - SWITCH) / 1.2))
            f += rng.normal(0, 5.0, (H, W, 1)).astype(np.float32)   # light film grain
            fl = max(0.0, 1 - (t - SWITCH) / 0.18)                # flash at the switch
            f = f * (1 - 0.7 * fl) + 255 * 0.7 * fl
        f = np.clip(f, 0, 255)
        last = f.copy()  # end card fades from the clean picture (no caption ghost)
        if "--no-top" not in sys.argv:
            over(f, top, (W - top.width) // 2, 165)   # inside the top safe area
        for gp in caps:
            if gp["t0"] <= t < gp["t1"]:
                ci = render_caption(gp, t, capf)
                if ci.width > W - 60:
                    ci = ci.resize((W - 60, int(ci.height * (W - 60) / ci.width)), Image.LANCZOS)
                over(f, ci, (W - ci.width) // 2, 860)
                break
        enc.stdin.write(f.astype(np.uint8).tobytes())
        k += 1
    logo = Image.open(ROOT / "brand/assets/ctd-cinematic-logo.png").convert("RGBA").resize((340, 340), Image.LANCZOS)
    name = plain("EDISON AMBRISTER", font(MONT_B, 34), IVORY, 8, 0.3)
    foot = plain("DISCIPLINE - ACCOUNTABILITY - CONSISTENCY", font(MONT_M, 20), PALE_GOLD, 3, 0.3)
    for j in range(int(END_CARD * FPS)):
        u = min(1.0, j / 12)
        c = last * (1 - 0.92 * u) + np.array(OBSIDIAN, np.float32) * 0.92 * u
        over(c, logo, (W - 340) // 2, 420, u)
        over(c, name, (W - name.width) // 2, 780, u)
        over(c, foot, (W - foot.width) // 2, 840, u)
        enc.stdin.write(np.clip(c, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close()
    enc.wait()


if __name__ == "__main__":
    main()
