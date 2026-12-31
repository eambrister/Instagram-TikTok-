"""Cinematic single-quote walking reel: pre-graded slow-motion footage (see the ffmpeg pass in the
deliverable notes), thin black bars, a three-beat quote in tracked serif type, fade to black.

    python3 -I tools/build_ea_walk_cinematic.py GRADED.mp4 OUT.mp4
"""
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_ea_50_more_days import BODONI, MONT_M, IVORY, PALE_GOLD, font, over  # noqa: E402
from build_ea_lock_in_2027 import ease, fit  # noqa: E402

W, H, BAR = 720, 1280, 96
BEATS = [(1.2, "STAY HUMBLE.", IVORY), (3.0, "STAY HUNGRY.", IVORY), (4.8, "STAY LOCKED IN.", PALE_GOLD)]


def tracked(s, f, fill, track):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    ws = [d.textlength(c, font=f) for c in s]
    tw = int(sum(ws) + track * (len(s) - 1)) + 20
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (tw, asc + desc + 20), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    x = 10
    for c, w in zip(s, ws):
        dr.text((x, 10), c, font=f, fill=fill + (255,))
        x += w + track
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.75)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", im.size, (0, 0, 0)).split(), sh.getchannel("A"))))
    out.alpha_composite(im)
    return out


def main():
    src, out = sys.argv[1], sys.argv[2]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout)
    lines = [(t, fit(tracked(s, font(BODONI, 70 if c is IVORY else 76), c, 5), W - 80)) for t, s, c in BEATS]
    sig = tracked("EDISON AMBRISTER", font(MONT_M, 20), (200, 200, 200), 8)
    gap = 26
    tot = sum(im.height for _, im in lines) + gap * (len(lines) - 1)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30",
                            "-i", "-", "-an", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    k = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = k / 30
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
        f *= min(1.0, t / 0.8) * min(1.0, max(0.0, (dur - t) / 1.2)) * 0.82 + 0.0   # fade in from / out to black
        f[:BAR] = 0
        f[H - BAR:] = 0
        y = (H - tot) // 2 - 30
        for t0, im in lines:
            u = ease((t - t0) / 0.9)
            if u > 0:
                a = u * min(1.0, max(0.0, (dur - 0.5 - t) / 0.8))
                over(f, im, (W - im.width) // 2, y + int(18 * (1 - u)), a)
            y += im.height + gap
        su = ease((t - 6.4) / 1.0)
        if su > 0:
            over(f, sig, (W - sig.width) // 2, H - BAR - 70, su * 0.8 * min(1.0, max(0.0, (dur - 0.5 - t) / 0.8)))
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        k += 1
    enc.stdin.close()
    enc.wait()
    print("frames", k, round(dur, 2))


if __name__ == "__main__":
    main()
