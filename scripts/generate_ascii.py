#!/usr/bin/env python3
"""Animated ASCII portrait: a wave travels through the characters themselves.

usage: python scripts/generate_ascii.py [photo] [out.gif]
needs: pillow numpy opencv-python-headless
"""
import sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

RAMP = " .:-+*%#@"            # sparse -> dense
COLS = 128
CW, CH = 6, 10                # pixel size of one character cell
FRAMES, MS = 36, 90           # 36 x 90 ms = 3.24 s loop
BG = (13, 17, 23)
CROP = (142, 52, 544, 572)     # left, top, right, bottom on a 685x613 photo
CAP_TEXT = "Up in the cloud"
CAP_POS = (343, 141)          # centre of the cap lettering on the photo
FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "DejaVuSansMono-Bold.ttf", "consolab.ttf",
]


def font(size):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    raise SystemExit("No monospace font found; edit FONTS.")


def cutout(rgb):
    """Separate the person from the plain studio backdrop."""
    h, w = rgb.shape[:2]
    lab_img = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    # model the backdrop's soft gradient from the two side margins, row by row
    left = np.median(lab_img[:, 5:60], axis=1)
    right = np.median(lab_img[:, w - 60:w - 8], axis=1)
    mix = np.linspace(0, 1, w)[None, :, None]
    back = left[:, None, :] * (1 - mix) + right[:, None, :] * mix
    dist = np.linalg.norm((lab_img - back) * np.array([0.7, 1.6, 1.6]), axis=2)
    mask = np.where(dist < 12, cv2.GC_PR_BGD, cv2.GC_PR_FGD).astype(np.uint8)
    mask[dist < 6] = cv2.GC_BGD
    mask[dist > 40] = cv2.GC_FGD
    mask[:, :30] = mask[:, w - 30:] = mask[:30] = cv2.GC_BGD
    bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), mask, None,
                bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
    fg = np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    _, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    return (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.float32)


def prepare(path):
    """Return per-cell tone (0..1) and coverage (0..1)."""
    img = Image.open(path).convert("RGB")
    s = img.width / 685                     # tolerate a resized copy
    img = img.resize((685, round(img.height / s)), Image.LANCZOS)
    rgb = np.array(img)
    alpha = cutout(rgb)
    x0, y0, x1, y1 = CROP
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)[y0:y1, x0:x1]
    alpha = alpha[y0:y1, x0:x1]
    rows = round(COLS * CW * gray.shape[0] / gray.shape[1] / CH)

    # lift shadows and boost local contrast so features survive on black
    lifted = 255 * (gray / 255.0) ** 0.72
    local = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8)).apply(lifted.astype(np.uint8))
    tone = 0.55 * local + 0.45 * lifted
    blur = cv2.GaussianBlur(tone, (0, 0), 3)
    tone = np.clip(tone + 0.9 * (tone - blur), 0, 255) / 255.0

    # ink in thin dark features (glasses, brows, lids, nostrils, lip line)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    hat = cv2.morphologyEx(cv2.GaussianBlur(gray, (0, 0), 1), cv2.MORPH_BLACKHAT, kernel)
    line = np.clip((hat.astype(np.float32) - 10) / 45.0, 0, 1)
    tone = tone * (1 - 0.85 * line)

    # face relief: give the skin its own tonal range, then ink the dark features
    def box(x0_, y0_, x1_, y1_):
        m = np.zeros(gray.shape, np.float32)
        m[y0_ - y0:y1_ - y0, x0_ - x0:x1_ - x0] = 1
        return cv2.GaussianBlur(m, (0, 0), 2)

    face = np.zeros(gray.shape, np.float32)
    cv2.ellipse(face, (343 - x0, 370 - y0), (142, 172), 0, 0, 360, 1, -1)
    face[:max(0, 250 - y0)] = 0
    face = cv2.GaussianBlur(face, (0, 0), 10)
    smooth = cv2.bilateralFilter(gray, 7, 30, 5)
    flo, fhi = np.percentile(smooth[face > 0.9], (2, 98.5))
    skin = np.clip((smooth.astype(np.float32) - flo) / (fhi - flo), 0, 1)
    skin = 0.05 + 0.72 * skin ** 1.15
    skin = np.clip(skin + 1.3 * (skin - cv2.GaussianBlur(skin, (0, 0), 6)), 0, 1)
    tone = 0.72 * tone * (1 - face) + skin * face   # cap and shirt recede

    glasses = box(188, 280, 496, 372)
    frame = np.clip((58 - smooth.astype(np.float32)) / 18.0, 0, 1) * glasses
    tone = tone * (1 - frame)
    size = (COLS, rows)
    t = cv2.resize(tone.astype(np.float32), size, interpolation=cv2.INTER_AREA)
    a = cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
    lo, hi = np.percentile(t[a > 0.5], (1, 99))
    t = np.clip((t - lo) / (hi - lo), 0, 1) ** 1.05

    # features are traced on the character grid so they survive the downscale
    k = 4                                   # supersampling per cell

    def layer():
        return np.zeros((rows * k, COLS * k), np.uint8)

    def pt(x, y):
        return (int((x - x0) / (x1 - x0) * COLS * k), int((y - y0) / (y1 - y0) * rows * k))

    def line_(img, pts, width=1.0, closed=False):
        cv2.polylines(img, [np.array([pt(*q) for q in pts])], closed, 255, int(width * k))

    ink, void, shine = layer(), layer(), layer()
    lenses = ([(208, 291), (262, 284), (318, 295), (313, 340), (291, 361), (235, 361), (214, 340)],
              [(357, 295), (415, 284), (466, 291), (460, 338), (440, 361), (385, 361), (362, 340)])
    for lens in lenses:
        line_(ink, lens, 1.0, True)
    line_(ink, [(318, 303), (337, 297), (357, 303)])
    line_(ink, [(190, 291), (208, 293)])
    line_(ink, [(466, 293), (492, 297)])
    line_(ink, [(186, 254), (250, 222), (343, 208), (435, 222), (500, 254)])   # cap brim
    for ex in (268, 412):                   # eyes: white sclera, dark iris, glint
        eye = np.array([pt(ex - 30, 312), pt(ex - 10, 301), pt(ex + 12, 301),
                        pt(ex + 30, 312), pt(ex + 10, 320), pt(ex - 12, 320)])
        cv2.fillPoly(shine, [eye], 255)
        cv2.circle(void, pt(ex, 311), int(12 / (x1 - x0) * COLS * k), 255, -1)
        line_(void, [(ex - 32, 310), (ex - 10, 298), (ex + 13, 298), (ex + 32, 309)], 0.8)
    line_(void, [(225, 278), (268, 270), (308, 278)], 1.3)                     # brows
    line_(void, [(372, 278), (412, 270), (455, 277)], 1.3)
    line_(void, [(318, 376), (327, 384)], 1.2)                                 # nostrils
    line_(void, [(360, 376), (351, 384)], 1.2)
    line_(void, [(286, 451), (318, 447), (340, 451), (362, 447), (394, 451)], 0.9)  # mouth

    def cells(m):
        return cv2.resize(m.astype(np.float32) / 255, (COLS, rows), interpolation=cv2.INTER_AREA)

    features = (cells(ink), cells(void), cells(shine))

    cap = ((CAP_POS[0] - x0) / (x1 - x0) * COLS, (CAP_POS[1] - y0) / (y1 - y0) * rows)
    return t, a, cap, features


def render(path, scale=1):
    cw, ch_ = CW * scale, CH * scale
    tone, alpha, (cx, cy), (ink, void, shine) = prepare(path)
    rows, cols = tone.shape
    f = font(10 * scale)
    levels = 14
    # colour: dim slate -> light blue -> near white
    stops = np.array([(52, 70, 92), (125, 170, 210), (238, 246, 255)], float)
    colours = [tuple(int(np.interp(i / (levels - 1), (0, .55, 1), stops[:, c]))
                     for c in range(3)) for i in range(levels)]
    glyphs = {}
    for ch in RAMP[1:]:
        m = Image.new("L", (cw, ch_), 0)
        ImageDraw.Draw(m).text((cw / 2, ch_ / 2), ch, font=f, fill=255, anchor="mm")
        glyphs[ch] = m

    # the cap slogan is written with its own letters so it stays readable
    letters = {}
    row, col = int(round(cy)), int(round(cx - len(CAP_TEXT)))
    for i, ch in enumerate(CAP_TEXT):       # spaced one cell apart
        letters[(row, col + 2 * i)] = ch
    band = {(row + dr, c) for dr in (-1, 0, 1) for c in range(col - 2, col + 2 * len(CAP_TEXT) + 1)}

    y, x = np.mgrid[0:rows, 0:cols].astype(float)
    frames = []
    for n in range(FRAMES):
        p = 2 * np.pi * n / FRAMES          # whole cycles only => seamless loop
        horiz = np.sin(2 * np.pi * x / 46 - p)
        diag = np.sin(2 * np.pi * (x + 1.6 * y) / 70 - p)
        wave = 0.68 * horiz + 0.32 * diag
        crest = np.clip(wave, 0, 1) ** 3
        dens = np.clip(0.06 + 0.94 * tone + 0.14 * wave, 0, 1)
        light = np.clip(0.04 + 0.86 * tone + 0.10 * wave + 0.16 * crest, 0, 1)

        im = Image.new("RGB", (cols * cw, rows * ch_), BG)
        d = ImageDraw.Draw(im)
        for r in range(rows):
            for c in range(cols):
                if alpha[r, c] < 0.45:
                    continue
                pos = (c * cw, r * ch_)
                if (r, c) in band:
                    if (r, c) in letters and letters[(r, c)] != " ":
                        d.text((pos[0] + cw / 2, pos[1] + ch_ / 2), letters[(r, c)],
                               font=font(12 * scale), fill=(235, 170, 80), anchor="mm")
                    continue
                d_, l_ = dens[r, c], light[r, c]
                if shine[r, c] > 0.4:
                    d_, l_ = 0.8 + 0.1 * wave[r, c], 0.92 + 0.08 * wave[r, c]
                if void[r, c] > 0.38:
                    d_, l_ = 0.16 + 0.05 * wave[r, c], 0.12
                ch = RAMP[max(1, int(round(d_ * (len(RAMP) - 1))))]
                colour = colours[int(round(np.clip(l_, 0, 1) * (levels - 1)))]
                if ink[r, c] > 0.3:         # spectacle rims and cap brim
                    ch = "@" if wave[r, c] > 0 else "#"
                    colour = colours[-1]
                im.paste(colour, pos, glyphs[ch])
        frames.append(im)
    return frames


def save_gif(frames, out):
    """One shared palette, so unchanged pixels stay identical between frames."""
    sheet = Image.new("RGB", (frames[0].width, frames[0].height * 4))
    for i in range(4):
        sheet.paste(frames[i * len(frames) // 4], (0, i * frames[0].height))
    pal = sheet.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(out, save_all=True, append_images=q[1:], duration=MS, loop=0,
              optimize=True, disposal=1)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "assets/photo.png"
    out = sys.argv[2] if len(sys.argv) > 2 else "assets/ascii-portrait.gif"
    frames = render(src)
    save_gif(frames, out)
    print(out, frames[0].size, len(frames), "frames")
