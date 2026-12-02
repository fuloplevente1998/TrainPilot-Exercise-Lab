"""A texturált közös karakter (character-textured.blend) képeinek előkészítése – csak MakeHuman CC0 forrásból.

python3 -I prep_textures.py <makehuman_system_assets_dir> <out_dir>
  <makehuman_system_assets_dir>: a "makehuman_system_assets_cc0.zip" kicsomagolva (skins/, hair/, packs/ ...).

Feldolgozás (determinisztikus, PIL): átméretezés 1024 px-re (LANCZOS) + enyhe elmosás a bőrön, hogy 784x576-os,
16 mintás Cycles-renderben a textúra ne aliasoljon/villogjon (a Cycles nem mipmapel); a bőr átlagszíne lineáris
térben a korábbi, procedurális TP_Skin színére (0.42, 0.25, 0.17) hangolva, a haj a korábbi sötét hajszínre
sötétítve – így a 140 klip színvilága nem változik. A MakeHuman "PUBLICDOMAIN" jelzés (nem UV-terület) kitakarva.
A kimenet a SOURCES.md-ben, a forrás SHA-256 az stdout JSON-ban.
"""
import hashlib
import json
import os
import sys

from PIL import Image, ImageFilter

MH, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SKIN_SRC = os.path.join(MH, "skins/young_caucasian_male/young_lightskinned_male_diffuse.png")
HAIR_SRC = os.path.join(MH, "hair/short02/short02_diffuse.png")
SKIN_TARGET = (0.42, 0.25, 0.17)     # a base TP_Skin Base Color (lineáris)
HAIR_TARGET = (0.040, 0.027, 0.018)  # a base TP_Hair (0.02, 0.013, 0.009) kissé világosabb, hogy a tincsek látsszanak


def to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_srgb(x):
    x = max(0.0, min(1.0, x))
    v = x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return int(round(v * 255))


LUT_LIN = [to_lin(i) for i in range(256)]


def mean_lin(im, box=None, alpha=None):
    px = im.crop(box) if box else im
    a = alpha.crop(box) if (alpha is not None and box) else alpha
    data = list(px.getdata())
    ad = list(a.getdata()) if a is not None else [255] * len(data)
    acc, n = [0.0, 0.0, 0.0], 0
    for (r, g, b), al in zip(data, ad):
        if al > 200:
            acc[0] += LUT_LIN[r]; acc[1] += LUT_LIN[g]; acc[2] += LUT_LIN[b]; n += 1
    return [x / max(n, 1) for x in acc]


def regrade(im, gains):
    luts = []
    for g in gains:
        luts += [to_srgb(LUT_LIN[i] * g) for i in range(256)]
    return im.point(luts)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


lock = {}

# --- bőr ---
im = Image.open(SKIN_SRC).convert("RGB")
W, H = im.size
bg = im.getpixel((int(W * 0.99), int(H * 0.02)))
for x in range(int(W * 0.965), W):          # "PUBLICDOMAIN MAKEHUMAN.ORG" felirat (jobb szél, UV-n kívül)
    for y in range(int(H * 0.70), H):
        im.putpixel((x, y), bg)
im = im.resize((1024, 1024), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
m = mean_lin(im, (int(1024 * 0.20), int(1024 * 0.20), int(1024 * 0.45), int(1024 * 0.55)))  # törzs-folt
im = regrade(im, [t / c for t, c in zip(SKIN_TARGET, m)])
p = os.path.join(OUT, "skin_albedo.jpg")
im.save(p, "JPEG", quality=92, optimize=True)
lock["skin_albedo.jpg"] = {"source": os.path.relpath(SKIN_SRC, MH), "source_sha256": sha(SKIN_SRC),
                           "sha256": sha(p), "bytes": os.path.getsize(p), "measured_mean_lin": [round(x, 4) for x in m]}

# --- haj (RGBA, az alfa a renderben bináris küszöb) ---
im = Image.open(HAIR_SRC).convert("RGBA").resize((1024, 1024), Image.LANCZOS)
rgb, a = im.convert("RGB"), im.getchannel("A")
m = mean_lin(rgb, alpha=a)
rgb = regrade(rgb, [t / c for t, c in zip(HAIR_TARGET, m)])
rgb.putalpha(a)
p = os.path.join(OUT, "hair_short02_albedo.png")
rgb.save(p, "PNG", optimize=True)
lock["hair_short02_albedo.png"] = {"source": os.path.relpath(HAIR_SRC, MH), "source_sha256": sha(HAIR_SRC),
                                   "sha256": sha(p), "bytes": os.path.getsize(p), "measured_mean_lin": [round(x, 4) for x in m]}
json.dump(lock, sys.stdout, indent=1)
print()
