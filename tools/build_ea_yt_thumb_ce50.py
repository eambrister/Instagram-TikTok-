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
    top = max(0, ys.min() - 70)
    x0, x1 = xs.min() - 60, xs.max() + 60
    bottom = top + int((x1 - x0) * 1.05)  # head to hips around the double-biceps
    box = (int(x0), int(top), int(x1), int(min(1080, bottom)))
    # v2 (Edison: the cutout looked pasted on): no cutout. One real photo of him in his gym, graded
    # dark, with only a heavily feathered light lift on him, fading into the black text column.
    ph = 720
    sc = ph / (box[3] - box[1])
    pw = int(W * 0.62)
    cx = (box[0] + box[2]) / 2
    fx0 = cx - pw / sc / 2 + 40 / sc          # centre him in the photo area, slightly right
    crop = (fx0, box[1], fx0 + pw / sc, box[3])
    photo = frame.crop(tuple(int(v) for v in crop)).resize((pw, ph), Image.LANCZOS)
    soft = alpha.crop(tuple(int(v) for v in crop)).resize((pw, ph), Image.LANCZOS)
    soft = soft.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(6))  # inside his outline: no backlight rim
    arr = np.asarray(photo, np.float32) / 255.0
    m = np.asarray(soft, np.float32)[..., None] / 255.0
    room = np.clip((arr - 0.04) * 0.42, 0, 1) ** 1.15          # room: dark, low contrast
    room = room * np.array([1.0, 0.98, 0.95])                   # slightly warm, like the EMOM thumb
    him = np.clip((arr - 0.5) * 1.12 + 0.5, 0, 1) ** 1.08 * 0.97  # him: natural, a touch of contrast
    out = room * (1 - m) + him * m
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    vig = 1 - 0.35 * (((xx - pw * 0.55) / pw) ** 2 + ((yy - ph * 0.45) / ph) ** 2) * 2.2
    out = np.clip(out * vig[..., None], 0, 1)
    photo = Image.fromarray((out * 255).astype(np.uint8))
    photo = ImageEnhance.Sharpness(photo).enhance(1.3)
    canvas = Image.new("RGB", (W, H), BG)
    sx = W - pw
    canvas.paste(photo, (sx, 0))
    ramp = np.clip((np.arange(W) - sx) / 300.0, 0, 1) ** 1.4
    fade = Image.fromarray((np.tile(ramp, (H, 1)) * 255).astype(np.uint8))
    canvas = Image.composite(canvas, Image.new("RGB", (W, H), BG), fade)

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
