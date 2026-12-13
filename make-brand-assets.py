#!/usr/bin/env python3
"""make-brand-assets.py — regenerate the favicon set + og-image from the palette.

Why this exists: brand assets lag palette changes (flagged "re-tint at ship" in
DECISIONS-INBOX at trials #11 and #12). The phase-3 generator was a scratch
script lost to cache pruning, so this rebuilds the og-image from the recorded
phase-3 design (name in Geist 700 + sky underscore, mono kicker, muted
subtitle, grounded proof panels mirroring the live hero proof panel) and
re-renders the favicon set from the same 64px motif as favicon.svg.

Palette source of truth: src/styles/global.css :root tokens (Earth Sky —
trial #12, owner verdict 2026-12-13). If the palette changes again, update
PALETTE here (or read it from global.css) and re-run.

Usage:   python make-brand-assets.py [--fonts-dir DIR]
Fonts:   Geist + Geist Mono TTFs. On this machine they live at D:/AI/fonts3
         (converted from the self-hosted woff2 kit, phase 3). Requires Pillow.
Output:  public/favicon.svg, public/favicon.ico (16/32/48),
         public/apple-touch-icon.png (180), public/og-image.png (1200x630).
"""

import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parent
PUBLIC = REPO / "public"

# Earth Sky palette (global.css :root, oklch -> hex equivalents, round-trip exact)
BG        = (0, 0, 0)        # --bg
SURFACE2  = (21, 26, 34)     # --surface2  #151a22
BORDER    = (57, 65, 79)     # --border    #39414f
TEXT      = (240, 240, 240)  # --text      #f0f0f0
MUTED     = (158, 159, 157)  # --muted     #9e9f9d
SKY       = (26, 123, 231)   # --gold      #1a7be7 (CTA family + graphics)
SKY_DIM   = (36, 132, 242)   # --gold-dim  #2484f2 (supporting accent text)

GLOW_ALPHA = 46  # 0-255 peak of the bottom atmosphere on the og card (~0.18)


def hexs(c):
    return "#%02x%02x%02x" % c


# ---------------------------------------------------------------- favicon set

def motif_master(size):
    """The favicon.svg motif at `size` px: rounded square + accent bar.
    Geometry matches favicon.svg's 64px viewBox (rect 64x64 r13; bar 36x9 at
    (14,40) r2.5), scaled."""
    k = size / 64.0
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=13 * k, fill=BG + (255,))
    d.rounded_rectangle([14 * k, 40 * k, (14 + 36) * k, (40 + 9) * k],
                        radius=2.5 * k, fill=SKY + (255,))
    return im


def write_favicon_svg():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<rect width="64" height="64" rx="13" fill="%s"/>'
        '<rect x="14" y="40" width="36" height="9" rx="2.5" fill="%s"/></svg>\n'
        % (hexs(BG), hexs(SKY))
    )
    # write_bytes, not write_text: Windows text mode would inject CRLF and
    # drift the working copy from the LF-normalized repo blob (eol=lf).
    (PUBLIC / "favicon.svg").write_bytes(svg.encode("utf-8"))


def write_favicon_ico():
    master = motif_master(512)  # supersampled; Pillow resamples per size
    master.save(PUBLIC / "favicon.ico", format="ICO",
                sizes=[(16, 16), (32, 32), (48, 48)])


def write_apple_touch():
    # 180x180 full-bleed (square corners; iOS masks it) — same motif, no rounding
    k = 720 / 64.0
    im = Image.new("RGBA", (720, 720), BG + (255,))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([14 * k, 40 * k, (14 + 36) * k, (40 + 9) * k],
                        radius=2.5 * k, fill=SKY + (255,))
    im = im.resize((180, 180), Image.Resampling.LANCZOS)
    im.save(PUBLIC / "apple-touch-icon.png", format="PNG")


# ------------------------------------------------------------------- og-image

def load_fonts(fonts_dir):
    # Geist variable TTFs only — the static geist400/700 files sometimes found
    # next to them are corrupt legacy-kit downloads (length-prefixed containers
    # FreeType rejects; phase-3 record). Weights come from variation axes.
    def var(name, size, wght):
        f = ImageFont.truetype(str(fonts_dir / name), size)
        try:
            axes = f.get_variation_axes()
            if axes:
                vals = []
                for a in axes:  # dict form (Pillow >=13) or tuple (older)
                    if isinstance(a, dict):
                        aname, dflt = a.get("name", b""), a["default"]
                    else:
                        aname, _lo, dflt, _hi = a
                    if isinstance(aname, bytes):
                        aname = aname.decode("utf-8", "replace")
                    low = aname.lower()
                    vals.append(wght if ("wght" in low or "weight" in low) else dflt)
                f.set_variation_by_axes(vals)
        except Exception:
            pass  # static or axis-less font: default weight stands
        return f

    return {
        "sans400": var("geist-var.ttf", 27, 400),
        "sans700": var("geist-var.ttf", 92, 700),
        "mono_kicker": var("geistmono-var.ttf", 23, 400),
        "mono_small": var("geistmono-var.ttf", 17, 400),
        "mono_url": var("geistmono-var.ttf", 20, 400),
        "mono_val": var("geistmono-var.ttf", 40, 600),
    }


def glyph_ok(font, ch):
    if ch == " ":
        return True
    try:
        bb = font.getmask(ch).getbbox()
    except Exception:
        return False
    return bb is not None and bb[2] > bb[0]


def tracked_text(d, xy, text, font, fill, tracking=1.5):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + tracking
    return x


def wrap(d, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def write_og_image(fonts):
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)

    # bottom atmosphere — the Descent language: sky glow rising from the bottom
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 2 - 760, H - 330, W // 2 + 760, H + 430], fill=SKY + (GLOW_ALPHA,))
    glow = glow.filter(ImageFilter.GaussianBlur(190))
    im = Image.alpha_composite(im.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(im)

    # frame (matches the site's rounded-card language)
    d.rounded_rectangle([28, 28, W - 29, H - 29], radius=16, outline=BORDER, width=2)

    # kicker (mono, sky — brand graphic role)
    tracked_text(d, (84, 88), "LOCAL-FIRST TOOLS · EVAL HARNESSES · PHASE-GATED PROCESS",
                 fonts["mono_kicker"], SKY, tracking=1.5)

    # name + sky underscore (h1 motif: "Seth Luksik_")
    name_w = d.textlength("Seth Luksik", font=fonts["sans700"])
    d.text((82, 172), "Seth Luksik", font=fonts["sans700"], fill=TEXT)
    d.text((82 + name_w, 172), "_", font=fonts["sans700"], fill=SKY)

    # subtitle (verbatim site string; "/" fallback if the arrow glyph is absent)
    sub = "IT support → AI-assisted development"
    if not glyph_ok(fonts["sans400"], "→"):
        sub = "IT support / AI-assisted development"
    d.text((84, 300), sub, font=fonts["sans400"], fill=MUTED)

    # proof panels — mirror the live hero proof panel (grounded facts only)
    panels = [
        ("68.4%", "priority-exact accuracy — 38-case golden set"),
        ("183 tests", "~9 s, no network — stdlib only"),
        ("AMO-signed", ".xpi via GitHub Releases — Firefox 140+"),
    ]
    px, py, gap, ph = 84, 388, 24, 148
    pw = (W - 2 * px - 2 * gap) // 3
    for i, (val, lab) in enumerate(panels):
        x0 = px + i * (pw + gap)
        d.rounded_rectangle([x0, py, x0 + pw, py + ph], radius=12,
                            fill=SURFACE2, outline=BORDER, width=2)
        d.text((x0 + 22, py + 24), val, font=fonts["mono_val"], fill=SKY_DIM)
        ly = py + 84
        for line in wrap(d, lab, fonts["mono_small"], pw - 44):
            d.text((x0 + 22, ly), line, font=fonts["mono_small"], fill=MUTED)
            ly += 24

    # bottom line: URL left, location right (both grounded)
    d.text((84, 562), "pownque.github.io", font=fonts["mono_url"], fill=MUTED)
    right = "Pittsburgh, PA · remote-friendly"
    d.text((W - 84 - d.textlength(right, font=fonts["mono_small"]), 566),
           right, font=fonts["mono_small"], fill=MUTED)

    im.save(PUBLIC / "og-image.png", format="PNG", optimize=True)
    return sub


# --------------------------------------------------------------------- audit

def audit():
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        print(("  PASS " if cond else "  FAIL ") + label + (" — " + detail if detail else ""))
        ok = ok and cond

    print("audit:")
    svg = (PUBLIC / "favicon.svg").read_text()
    check("favicon.svg: new tokens", hexs(BG) in svg and hexs(SKY) in svg)
    check("favicon.svg: old tokens gone", "#1a1a1d" not in svg and "#d4af37" not in svg)

    ico = Image.open(PUBLIC / "favicon.ico")
    sizes = set(ico.info.get("sizes", []))
    check("favicon.ico: 16/32/48", sizes == {(16, 16), (32, 32), (48, 48)}, str(sorted(sizes)))
    big = ico.convert("RGBA")  # default frame; sample proportionally (any size)
    w, h = big.size
    check("favicon.ico: transparent corner", big.getpixel((0, 0))[3] == 0)
    check("favicon.ico: black body", big.getpixel((w // 2, int(h * 0.25)))[:3] == BG,
          str(big.getpixel((w // 2, int(h * 0.25)))))
    check("favicon.ico: sky bar", big.getpixel((w // 2, int(h * 0.69)))[:3] == SKY,
          str(big.getpixel((w // 2, int(h * 0.69)))))

    at = Image.open(PUBLIC / "apple-touch-icon.png")
    check("apple-touch: 180x180", at.size == (180, 180), str(at.size))
    check("apple-touch: full-bleed corners",
          all(at.getpixel(p)[3] == 255 for p in [(0, 0), (179, 0), (0, 179), (179, 179)]))
    atc = at.convert("RGB")
    check("apple-touch: sky bar", atc.getpixel((90, 125)) == SKY, str(atc.getpixel((90, 125))))
    check("apple-touch: black field", atc.getpixel((90, 40)) == BG, str(atc.getpixel((90, 40))))

    og = Image.open(PUBLIC / "og-image.png").convert("RGB")
    check("og: 1200x630", og.size == (1200, 630), str(og.size))
    px = og.load()
    counts = {}
    for t, name in [(BG, "bg"), (BORDER, "border"), (TEXT, "name-text"),
                    (MUTED, "muted"), (SURFACE2, "panel"), (SKY, "sky-accent"),
                    (SKY_DIM, "sky-dim-value")]:
        n = sum(1 for y in range(0, 630, 3) for x in range(0, 1200, 3)
                if all(abs(a - b) <= 6 for a, b in zip(px[x, y], t)))
        counts[name] = n
        check(f"og: {name} {hexs(t)} present", n > 40, f"~{n*9}px")
    size_kb = (PUBLIC / "og-image.png").stat().st_size / 1024
    check("og: < 200 KB", size_kb < 200, f"{size_kb:.1f} KB")
    # glow sanity: bottom-center blue excess over the top
    def mean(x0, x1, y0, y1):
        tot = n = 0
        for y in range(y0, y1, 4):
            for x in range(x0, x1, 4):
                r, g, b = px[x, y]
                tot += b - max(r, g)
                n += 1
        return tot / n
    top, bottom = mean(100, 1100, 40, 120), mean(100, 1100, 560, 600)
    check("og: atmosphere rises bottom-ward", bottom - top > 4.0,
          f"top {top:.1f} -> bottom {bottom:.1f}")

    print("audit:", "ALL PASS" if ok else "FAILURES ABOVE")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts-dir", default="D:/AI/fonts3")
    args = ap.parse_args()
    fonts_dir = Path(args.fonts_dir)
    missing = [n for n in ("geist-var.ttf", "geistmono-var.ttf")
               if not (fonts_dir / n).exists()]
    if missing:
        sys.exit(f"missing fonts in {fonts_dir}: {missing}")

    write_favicon_svg()
    write_favicon_ico()
    write_apple_touch()
    fonts = load_fonts(fonts_dir)
    sub = write_og_image(fonts)
    print(f"subtitle variant: {sub}")
    sys.exit(0 if audit() else 1)


if __name__ == "__main__":
    main()