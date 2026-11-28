"""YouTube thumbnail (1280x720) for the 50-minute calisthenics endurance video, matching the
EMOM-42 thumbnail system: dark left text column (gold kicker, ivory/gold condensed title, serif rep
numerals, gold total bar), Edison cut out on the right over his own dimmed gym, CTD logo top-right.

    python3 -I tools/build_ea_yt_thumb_ce50.py FRAME.png ALPHA.png OUT.jpg
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_ea_50_more_days import BARLOW, BODONI, MONT_B, ROOT, font  # noqa: E402

W, H = 1280, 720
BG = (12, 12, 13)
IVORY = (240, 235, 225)
GOLD = (196, 158, 92)


def tracked(d, xy, s, f, fill, tr):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + tr


def main():
    frame = Image.open(sys.argv[1]).convert("RGB")
    alpha = Image.open(sys.argv[2]).convert("L")
    a = np.asarray(alpha) > 128
    ys, xs = np.where(a)
    # subject box: head to mid-thigh, with the flexed arms
    top = max(0, ys.min() - 40)
    x0, x1 = xs.min() - 60, xs.max() + 60
    bottom = top + int((x1 - x0) * 1.0)  # square-ish crop around the double-biceps
    box = (int(x0), int(top), int(x1), int(min(1080, bottom)))
    sub = frame.crop(box)
    sub_a = alpha.crop(box).filter(ImageFilter.GaussianBlur(1.2))
    sc = 690 / sub.height
    sub = sub.resize((int(sub.width * sc), 690), Image.LANCZOS)
    sub_a = sub_a.resize(sub.size, Image.LANCZOS)
    sub = ImageEnhance.Contrast(sub).enhance(1.10)
    sub = ImageEnhance.Brightness(sub).enhance(1.04)
    sub = ImageEnhance.Sharpness(sub).enhance(1.5)

    canvas = Image.new("RGB", (W, H), BG)
    # his real gym behind him, dimmed and fading into the dark text side
    sx = W - sub.width - 15  # keep his left elbow clear of the title
    # his real gym behind him at the same scale, filling the full height
    gb = (box[0], box[3] - H / sc, box[0] + (W - sx) / sc, box[3])  # same mapping as the cutout: no ghost
    bg = frame.crop(tuple(int(v) for v in gb)).resize((W - sx, H), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(0.36).filter(ImageFilter.GaussianBlur(3))
    canvas.paste(bg, (sx, 0))
    fade = Image.new("L", (W, H), 0)
    fd = np.zeros((H, W), np.float32)
    ramp = np.clip((np.arange(W) - sx) / 330.0, 0, 1)
    fd[:] = ramp
    fade = Image.fromarray((fd * 255).astype(np.uint8))
    canvas = Image.composite(canvas, Image.new("RGB", (W, H), BG), fade)
    canvas.paste(sub, (sx, H - sub.height), sub_a)

    d = ImageDraw.Draw(canvas)
    tracked(d, (58, 50), "50-MINUTE INTERVALS  ·  100 ROUNDS", font(MONT_B, 22), GOLD, 3.2)
    d.text((54, 72), "CALISTHENICS", font=font(BARLOW, 124), fill=IVORY)
    d.text((54, 190), "ENDURANCE", font=font(BARLOW, 146), fill=GOLD)
    rows = [("125", "PULL-UPS"), ("250", "DIPS"), ("250", "INVERTED ROWS"), ("375", "PUSH-UPS")]
    fn, fl = font(BODONI, 58), font(BARLOW, 46)
    y = 360
    for n, lab in rows:
        d.text((58, y), n, font=fn, fill=GOLD)
        d.text((228, y + 10), lab, font=fl, fill=IVORY)
        y += 62
    d.rectangle((52, 622, 560, 690), fill=GOLD)
    d.text((306, 656), "1,000 TOTAL REPS", font=font(BARLOW, 52), fill=BG, anchor="mm")
    logo = Image.open(ROOT / "brand/assets/ctd-cinematic-logo.png").convert("RGBA").resize((116, 116), Image.LANCZOS)
    canvas.paste(logo, (W - 116 - 26, H - 116 - 22), logo)  # bottom-right: clear of his flexed arms
    canvas.save(sys.argv[3], quality=92)


if __name__ == "__main__":
    main()
