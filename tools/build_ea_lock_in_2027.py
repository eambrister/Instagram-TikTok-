"""'It's time to lock in' New Year Reel: slowed, graded workout footage with a list that builds line
by line (numbered, current line bright, earlier lines dimmed), then MAKE 2027 YOURS.

    python3 -I tools/build_ea_lock_in_2027.py BASE.mp4 OUT.mp4
"""
import pathlib
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_ea_50_more_days import BARLOW, MONT_B, IVORY, PALE_GOLD, GOLD, OBSIDIAN, ROOT, font, over  # noqa: E402
from mix_ea_50_more_days import impact, whoosh  # noqa: E402

W, H, FPS, SR = 720, 1280, 30, 48000
ITEMS = ["HIGH PROTEIN", "CALORIE DEFICIT", "HIGH FIBER", "15,000\u201320,000 STEPS DAILY",
         "7\u20139 HOURS OF SLEEP A NIGHT", "3\u20135 WORKOUTS A WEEK", "1 GALLON OF WATER A DAY",
         "LESS SUGAR & NO PROCESSED FOOD", "WHOLE FOODS ONLY"]
HOOK_END, LIST_T0, STEP, OUTRO = 3.2, 3.4, 1.9, 21.0
X0, Y0, DY = 64, 300, 86
CDY = 84


def ease(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def text_img(s, f, fill, stroke=4):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), s, font=f, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), s, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=OBSIDIAN + (255,))
    return im


def fit(im, maxw):
    return im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS) if im.width > maxw else im


def main():
    base, out = sys.argv[1], sys.argv[2]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base],
                               capture_output=True, text=True).stdout)
    k_small = text_img("IT'S TIME TO", font(MONT_B, 40), IVORY, 3)
    k_big = fit(text_img("LOCK IN.", font(BARLOW, 210), IVORY, 6), W - 80)
    nums = [text_img(f"{i + 1:02d}", font(BARLOW, 56), PALE_GOLD, 3) for i in range(len(ITEMS))]
    lines = [fit(text_img(s, font(BARLOW, 60), IVORY, 3), W - X0 - 110 - 30) for s in ITEMS]
    clines = [fit(text_img(x, font(BARLOW, 62), IVORY if i % 2 == 0 else PALE_GOLD, 3), W - 70) for i, x in enumerate(ITEMS)]
    m1 = text_img("MAKE", font(BARLOW, 140), IVORY, 5)
    m2 = fit(text_img("2027", font(BARLOW, 300), PALE_GOLD, 7), W - 80)
    m3 = text_img("YOURS.", font(BARLOW, 140), IVORY, 5)

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(pathlib.Path(out).with_suffix(".video.mp4"))], stdin=subprocess.PIPE)
    k = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = k / FPS
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) * 0.68   # darken for legible text
        if t < HOOK_END:
            a = min(1.0, t / 0.35) * min(1.0, (HOOK_END - t) / 0.25)
            over(f, k_small, (W - k_small.width) // 2, 500, a)
            if t >= 0.8:
                u = ease((t - 0.8) / 0.14)
                sc = 1.25 - 0.25 * u
                im = k_big.resize((int(k_big.width * sc), int(k_big.height * sc)), Image.BILINEAR)
                im = im.crop(((im.width - min(im.width, W)) // 2, 0, (im.width - min(im.width, W)) // 2 + min(im.width, W), im.height))
                over(f, im, (W - im.width) // 2, 560 - (im.height - k_big.height) // 2, min(1.0, (t - 0.8) / 0.08) * min(1.0, (HOOK_END - t) / 0.25))
        elif t < OUTRO + 0.3:
            fade = 1.0 if t < OUTRO else max(0.0, 1 - (t - OUTRO) / 0.3)
            u = ease((t - LIST_T0) / 0.4) if t >= LIST_T0 else 0.0
            # whole list at once, every line centred
            top = (H - (len(clines) * CDY)) // 2 - 10
            for i, im in enumerate(clines):
                over(f, im, (W - im.width) // 2, top + i * CDY + int(16 * (1 - u)), u * fade)
        else:
            u = ease((t - OUTRO - 0.3) / 0.3)
            over(f, m1, (W - m1.width) // 2, 400 + int(20 * (1 - u)), u)
            if t >= OUTRO + 0.75:
                u2 = ease((t - OUTRO - 0.75) / 0.14)
                sc = 1.2 - 0.2 * u2
                im = m2.resize((int(m2.width * sc), int(m2.height * sc)), Image.BILINEAR)
                im = im.crop(((im.width - min(im.width, W)) // 2, 0, (im.width - min(im.width, W)) // 2 + min(im.width, W), im.height))
                over(f, im, (W - im.width) // 2, 540 - (im.height - m2.height) // 2, min(1.0, (t - OUTRO - 0.75) / 0.08))
            if t >= OUTRO + 1.2:
                u3 = ease((t - OUTRO - 1.2) / 0.3)
                over(f, m3, (W - m3.width) // 2, 860 + int(20 * (1 - u3)), u3)
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        k += 1
    enc.stdin.close()
    enc.wait()

    pathlib.Path(out).with_suffix(".video.mp4").replace(out)   # silent: no music, no sound effects
    print("done", round(dur, 2), "s")


if __name__ == "__main__":
    main()
