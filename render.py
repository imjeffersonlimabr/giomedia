"""Renders GioMedia Instagram carousels (PNG 1080x1350) from a JSON plan, in the style of the
approved launch post (inspire/): full-bleed photo, soft dark gradient, GioMedia logo on top,
uppercase serif title and an italic serif subtitle near the bottom.
Needs only Python + Pillow (pip install pillow), so it runs in the cloud.

Usage:  python3 render.py posts/YYYY-MM-DD/plan.json

Plan format:
{
  "date": "YYYY-MM-DD",
  "posts": [
    {
      "id": "01",                       # output: posts/<date>/<id>/slide-NN.png
      "time": "08:00",                  # America/New_York
      "pillar": "luxury | hospitality | ai | media",
      "topic": "short topic",
      "caption": "post text (English)",
      "alt": "one-sentence description for accessibility",
      "sources": ["https://...", ...],  # where the facts were checked
      "ready": false,                   # true = slides already finished (e.g. owner's files): just copied
      "slides": [ <slide>, ... ]        # 4 to 7 slides
    }
  ]
}

Slide:
  {"title": "MIAMI DESIGN DISTRICT", "sub": "Where Architecture, Fashion and VIP Hospitality Meet",
   "kicker": "01 · THE TREND",        # optional small label above the title
   "img": "https://cdn.pixabay.com/..._1280.jpg" or a repo-relative path,
   "focus": 0.5}                       # optional vertical crop focus, 0 = top, 1 = bottom
  For "ready": true posts use {"file": "path/to/finished.png"} instead.

Fit limits: title up to ~24 characters per line (max 2 lines, ~40 chars total),
subtitle up to ~110 characters (max 3 lines). The script prints AVISO/WARNING when text does not fit.
"""
import io, json, sys, pathlib, shutil, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE = pathlib.Path(__file__).resolve().parent
F_ROMAN = BASE / "fonts" / "PlayfairDisplay.ttf"
F_ITALIC = BASE / "fonts" / "PlayfairDisplay-Italic.ttf"
LOGO = BASE / "assets" / "logo-giomedia.png"
W, H = 1080, 1350
WHITE = (255, 255, 255)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

_f = {}
def font(path, px, wght=400):
    k = (str(path), px, wght)
    if k not in _f:
        f = ImageFont.truetype(str(path), px)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        _f[k] = f
    return _f[k]

def tw(txt, f, track=0):
    return f.getlength(txt) + track * max(len(txt) - 1, 0)

def draw_tracked(d, x, y, txt, f, fill, track):
    if not track:
        d.text((x, y), txt, font=f, fill=fill); return
    for ch in txt:
        d.text((x, y), ch, font=f, fill=fill); x += f.getlength(ch) + track

def wrap(txt, f, maxw, track=0):
    words, lines, cur = txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if cur and tw(t, f, track) > maxw:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    return lines

def balance(txt, f, maxw, track=0):
    """Wraps into the same number of lines as a greedy wrap, but with even line lengths."""
    lines = wrap(txt, f, maxw, track)
    n = len(lines)
    if n < 2: return lines
    best = lines
    lo, hi = maxw * 0.5, maxw
    for _ in range(18):
        mid = (lo + hi) / 2
        t = wrap(txt, f, mid, track)
        if len(t) <= n:
            best, hi = t, mid
        else:
            lo = mid
    return best

_cache = {}
def load(src):
    if src in _cache: return _cache[src]
    if str(src).startswith("http"):
        req = urllib.request.Request(src, headers={"User-Agent": UA, "Referer": "https://pixabay.com/"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=40).read()))
    else:
        im = Image.open(BASE / src)
    im = ImageOps.exif_transpose(im).convert("RGB")
    _cache[src] = im
    return im

def gradient_overlay(im):
    """Overall slight darkening, a soft top shade for the logo and a deep bottom fade for the text."""
    shade = Image.new("L", (1, H))
    vals = []
    for y in range(H):
        t = y / H
        a = 0.16                                   # base darkening
        if t < 0.16: a = max(a, 0.38 * (1 - t / 0.16) + 0.16 * (t / 0.16))
        if t > 0.48:
            u = (t - 0.48) / 0.52
            a = max(a, 0.16 + 0.74 * (u ** 1.1))
        vals.append(int(255 * min(a, 0.9)))
    shade.putdata(vals)
    black = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.composite(black, im, shade.resize((W, H)))

def slide(s, warns, name):
    photo = load(s["img"])
    focus = float(s.get("focus", 0.5))
    im = ImageOps.fit(photo, (W, H), Image.LANCZOS, centering=(0.5, focus))
    if photo.size[0] < W * 0.75:
        warns.append(f"{name}: low-resolution photo ({photo.size[0]}px wide)")
    im = gradient_overlay(im)
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))   # text layer, gets a soft shadow
    d = ImageDraw.Draw(txt)

    logo = Image.open(LOGO).convert("RGBA")
    im.paste(logo, (int(W / 2 - logo.size[0] / 2), 72), logo)

    ft = font(F_ROMAN, 74, 400)
    fs = font(F_ITALIC, 44, 500)
    fk = font(F_ROMAN, 28, 600)
    title = s["title"].upper().replace("'", "’")
    tl = balance(title, ft, 900, 1)
    sl = balance(s.get("sub", ""), fs, 800) if s.get("sub") else []
    if len(tl) > 2: warns.append(f"{name}: title wraps to {len(tl)} lines — shorten it")
    if len(sl) > 3: warns.append(f"{name}: subtitle wraps to {len(sl)} lines — shorten it")

    t_lh, s_lh = 86, 58
    h = len(tl) * t_lh + (22 + len(sl) * s_lh if sl else 0)
    kicker = s.get("kicker", "").upper()
    if kicker: h += 52
    y = 1232 - h
    if kicker:
        x = W / 2 - tw(kicker, fk, 5) / 2
        draw_tracked(d, x, y, kicker, fk, (236, 226, 206), 5)
        y += 52
    for ln in tl:
        draw_tracked(d, W / 2 - tw(ln, ft, 1) / 2, y, ln, ft, WHITE, 1); y += t_lh
    y += 22
    for ln in sl:
        d.text((W / 2 - fs.getlength(ln) / 2, y), ln, font=fs, fill=WHITE); y += s_lh
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow.putalpha(txt.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.75)))
    im = im.convert("RGBA")
    im.alpha_composite(shadow); im.alpha_composite(txt)
    return im.convert("RGB")

def main(path):
    path = pathlib.Path(path).resolve()
    plan = json.loads(path.read_text(encoding="utf-8"))
    errors, warns = [], []
    for p in plan["posts"]:
        out = path.parent / p["id"]; out.mkdir(parents=True, exist_ok=True)
        for i, s in enumerate(p["slides"], 1):
            name = f"{p['id']} slide {i}"
            try:
                if p.get("ready"):
                    src = BASE / s["file"]
                    Image.open(src).convert("RGB").save(out / f"slide-{i:02d}.jpg", quality=92)
                else:
                    slide(s, warns, name).save(out / f"slide-{i:02d}.jpg", quality=92)
            except Exception as e:
                errors.append(f"{name}: {e}")
        print("ok", p["id"], f"({len(p['slides'])} slides)")
    if warns: print("\nAVISO / WARNING:\n" + "\n".join(warns))
    if errors:
        print("\nERROS / ERRORS:\n" + "\n".join(errors)); sys.exit(1)

if __name__ == "__main__":
    main(sys.argv[1])
