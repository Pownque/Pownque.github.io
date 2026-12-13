"""make-earth-alpha.py — bake transparency into the Earth-limb image so the
site's CSS atmosphere shows through EMPTY SPACE only — never the planet.

HISTORY (owner feedback, 2026-12-13):
  EDIT-3 ("black bleeding through … not smooth … the image's black is almost
  like a gradient itself"): the first bake seeded floods on the top, right AND
  bottom edges. The bottom/right seeds sat on the PLANET side — the image's
  lower-left is the Earth's night side (luma 0.1-4, inside the limb circle),
  so the flood crawled in and masked real Earth ("the actual earth has been
  masked over as well and is now the blue color over gradient. We don't want
  this.").

GEOMETRY (measured, ridge circle-fit, residual 3.1px):
  The limb is an arc of a circle with center (-15262, 49703) and R = 50986 px
  in source coordinates — the disk center lies far off the lower-left, off
  image. Consequences:
    * SPACE is the region ABOVE the limb band (top-right of frame); it is one
      connected region touching the top edge across the full width (the band
      never rises above source y~1055).
    * The PLANET (night side + limb band + everything below the tail) is
      INSIDE the circle, entirely below the band.
    * The bright band (luma 37-171) plus its outer fringe (luma 24-117 out to
      ~R+600) is a continuous wall across the full image width — a flood
      seeded ONLY on the top edge can never cross it, so the planet is
      unreachable by construction, not by threshold luck.

HOW (EDIT-4):
  1. Flood-fill from TOP-edge seeds only, through luma < T_FILL, at 1/4 scale
     (morphological reconstruction, numpy).
  2. alpha = 0 inside the fill (space), 255 elsewhere (planet + band).
  3. Gaussian-blur the alpha (sigma 8 at 1/4 scale = ~32px full-res) so the
     band's outer fringe ramps semi-transparent and melts into the CSS glow.
  4. Save RGBA WebP in place. The original lives in git (2cd533c) and in
     scratch/earth-alpha-work/original.webp.
  5. PROTECTIONS: (a) zero filled pixels inside the fitted limb circle
     (r < 0.995R) — the definitive planet gate; (b) region alpha checks
     (night side / band core must be 255, space must be ~0); (c) visible-region
     PSNR self-gate vs the pre-bake original (>= 40 dB) — WebP quantizes
     don't-care RGB under fully transparent pixels (~31 dB there is normal),
     so the gate measures alpha>=8 pixels only.

Run:  D:/AI/basalt/.venv/Scripts/python.exe make-earth-alpha.py [--dry]
      (--dry reports stats without writing)
"""
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

SRC = "assets/earth-limb.webp"
T_FILL = 20          # luma ceiling for "space" during the flood
SCALE = 4            # flood+blur at 1/4 scale, alpha upscaled to full res
SIGMA_QUARTER = 8    # ~32px full-res transition ramp

# Fitted limb circle (ridge circle-fit, residual 3.1px) — source coordinates.
LIMB_CX, LIMB_CY, LIMB_R = -15262.0, 49703.0, 50986.0


def flood_space(luma_q, seeds, t_fill):
    """Morphological reconstruction: grow a seed mask through luma<t pixels.
    4-connected, iterated dilate-and-intersect (vectorized)."""
    allowed = luma_q < t_fill
    mask = np.zeros_like(allowed)
    dq = deque()
    for y, x in seeds:
        y, x = min(max(y, 0), luma_q.shape[0] - 1), min(max(x, 0), luma_q.shape[1] - 1)
        if allowed[y, x] and not mask[y, x]:
            mask[y, x] = True
            dq.append((y, x))
    # seed BFS first (cheap), then vectorized reconstruction for the bulk
    h, w = allowed.shape
    while dq:
        y, x = dq.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and allowed[ny, nx] and not mask[ny, nx]:
                mask[ny, nx] = True
                dq.append((ny, nx))
    # vectorized dilation rounds for everything the BFS hasn't reached
    changed = True
    while changed:
        grown = mask.copy()
        grown[1:, :] |= mask[:-1, :]
        grown[:-1, :] |= mask[1:, :]
        grown[:, 1:] |= mask[:, :-1]
        grown[:, :-1] |= mask[:, 1:]
        grown &= allowed
        changed = bool((grown & ~mask).any())
        mask = grown
    return mask


def main():
    dry = "--dry" in sys.argv
    im = Image.open(SRC).convert("RGB")
    W, H = im.size
    a = np.asarray(im).astype(np.float32)
    luma_full = .2126 * a[:, :, 0] + .7152 * a[:, :, 1] + .0722 * a[:, :, 2]

    # 1/4-scale luma (block mean) for the flood
    h4, w4 = H // SCALE, W // SCALE
    luma_q = luma_full[:h4 * SCALE, :w4 * SCALE].reshape(h4, SCALE, w4, SCALE).mean(axis=(1, 3))

    # Seeds: TOP EDGE ONLY. Space is the connected region above the limb band;
    # the band never rises above source y~1055 (y4~264), so every top-edge
    # seed is in space, and the band+fringe wall (luma>=24 across the full
    # width) makes the planet unreachable. No right/bottom seeds — those sat
    # on the night side and ate the Earth in EDIT-3.
    seeds = [(2, int(w4 * f)) for f in (0.05, 0.25, 0.5, 0.75, 0.95)]
    filled_q = flood_space(luma_q, seeds, T_FILL)
    print(f"flood @1/4 scale T<{T_FILL}, top-edge seeds: {filled_q.mean()*100:.1f}% of image is space")

    # upscaled alpha: 0 inside fill, 255 elsewhere, blurred boundary.
    # STAYS UINT8 END TO END — a float32 intermediate here corrupts putalpha
    # (mode-F reinterpretation garbles the alpha plane and the WebP encoder
    # then collapses the bright RGB; caught by the RGB-vs-original PSNR gate
    # below, 10 dB bad vs 49 dB good).
    alpha_full = np.where(
        np.kron(filled_q, np.ones((SCALE, SCALE), bool)), 0.0, 255.0
    ).astype(np.uint8)
    alpha_im = Image.fromarray(alpha_full).filter(ImageFilter.GaussianBlur(SIGMA_QUARTER * SCALE))
    alpha = np.asarray(alpha_im)  # uint8

    # --- PROTECTION (a): the definitive planet gate — no pixel inside the
    # fitted limb circle (r < 0.995R) may be filled (transparent).
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    inside = np.hypot(xx - LIMB_CX, yy - LIMB_CY) < LIMB_R * 0.995
    filled_full = np.kron(filled_q, np.ones((SCALE, SCALE), bool))
    eaten = int((filled_full & inside).sum())
    print(f"planet gate: filled pixels inside limb circle: {eaten} (want 0)")
    if eaten:
        raise SystemExit(f"PLANET EATEN — {eaten} pixels inside the limb circle marked transparent. Restore from git (2cd533c) and re-check the seeds.")

    # region stats (band = rows 603-1726, what the site shows on desktop)
    def region_stats(name, y0, y1, x0, x1, want):
        al = alpha[y0:y1, x0:x1]
        lu = luma_full[y0:y1, x0:x1]
        flag = "OK " if (want == 0 and al.mean() < 12) or (want == 255 and al.mean() > 243) else "!! "
        print(f"  {flag}{name}: alpha mean {al.mean():6.1f} (want ~{want}) | luma mean {lu.mean():5.1f}")

    print("region alpha/luma after bake:")
    region_stats("night side BL (planet!)", int(H*.72), H, 0, int(W*.35), 255)
    region_stats("below-tail BR (planet!)", int(H*.90), H, int(W*.80), W, 255)
    region_stats("band limb core", int(H*.35), int(H*.55), int(W*.25), int(W*.45), 255)
    region_stats("band top-right space", 603, 1000, int(W*.75), W, 0)
    region_stats("top space (y<512)", 0, 512, 0, W, 0)
    # safety: the fill must never mark bright limb pixels transparent
    bright_in_fill = (luma_full > 48) & filled_full
    print(f"safety: pixels luma>48 marked transparent: {int(bright_in_fill.sum())} (want 0)")

    if dry:
        print("--dry: not writing")
        return
    out = im.copy()
    out.putalpha(Image.fromarray(alpha))  # uint8 -> L automatically
    out.save(SRC, "WEBP", quality=90, method=6)
    import os
    print(f"wrote {SRC} ({os.path.getsize(SRC):,} bytes, RGBA)")

    # SELF-GATE: reload and prove the VISIBLE RGB survived the re-encode (the
    # float32-putalpha bug collapsed bright RGB to 10 dB PSNR silently).
    # Gate on alpha>=8 pixels only: WebP treats RGB under fully transparent
    # pixels as don't-care and quantizes it (measured: 31 dB there vs 45 dB
    # visible — the invisible region is never rendered, so it cannot corrupt
    # the picture).
    back_im = Image.open(SRC)
    back = np.asarray(back_im.convert("RGB")).astype(np.float32)
    vis = np.asarray(back_im.getchannel("A")) >= 8
    mse = ((a - back) ** 2)[vis].mean()
    psnr = 10 * np.log10(255.0 ** 2 / mse) if mse > 0 else 99.0
    print(f"RGB self-gate: visible-region PSNR {psnr:.1f} dB vs pre-bake original")
    if psnr < 40:
        raise SystemExit(f"VISIBLE RGB CORRUPTED in save (PSNR {psnr:.1f} < 40) — restore from git (2cd533c)")


if __name__ == "__main__":
    main()