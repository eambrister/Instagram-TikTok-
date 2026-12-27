"""Push-up percentage counter: with each rep Edison completes, show roughly what share of adults can
do that many push-ups in a row.

The percentages are an ESTIMATE (labelled "EST." on screen): a smooth curve through anchor points
taken from adult push-up fitness norms (e.g. ACSM / Canadian fitness-test norm tables, both sexes,
ages ~20-60) and the commonly cited figure that roughly a quarter of adults cannot do one. There is
no single official "% who can do N in a row" statistic, so the video must not present these as exact.

    python3 -I tools/build_ea_pushup_percent.py SRC.mp4 REPS.json OUT.mp4 [--end SECONDS]
REPS.json: {"up": [t1, t2, ...]}  completion time (seconds) of each rep, in order.
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_ea_50_more_days import BARLOW, MONT_B, MONT_M, IVORY, PALE_GOLD, GOLD, OBSIDIAN, font, over, plain  # noqa: E402

# estimated % of adults who can do at least n consecutive push-ups (log-interpolated between anchors)
ANCHORS = [(1, 72.0), (5, 58.0), (10, 42.0), (15, 31.0), (20, 22.0), (25, 15.0), (30, 10.0),
           (35, 6.5), (40, 4.0), (45, 2.5), (50, 1.5)]


def pct(n):
    xs = [a for a, _ in ANCHORS]
    ys = [math.log(b) for _, b in ANCHORS]
    return math.exp(float(np.interp(n, xs, ys)))


def fmt(p):
    return f"{p:.0f}%" if p >= 10 else f"{p:.1f}%"


def ease_out(u):
    return 1 - (1 - min(1.0, max(0.0, u))) ** 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("reps")
    ap.add_argument("out")
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--fps", default="30000/1001")
    ap.add_argument("--mute", action="store_true", help="no audio track")
    a = ap.parse_args()
    ups = json.load(open(a.reps))["up"]
    W, H = 720, 1280
    num, den = (int(v) for v in a.fps.split("/"))
    fps = num / den
    fit = lambda im: im.resize((W - 60, int(im.height * (W - 60) / im.width)), Image.LANCZOS) if im.width > W - 60 else im
    hook1 = fit(plain("HOW RARE IS IT TO DO", font(BARLOW, 60), IVORY, 2, 0.8))
    hook2 = fit(plain("50 PUSH-UPS IN A ROW?", font(BARLOW, 78), PALE_GOLD, 2, 0.8))
    lab_f, big_f, sub_f, num_f = font(MONT_B, 26), font(BARLOW, 190), font(MONT_B, 24), font(BARLOW, 64)
    cache = {}

    def counter(n):
        if n in cache:
            return cache[n]
        im = Image.new("RGBA", (W, 470), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        p = pct(n)
        d.text((W // 2, 34), f"PUSH-UP #{n}", font=num_f, fill=IVORY + (255,), anchor="mm", stroke_width=4, stroke_fill=OBSIDIAN + (255,))
        d.text((W // 2, 190), fmt(p), font=big_f, fill=PALE_GOLD + (255,), anchor="mm", stroke_width=7, stroke_fill=OBSIDIAN + (255,))
        line = "OF ADULTS CAN DO 1 IN A ROW" if n == 1 else f"OF ADULTS CAN DO {n} IN A ROW"
        d.text((W // 2, 312), line, font=sub_f, fill=IVORY + (255,), anchor="mm", stroke_width=4, stroke_fill=OBSIDIAN + (255,))
        # bar: share of adults, shrinking rep by rep
        bx0, bx1, by = 110, W - 110, 362
        d.rounded_rectangle((bx0, by - 9, bx1, by + 9), 9, fill=(7, 8, 10, 170))
        d.rounded_rectangle((bx0, by - 9, bx0 + max(18, int((bx1 - bx0) * p / 100)), by + 9), 9, fill=GOLD + (255,))
        d.text((W // 2, 408), "EST. BASED ON ADULT FITNESS NORMS", font=font(MONT_M, 17), fill=(225, 225, 225, 230),
               anchor="mm", stroke_width=3, stroke_fill=OBSIDIAN + (255,))
        cache[n] = im
        return im

    fin1 = fit(plain("50 IN A ROW.", font(BARLOW, 120), IVORY, 2, 0.8))
    fin2 = fit(plain(f"ONLY ~{fmt(pct(50))} OF ADULTS (EST.)", font(BARLOW, 58), PALE_GOLD, 2, 0.8))

    end = a.end
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src] + (["-t", str(end)] if end else []) +
                           ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", a.fps, "-i", "-"] +
                           (["-an"] if a.mute else ["-i", a.src, "-map", "0:v", "-map", "1:a", "-af", "loudnorm=I=-14:TP=-2:LRA=9",
                                                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest"]) +
                           ["-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    k = 0
    last_up = ups[-1]
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = k / fps
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
        n = sum(1 for u in ups if u <= t)
        if n == 0:
            al = min(1.0, t / 0.4) if t < ups[0] - 0.9 else max(0.0, (ups[0] - 0.6 - t) / 0.3)
            over(f, hook1, (W - hook1.width) // 2, 250, al)
            over(f, hook2, (W - hook2.width) // 2, 320, al)
        elif t < last_up + 1.2:
            c = counter(n)
            since = t - ups[n - 1]
            sc = 1.12 - 0.12 * ease_out(since / 0.18)   # pop on each new rep
            if sc > 1.001:
                c = c.resize((int(c.width * sc), int(c.height * sc)), Image.BILINEAR)
                ox = (c.width - W) // 2
                c = c.crop((ox, 0, ox + W, c.height))   # keep the pop inside the frame
            over(f, c, 0, 215 - (c.height - 470) // 2)
        else:
            u = ease_out((t - last_up - 1.2) / 0.35)
            over(f, fin1, (W - fin1.width) // 2, 250 + int(20 * (1 - u)), u)
            over(f, fin2, (W - fin2.width) // 2, 395, u)
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        k += 1
    enc.stdin.close()
    enc.wait()
    print("frames", k, "reps", len(ups), "50 ->", fmt(pct(50)))


if __name__ == "__main__":
    main()
