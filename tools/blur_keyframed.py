"""Blur a small background subject along a hand-marked path (keyframes), for a static camera.
The box is skipped where the creator's body fully covers it (mostly skin-toned and large), so
he never gets blurred when he walks in front.

    python3 -I tools/blur_keyframed.py SRC.mp4 OUT.mp4 KEYS.json
KEYS.json: [[t, cx, cy, w, h], ...] in source seconds / pixels.
"""
import json
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def main():
    src, out, keys = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    fps_s = sys.argv[4] if len(sys.argv) > 4 else "30000/1001"
    num, den = (int(v) for v in fps_s.split("/"))
    fps = num / den
    W, H = 720, 1280
    kt = np.array([k[0] for k in keys], float)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", fps_s,
                            "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-profile:v", "high",
                            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest",
                            "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    k = skipped = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = k / fps
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        cx, cy, bw, bh = (float(np.interp(t, kt, [kk[i] for kk in keys])) for i in (1, 2, 3, 4))
        L, T, R, B = int(cx - bw / 2), int(cy - bh / 2), int(cx + bw / 2), int(cy + bh / 2)
        reg = f[T:B, L:R].astype(np.int16)
        r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
        skin = (r > 90) & (r > g + 15) & (r > b + 25) & (r - b > 35)
        # his body = skin pixels inside a large skin area (dense over a 21 px window); the child is far
        # away and small, so its skin never forms a dense patch that big
        pad = 12
        Lx, Tx, Rx, Bx = max(0, L - pad), max(0, T - pad), min(W, R + pad), min(H, B + pad)
        rr = f[Tx:Bx, Lx:Rx].astype(np.int16)
        sk = ((rr[..., 0] > 90) & (rr[..., 0] > rr[..., 1] + 15) & (rr[..., 0] - rr[..., 2] > 35)).astype(np.float32)
        ii = np.pad(sk, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        rad = 10
        hh, ww = sk.shape
        y0 = np.clip(np.arange(hh) - rad, 0, hh); y1 = np.clip(np.arange(hh) + rad + 1, 0, hh)
        x0 = np.clip(np.arange(ww) - rad, 0, ww); x1 = np.clip(np.arange(ww) + rad + 1, 0, ww)
        area = (y1 - y0)[:, None] * (x1 - x0)[None, :]
        dens = (ii[y1][:, x1] - ii[y0][:, x1] - ii[y1][:, x0] + ii[y0][:, x0]) / area
        his = (dens > 0.55)[T - Tx:T - Tx + (B - T), L - Lx:L - Lx + (R - L)]
        if skin.mean() > 0.6:          # his body fills the box: the child is hidden behind him
            skipped += 1
        else:
            im = Image.fromarray(f[T:B, L:R])
            sm = im.resize((max(1, (R - L) // 7), max(1, (B - T) // 7)), Image.BILINEAR)
            bl = np.asarray(sm.resize(im.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)))
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 10, fill=255)
            m = np.asarray(m.filter(ImageFilter.GaussianBlur(2)), np.float32)
            m = np.where(his, 0.0, m)[..., None] / 255.0   # never blur his body
            f[T:B, L:R] = (bl * m + f[T:B, L:R] * (1 - m)).astype(np.uint8)
        enc.stdin.write(f.tobytes())
        k += 1
    enc.stdin.close()
    enc.wait()
    print("frames", k, "skipped (covered by him)", skipped)


if __name__ == "__main__":
    main()
