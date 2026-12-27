"""Blur a small background person (e.g. a child in a playground) for a whole static-camera video,
without blurring the creator when he walks in front of them.

A clean background plate is the per-pixel median of sampled frames. In each frame, pixels inside
ZONE that differ from the plate are split into connected blobs: small blobs are the person (tracked
and blurred with padding, position held when they stop moving); a large blob is the creator passing
in front, and those pixels are kept sharp.

    python3 -I tools/blur_bg_person.py SRC.mp4 OUT.mp4 --zone x0,y0,x1,y1 [--seed x0,y0,x1,y1]
"""
import argparse
import subprocess

import numpy as np
from PIL import Image, ImageFilter


def components(mask):
    """4-connected components of a small boolean mask -> list of (area, x0, y0, x1, y1, pixel-index array)."""
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    out, cur = [], 0
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        if lab[y, x]:
            continue
        cur += 1
        stack = [(y, x)]
        lab[y, x] = cur
        pts = []
        while stack:
            cy, cx = stack.pop()
            pts.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = cur
                    stack.append((ny, nx))
        p = np.array(pts)
        out.append((len(pts), p[:, 1].min(), p[:, 0].min(), p[:, 1].max(), p[:, 0].max(), p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--zone", required=True)
    ap.add_argument("--seed")
    ap.add_argument("--fps", default="30000/1001")
    ap.add_argument("--big", type=int, default=1400, help="blob area (zone px) treated as the creator")
    a = ap.parse_args()
    W, H = 720, 1280
    zx0, zy0, zx1, zy1 = (int(v) for v in a.zone.split(","))
    # 1) background plate of the zone
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    zs = []
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        zs.append(np.frombuffer(b, np.uint8).reshape(H, W, 3)[zy0:zy1, zx0:zx1].copy())
    plate = np.median(np.stack(zs[::6]), axis=0).astype(np.int16)
    # the person sits still on the rider for long stretches, so the median can contain them:
    # use a plate built only from frames where they are elsewhere if a seed box is given
    box = [float(v) for v in a.seed.split(",")] if a.seed else None
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", a.fps,
                            "-i", "-", "-i", a.src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-profile:v", "high",
                            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest",
                            "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    n = held = 0
    for z in zs:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        d = np.abs(z.astype(np.int16) - plate).sum(2) > 70
        small = d[::2, ::2]
        comps = components(small)
        keep = np.zeros_like(d)
        person = None
        for area, x0, y0, x1, y1, pts in comps:
            if area * 4 >= a.big:                      # the creator passing in front: keep sharp
                keep[pts[:, 0] * 2, pts[:, 1] * 2] = True
            elif area >= 4:
                bx = (x0 * 2 + zx0, y0 * 2 + zy0, x1 * 2 + zx0 + 2, y1 * 2 + zy0 + 2)
                person = bx if person is None else (min(person[0], bx[0]), min(person[1], bx[1]),
                                                    max(person[2], bx[2]), max(person[3], bx[3]))
        if person is not None and (box is None or (person[2] - person[0]) < 120):
            if box is None:
                box = list(person)
            else:   # grow quickly, follow smoothly
                box = [min(person[0], 0.6 * box[0] + 0.4 * person[0]), min(person[1], 0.6 * box[1] + 0.4 * person[1]),
                       max(person[2], 0.6 * box[2] + 0.4 * person[2]), max(person[3], 0.6 * box[3] + 0.4 * person[3])]
        else:
            held += 1
        if box is not None:
            pad = 14
            L, T = int(max(0, box[0] - pad)), int(max(0, box[1] - pad))
            R, B = int(min(W, box[2] + pad)), int(min(H, box[3] + pad))
            if R - L > 4 and B - T > 4:
                reg = Image.fromarray(f[T:B, L:R])
                sm = reg.resize((max(1, (R - L) // 6), max(1, (B - T) // 6)), Image.BILINEAR)
                bl = np.asarray(sm.resize(reg.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(4)))
                m = np.ones((B - T, R - L), bool)
                # keep the creator sharp where he is in front
                kz = np.zeros((H, W), bool)
                kz[zy0:zy1, zx0:zx1] = np.maximum.reduce([keep, np.roll(keep, 1, 0), np.roll(keep, 1, 1),
                                                          np.roll(keep, -1, 0), np.roll(keep, -1, 1)])
                m &= ~kz[T:B, L:R]
                f[T:B, L:R][m] = bl[m]
        enc.stdin.write(f.tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    print("frames", n, "frames holding last position", held)


if __name__ == "__main__":
    main()
