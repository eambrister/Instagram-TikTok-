"""Walking-POV quote reel: graded footage, centred two-line quotes that fade in and out in turn.
Silent output (music is added in the app).

    python3 -I tools/build_ea_walk_quotes.py SRC.mp4 OUT.mp4
"""
import pathlib
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_ea_50_more_days import BARLOW, IVORY, PALE_GOLD, font, over  # noqa: E402
from build_ea_lock_in_2027 import ease, fit, text_img  # noqa: E402

W, H = 720, 1280
# (start, end, [(line, colour, size), ...])
QUOTES = [
    (0.3, 3.9, [("NOBODY SEES YOU AT 5 AM.", IVORY, 74), ("EVERYONE SEES THE RESULTS.", PALE_GOLD, 74)]),
    (4.1, 7.6, [("WALK ALONE FOR A WHILE.", IVORY, 74), ("YOU'LL COME BACK DIFFERENT.", PALE_GOLD, 74)]),
    (7.8, 99, [("2027 DOESN'T OWE YOU ANYTHING.", IVORY, 70), ("GO TAKE IT.", PALE_GOLD, 150)]),
]


def main():
    src, out = sys.argv[1], sys.argv[2]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout)
    blocks = [(a, min(b, dur - 0.05), [fit(text_img(s, font(BARLOW, z), c, 4), W - 70) for s, c, z in ls]) for a, b, ls in QUOTES]
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf",
                            "scale=720:1280,eq=contrast=1.1:saturation=0.85:gamma=0.97,colorbalance=rs=0.02:bs=-0.02",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", "30000/1001", "-i", "-", "-an", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium",
                            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    k, fps = 0, 30000 / 1001
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = k / fps
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) * 0.78
        for a, b, ims in blocks:
            if a <= t <= b:
                al = ease((t - a) / 0.4) * min(1.0, (b - t) / 0.3)
                tot = sum(im.height for im in ims) + 14 * (len(ims) - 1)
                y = (H - tot) // 2 - 40
                for i, im in enumerate(ims):
                    d = 0 if i == 0 else 0.3            # second line lands a beat later
                    ai = al * ease((t - a - d) / 0.4)
                    over(f, im, (W - im.width) // 2, y + int(14 * (1 - ease((t - a - d) / 0.4))), ai)
                    y += im.height + 14
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        k += 1
    enc.stdin.close()
    enc.wait()
    print("frames", k)


if __name__ == "__main__":
    main()
