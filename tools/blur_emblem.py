"""Blur a coloured shirt emblem through a whole video (it follows the emblem frame by frame).

The emblem is found by its colour (default: the blue of a blue-and-white patch) inside a search
window around its last position; its size is fixed from the clearest frames so a hand or fork
covering part of it never shrinks the blur. When it is fully covered the blur holds its place.

    python3 -I tools/blur_emblem.py SRC.mov OUT.mp4 --seed X,Y
"""
import argparse
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def probe(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation", "-of", "default=nw=1", src],
                         capture_output=True, text=True).stdout
    kv = dict(l.split("=", 1) for l in out.split() if "=" in l)
    w, h = int(kv["width"]), int(kv["height"])
    if abs(int(float(kv.get("rotation", 0)))) == 90:
        w, h = h, w
    return w, h


def blue_mask(a):
    r, g, b = a[..., 0].astype(np.int16), a[..., 1].astype(np.int16), a[..., 2].astype(np.int16)
    return (b > r + 45) & (b > g + 20) & (b > 90)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--seed", required=True, help="x,y of the emblem in the first frame")
    ap.add_argument("--fps", default="30")
    ap.add_argument("--box", default="0,0", help="w,h of the blur box (0 = measure)")
    ap.add_argument("--debug")
    a = ap.parse_args()
    W, H = probe(a.src)
    cx, cy = (float(v) for v in a.seed.split(","))
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-fps_mode", "passthrough", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", a.fps, "-i", "-", "-i", a.src, "-map", "0:v", "-map", "1:a?",
                            "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    bw, bh = (float(v) for v in a.box.split(","))
    sizes, n, held, leaks = [], 0, 0, []
    log = []
    R = 140  # search radius around the last position
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        x0, x1 = int(max(0, cx - R)), int(min(W, cx + R))
        y0, y1 = int(max(0, cy - R)), int(min(H, cy + R))
        m = blue_mask(f[y0:y1, x0:x1])
        ys, xs = np.where(m)
        cnt = len(ys)
        if cnt > 1200 and len(sizes) < 400:
            sizes.append((np.percentile(xs, 98) - np.percentile(xs, 2), np.percentile(ys, 98) - np.percentile(ys, 2)))
        typical = 2500
        if cnt > 0.55 * typical:      # clearly visible: follow its centre
            nx, ny = x0 + float(np.median(xs)), y0 + float(np.median(ys))
            cx, cy = 0.5 * cx + 0.5 * nx, 0.5 * cy + 0.5 * ny
        elif cnt > 250:               # partly covered: drift gently toward what is visible
            nx, ny = x0 + float(np.median(xs)), y0 + float(np.median(ys))
            cx, cy = 0.9 * cx + 0.1 * nx, 0.9 * cy + 0.1 * ny
        else:                         # fully covered: hold
            held += 1
        if bw <= 0 and len(sizes) >= 30:
            bw = float(np.median([s[0] for s in sizes])) * 1.45 + 30
            bh = float(np.median([s[1] for s in sizes])) * 1.35 + 30
        w_, h_ = (bw, bh) if bw > 0 else (150.0, 180.0)
        # soft-edged elliptical heavy blur
        L, T = int(cx - w_ / 2), int(cy - h_ / 2)
        pad = 30
        cl, ct = max(0, L - pad), max(0, T - pad)
        cr, cb = min(W, L + int(w_) + pad), min(H, T + int(h_) + pad)
        im = Image.fromarray(f)
        region = im.crop((cl, ct, cr, cb))
        small = region.resize((max(1, region.width // 8), max(1, region.height // 8)), Image.BILINEAR)
        blurred = small.resize(region.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(10))
        mask = Image.new("L", region.size, 0)
        ImageDraw.Draw(mask).ellipse((L - cl, T - ct, L - cl + int(w_), T - ct + int(h_)), fill=255)
        # tint the blurred patch toward the surrounding shirt colour so it reads as a soft smudge,
        # not a bright blue disc that draws the eye
        ring = Image.new("L", region.size, 0)
        ImageDraw.Draw(ring).ellipse((L - cl - 18, T - ct - 18, L - cl + int(w_) + 18, T - ct + int(h_) + 18), fill=255)
        ra, ma = np.asarray(region, np.float32), (np.asarray(ring) > 0) & (np.asarray(mask) == 0)
        shirt = np.median(ra[ma], axis=0) if ma.sum() > 50 else np.array([25, 27, 32], np.float32)
        ba = np.asarray(blurred, np.float32)
        blurred = Image.fromarray(np.clip(ba * 0.25 + shirt * 0.75, 0, 255).astype(np.uint8))
        # leak check: emblem colour left outside the blurred ellipse
        full = blue_mask(np.asarray(region))
        leak = int((full & (np.asarray(mask) < 128)).sum())
        if leak > 120:
            leaks.append((n, leak))
        mask = mask.filter(ImageFilter.GaussianBlur(6))
        region.paste(blurred, (0, 0), mask)
        im.paste(region, (cl, ct))
        if a.debug and n % 15 == 0:
            log.append((n, int(cx), int(cy), cnt))
        enc.stdin.write(im.tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    print("frames", n, "held (fully covered)", held, "box", round(bw), round(bh), "frames with emblem colour outside the blur:", len(leaks), leaks[:15])
    if a.debug:
        open(a.debug, "w").write("\n".join(map(str, log)))


if __name__ == "__main__":
    main()
