"""The science of the V-taper: 6-slide Monumental carousel, calisthenics version.

Inspired by a V-taper infographic Edison saved. Gym exercises swapped for calisthenics; the waist point
corrected (a tight waist is mostly body fat, not oblique size).

Usage: python3 tools/build_monumental_v_taper.py
Cover photo (optional): outputs/edison-ambrister-v-taper/source-images/back.png (AI image from Canva, not Edison)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from build_monumental_singles_2026_11_13 import body_lines, ctext, eyebrow, fit
from monumental_type import (BODY, BONE, GOLD, HEAD, INK, LGOLD, NUMERAL, STONE, UTIL, H, W, font, frame,
                             furniture, surface, tracked, tracked_width)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/edison-ambrister-v-taper"
TOTAL = 6


def v_lines(d, sh, wa, top, bot, cx=W / 2):
    """Gold V from shoulder width sh at y=top to waist width wa at y=bot, with dots."""
    for side in (-1, 1):
        d.line((cx + side * sh / 2, top, cx + side * wa / 2, bot), fill=GOLD, width=3)
    d.line((cx - sh / 2, top, cx + sh / 2, top), fill=LGOLD, width=1)
    d.line((cx - wa / 2, bot, cx + wa / 2, bot), fill=LGOLD, width=1)
    for x, y in ((cx - sh / 2, top), (cx + sh / 2, top), (cx - wa / 2, bot), (cx + wa / 2, bot)):
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=GOLD)


def label(d, x, y, text, colour=BONE, anchor="l"):
    f = font(UTIL, 22)
    w = tracked_width(text, f, 4)
    tracked(d, x - w if anchor == "r" else x, y, text, f, colour, 4)


def cover():
    src = OUT / "source-images/back.png"
    if not src.exists():
        img = surface(91, light=(0.5, 0.3))
        d = ImageDraw.Draw(img)
        v_lines(d, 560, 300, 560, 980)
        f = font(UTIL, 22)
        tracked(d, (W - tracked_width("WIDE SHOULDERS", f, 4)) / 2, 518, "WIDE SHOULDERS", f, BONE, 4)
        label(d, W / 2 + 215 + 18, 759, "WIDE LATS", LGOLD)
        tracked(d, (W - tracked_width("NARROW WAIST", f, 4)) / 2, 1000, "NARROW WAIST", f, BONE, 4)
        eyebrow(d, 64, "EDISON TRAINS  ·  CALISTHENICS")
        y = ctext(d, 110, "THE SCIENCE OF THE", fit(HEAD, "THE SCIENCE OF THE", 72, 900), BONE) + 18
        ctext(d, y, "V-TAPER", font(HEAD, 190), GOLD)
        body_lines(d, 1074, "Broad shoulders. Wide lats. Tight waist. Here's how to build it without a gym.", 30, 900, BONE)
        return img
    im = Image.open(src).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    img = im.crop(((im.width - W) // 2, 0, (im.width - W) // 2 + W, H))
    a = np.asarray(img, np.float32)
    yy = np.arange(H, dtype=np.float32)[:, None]
    shade = np.clip((yy - 760) / 160, 0, 1) * .75
    a = a * (1 - shade[..., None]) + np.array(INK, np.float32) * shade[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(img)
    # points on this photo: outer shoulders at y 432, waist at y 681
    sl, sr, sy = 278, 802, 432
    wl, wr, wy = 400, 680, 681
    for (x0, y0), (x1, y1) in (((sl, sy), (wl, wy)), ((sr, sy), (wr, wy))):
        d.line((x0, y0, x1, y1), fill=GOLD, width=3)
    d.line((sl, sy, sr, sy), fill=LGOLD, width=1)
    d.line((wl, wy, wr, wy), fill=LGOLD, width=1)
    for x, y in ((sl, sy), (sr, sy), (wl, wy), (wr, wy)):
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=GOLD)
    f = font(UTIL, 19)
    col = 905
    for lines, (px, py), ly, c in ((("WIDE", "SHOULDERS"), (sr, sy), sy - 22, BONE),
                                   (("WIDE", "LATS"), ((sr + wr) / 2, (sy + wy) / 2), (sy + wy) / 2 - 22, LGOLD),
                                   (("NARROW", "WAIST"), (wr, wy), wy - 22, BONE)):
        d.line((px + 10, py, col - 12, ly + 22), fill=GOLD, width=2)
        for k, t in enumerate(lines):
            tracked(d, col, ly + k * 26, t, f, c, 3)
    eyebrow(d, 840, "EDISON TRAINS  ·  CALISTHENICS")
    y = ctext(d, 884, "THE SCIENCE OF THE", fit(HEAD, "THE SCIENCE OF THE", 68, 900), BONE) + 16
    y = ctext(d, y, "V-TAPER", font(HEAD, 168), GOLD) + 30
    body_lines(d, y, "Broad shoulders. Wide lats. Tight waist. Built without a gym.", 27, 940, BONE)
    return img




def what_it_is():
    img = surface(92, light=(0.9, 0.05))
    frame(img)
    d = ImageDraw.Draw(img)
    eyebrow(d, 150, "WHAT IT ACTUALLY IS")
    y = ctext(d, 210, "IT'S A RATIO,", font(HEAD, 120), BONE) + 22
    ctext(d, y, "NOT A MUSCLE.", font(HEAD, 120), GOLD)
    v_lines(d, 520, 290, 560, 860)
    f = font(UTIL, 22)
    tracked(d, (W - tracked_width("SHOULDERS", f, 4)) / 2, 520, "SHOULDERS", f, BONE, 4)
    tracked(d, (W - tracked_width("WAIST", f, 4)) / 2, 880, "WAIST", f, BONE, 4)
    body_lines(d, 960, "The V-taper is your shoulders and lats being wider than your waist. Widen the top, "
                       "tighten the bottom, and the ratio does the rest.", 32, 880)
    return img


AREAS = [("01", "SHOULDERS", "Build the width up top",
          "Your side delts set how wide you look. Wider shoulders make the same waist look smaller."),
         ("02", "LATS", "Create the V",
          "Lats flare from under your arms down your back. They're what turns a box into a V."),
         ("03", "WAIST", "Keep it tight",
          "This one is mostly body fat, not muscle. Train your core for strength, but don't chase bigger obliques.")]


def areas():
    img = surface(93, light=(0.1, 0.05))
    frame(img)
    d = ImageDraw.Draw(img)
    eyebrow(d, 110, "THE 3 AREAS THAT MAKE IT")
    ctext(d, 160, "WHAT BUILDS A V", font(HEAD, 104), BONE)
    y = 340
    for num, name, tag, body in AREAS:
        d.line((92, y, 988, y), fill=GOLD, width=1)
        nf = font(NUMERAL, 96)
        d.text((92, y + 34 - nf.getbbox("0")[1]), num, font=nf, fill=GOLD)
        hf = font(HEAD, 64)
        d.text((260, y + 34 - hf.getbbox("H")[1]), name, font=hf, fill=BONE)
        tracked(d, 260, y + 116, tag.upper(), font(UTIL, 20), LGOLD, 4)
        bf = font(BODY, 27)
        from build_monumental_singles_2026_11_13 import wrap
        yy = y + 158
        for line in wrap(bf, body, 720):
            d.text((260, yy), line, font=bf, fill=STONE)
            yy += 38
        y += 270
    return img


EXERCISES = [("SHOULDERS", "3–4 SETS  ·  8–15 REPS", ["Pike push-ups", "Wall handstand push-ups", "Band lateral raises"]),
             ("LATS", "3–4 SETS  ·  6–12 REPS", ["Wide-grip pull-ups", "Chin-ups", "Australian rows"]),
             ("CORE", "3 SETS  ·  10–15 REPS / 20–40 S", ["Hanging leg raises", "L-sit holds", "Side planks"])]


def exercises():
    img = surface(94, light=(0.9, 0.05))
    frame(img)
    d = ImageDraw.Draw(img)
    eyebrow(d, 110, "NO GYM NEEDED")
    y = ctext(d, 160, "BEST CALISTHENICS", fit(HEAD, "BEST CALISTHENICS", 96, 900), BONE) + 18
    ctext(d, y, "FOR A V-TAPER", font(HEAD, 96), GOLD)
    y = 395
    for name, dose, moves in EXERCISES:
        d.line((92, y, 988, y), fill=GOLD, width=1)
        hf = font(HEAD, 58)
        d.text((92, y + 30 - hf.getbbox("H")[1]), name, font=hf, fill=BONE)
        df = font(UTIL, 19)
        tracked(d, 988 - tracked_width(dose, df, 3), y + 44, dose, df, LGOLD, 3)
        mf = font(BODY, 30)
        yy = y + 112
        for m in moves:
            d.ellipse((96, yy + 13, 106, yy + 23), fill=GOLD)
            d.text((126, yy), m, font=mf, fill=BONE)
            yy += 46
        y += 250
    return img


FORMULA = [("EAT ENOUGH PROTEIN", "About 1.6–2.2 g per kg of body weight, every day."),
           ("PROGRESSIVE OVERLOAD", "Add reps, slow the tempo, or move to a harder variation."),
           ("GET LEAN", "Lower body fat is what shows the V. Eat in a small surplus to build, a deficit to reveal."),
           ("STAY CONSISTENT", "Follow the plan for months, not weeks."),
           ("SLEEP 7–9 HOURS", "Muscle is built in recovery, not in the workout.")]


def formula():
    img = surface(95, light=(0.1, 0.05))
    frame(img)
    d = ImageDraw.Draw(img)
    eyebrow(d, 100, "THE COMPLETE FORMULA")
    ctext(d, 150, "HOW TO BUILD IT", font(HEAD, 108), BONE)
    y = 330
    from build_monumental_singles_2026_11_13 import wrap
    for i, (h, b) in enumerate(FORMULA):
        d.line((92, y, 988, y), fill=GOLD, width=1)
        nf = font(NUMERAL, 56)
        d.text((92, y + 28 - nf.getbbox("0")[1]), f"{i + 1}", font=nf, fill=GOLD)
        hf = font(HEAD, 46)
        d.text((170, y + 30 - hf.getbbox("H")[1]), h, font=hf, fill=BONE)
        bf = font(BODY, 25)
        yy = y + 96
        for line in wrap(bf, b, 800):
            d.text((170, yy), line, font=bf, fill=STONE)
            yy += 34
        y += 166
    return img


def close():
    img = surface(96, light=(0.5, 0.3))
    frame(img)
    d = ImageDraw.Draw(img)
    eyebrow(d, 330, "THE RESULT")
    y = ctext(d, 390, "BUILD WIDTH.", font(HEAD, 150), BONE) + 26
    y = ctext(d, y, "STAY LEAN.", font(HEAD, 150), GOLD) + 50
    d.line((W / 2 - 48, y, W / 2 + 48, y), fill=GOLD, width=2)
    body_lines(d, y + 46, "Shoulders and lats up, waist down. Save this for your next upper-body day, "
                          "and follow for more calisthenics.", 32, 860)
    return img


def main():
    (OUT / "jpg").mkdir(parents=True, exist_ok=True)
    slides = [("01-hook", cover()), ("02-what-it-is", what_it_is()), ("03-areas", areas()),
              ("04-exercises", exercises()), ("05-formula", formula()), ("06-close", close())]
    pngs = []
    for i, (name, img) in enumerate(slides, 1):
        furniture(img, i, TOTAL)
        img.save(OUT / f"{name}.png", optimize=True)
        img.save(OUT / "jpg" / f"{name}.jpg", quality=93)
        pngs.append(OUT / f"{name}.png")
    sheet = Image.new("RGB", (3 * 380 + 20, 2 * 470 + 20), INK)
    for k, p in enumerate(pngs):
        sheet.paste(Image.open(p).resize((360, 450), Image.LANCZOS), (20 + (k % 3) * 380, 20 + (k // 3) * 470))
    sheet.save(OUT / "preview.jpg", quality=90)
    print("ok")


if __name__ == "__main__":
    main()
