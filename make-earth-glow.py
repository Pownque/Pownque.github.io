"""make-earth-glow.py — EDIT-5e: atmosphere that BLENDS into the photo.

Owner round-4 (2026-12-13): "There is still a horizontal cutoff near the top of
horizon. And the gradient radial gradient looks sloppy. Also, I'm not seeing any
of the dithering."

Full-column composite scan located TWO real cutoffs (bandTop junction is clean):
  A. ATMOSPHERE-EDGE DIP (the main "cutoff" + the "sloppy"): a consistent 15-32
     luma drop at limb-260..-271 in EVERY column. Root cause: the alpha-bake left
     a fuzzy partial-alpha zone at the atmosphere edge (d 560-660) whose dark
     photo (luma 20-43) composites over the dark bg as a 24-26 dip, with the glow
     (48) floating above it. FIX: an opaque ATMOSPHERE-EDGE BRIDGE (d 505-665 ->
     alpha 255, dark px lifted to ~47) that fills the dip and bridges the photo
     atmosphere to the glow; the glow then restarts monotonic at d 665.
  B. TERMINATOR CLIFF below the limb (d ~ -124, e.g. 64->11.9 over 3px): the
     photo's day->night edge. It is RADIAL, so the old VERTICAL feather missed
     it. FIX: isotropic (4-neighbour) diffusion masked to the cliff band.
  C. DITHER: +-8 alpha levels of fine angular (radial-streak) grain, fixed earlier.

Pipeline (reproducible from the repo):
  git checkout -- assets/earth-limb.webp   # pre-bake original (2cd533c)
  python make-earth-alpha.py               # space -> transparent (planet gate)
  python make-earth-glow.py                # THIS: bridge + feather + glow + grain

Run with the basalt venv python (numpy + Pillow):
  D:/AI/basalt/.venv/Scripts/python.exe make-earth-glow.py
"""
import hashlib
import sys

import numpy as np
from PIL import Image

ASSET = "D:/AI/portfolio-site/site/assets/earth-limb.webp"

# limb circle from the ridge fit (make-earth-alpha.py / DECISIONS-INBOX EDIT-4)
CX, CY, R = -15262.0, 49703.0, 50986.0

# --- A. atmosphere-edge bridge (fill the dip, connect atmosphere to glow) ---
BRIDGE_D0, BRIDGE_D1 = 505.0, 665.0   # the fuzzy atmosphere-edge band
BRIDGE_TARGET = 43.0                  # lifted luma for dark edge pixels. MEASURED: the
                                      # photo atmosphere edge (d450-500) is 43.3 luma
                                      # (alpha 250 -> renders ~43 over the ~20 bg). The
                                      # glow must CONTINUE that fade, not sit above it:
                                      # at 54 the plateau was +11 over the edge -> the
                                      # "crisp diagonal line" (vision 2026-12-13, and the
                                      # gradient scan puts it exactly on the d~475 edge).
                                      # 43 = the atmosphere edge, so halo == one falloff.
LIFT_LUMA = 90.0                      # luma of LIFT_COLOR (the blend destination)
LIFT_COLOR = np.array([52.0, 95.0, 138.0])

# --- B. terminator isotropic diffusion (radial day/night cliff) ---
TERM_D_LO, TERM_D_HI = -200.0, -60.0  # cliff band below the limb (earth side)
TERM_LUMA_HI = 172.0                  # bright limb core stays sharp (gated)
TERM_BLEND = 0.60
TERM_PASSES = 12

# --- glow: monotonic from the bridge outer edge ---
GLOW_D0 = 665.0          # glow starts here (right where the bridge ends)
# EDIT-5d (owner 2026-12-13, post-handoff): "still a somewhat hard horizontal
# cutoff near the top of the light blue horizon that doesn't go out in a radial
# manner. Focus on smoothly blending out in a radial manner."
# MEASURED root cause: the visible window (desktop: asset y 603..1726) cuts the
# glow ring at d = 665 (screen x~513) -> 1033 (center) -> 1702 (right edge).
# With FALL_E=1500 the glow ended at d=2165 -- BEYOND the window top everywhere
# -- so the glow NEVER faded radially to zero inside the visible region; it was
# cut mid-fade (alpha ~26 at center) and the CSS mask's horizontal ramp did the
# fading instead. The stump's x-variation (strong center-left, ~0 right) turned
# the mask ramp into the soft DIAGONAL tonal seam vision read in both crops.
# FIX (EDIT-5e): compress the glow's radial fade so it COMPLETES inside the visible
# window on the right half, where the planet-centered falloff (not the mask) does the
# blending. FALL_E=480 -> glow reaches ~0 at d=1145. Desktop window-top d runs ~665
# (screen x~513) -> ~1036 (center) -> 1702 (right edge), so: RIGHT half (window-top
# d > 1145, screen x>~1400) blends to zero via the glow's OWN radial falloff; at center
# the glow is cut at a faint stump (alpha ~4) the smooth mask ramps invisibly; left of
# screen x~513 the window-top sits below the glow start, so the atmosphere/bridge (mask
# -ramped) forms the band top there. The mask never does the main fading. NOTE: the asset
# top-left corner (d=1008) is inside the glow range, so the asset's very top edge carries
# a faint (alpha<=6) glow -- cropped out on desktop, only faint on portrait; acceptable.
# EDIT-6 (owner 2026-12-13, this round): four complaints, all measured:
#  (1) "transitions are really sharp" -> the bridge->glow junction stepped +4 luma
#      (42.5 -> 46.4, scanline x=1900) because A0=0.122 rendered the glow onset ABOVE
#      the bridge. FIX: A0=0.111 -> onset renders ~42.5 == bridge -> zero step.
#  (2) "weird horizontal cutoff upper-left" -> the 36% CSS mask was eating the
#      atmosphere/bridge band near the element top (x=400: bridge rendered 22-26 vs 42
#      elsewhere; atmosphere edge 26 vs 43). FIX: element 52vh->78vh moves the window
#      top up to the glow onset (d665 at x=0), and the mask compresses 36%->11% so it
#      only eases the faint glow onset at the element top instead of dimming the band.
#  (3) "dither resolution way less dense than the image" -> NOISE_CELL=4 gave ~4-8px
#      blobs vs the photo's 1-2px detail. FIX: NOISE_CELL=2 -> ~2px cells, ~1.3px on
#      screen after the 0.66x downscale = dither at image density.
#  (4) "should bloom upward toward the top right, should not stop near the bottom" ->
#      FALL_E=480 killed the glow at d1145 (screen y~855, 59% down on the right).
#      FIX: FALL_E=2000 -> the glow reaches the window top everywhere (left d665 onset,
#      center d1594 shape .55, right d1927 shape .31) and fills the whole asset sky to
#      the top-right corner (d2261). Grain cut rescaled 820/970 -> 1400/1900 to ride
#      the longer fade (grain stays in the bright inner glow, zeroes before the faint
#      outer field so the flat dark region stays smooth -- EDIT-5g lesson).
FALL_E = 2000.0          # glow reaches ~0 at d = GLOW_D0+FALL_E = 2665 (beyond the
                         # asset's far corner d2261, so the sky is fully bloomed)
A0 = 0.111               # alpha at the start. Glow is semi-transparent: over the ~21
                         # page bg it RENDERS at LIGHT_luma*A0+bg*(1-A0) = 207.8*0.111
                         # +21*0.889 = 41.7 ~= the bridge's 42.5 -> the glow CONTINUES
                         # the bridge with no step (A0=0.122 rendered ~46 = the +4 step
                         # that read as a "sharp transition", scanline + vision 12-13).
LIGHT = np.array([170.0, 215.0, 248.0])   # near horizon: the lighter blue (owner)
DEEP = np.array([62.0, 132.0, 212.0])     # far out: deep sky blue

# --- C. visible dither: isotropic 2D value noise ---
# Angular-bin streaks read as radial banding ("sloppy"); isotropic blobs read as
# clean film-grain dither. NOISE_CELL survives the ~2.56x display downscale.
GRAIN = 5.0            # grain std in the glow's alpha channel -> composite ~ +/-3.6 luma
                       # near the atmosphere (~8%). Fine cells remove the "coarse
                       # speckle" that made GRAIN 6 / 8px cells read as STATIC (vision
                       # 2026-12-13); amplitude stays above the "invisible" floor.
NOISE_CELL = 2         # source px per noise cell. EDIT-6: owner -- "the dithered
                       # effect doesn't match the density of the source image ... way
                       # less dense in its resolution than the image." 4px cells (with
                       # bilinear upsampling -> ~8px blobs) were 4-8x coarser than the
                       # photo's 1-2px detail. 2px cells -> ~1.3px on screen after the
                       # 0.66x display downscale = dither AT image density.
# Grain AMPLITUDE rides the glow's fade AND is cut before the flat dark outer glow
# (EDIT-5g). Owner 2026-12-13, judging LOW-RES previews: "a somewhat hard horizontal
# cutoff near the top of the light blue horizon that doesn't go out in a radial manner."
# Root cause (objective grain-vs-d profile + contrast-stretched vision, this session):
# grain on a FLAT DARK field reads as noise even at a small ratio, because there is no
# gradient to mask it; in the BRIGHT inner glow the strong radial gradient masks the same
# grain. The old constant-amplitude grain (uniform ~16% of the glow) therefore stayed
# clearly noisy out in the faint outer glow (d 880-1145, localstd 0.45-0.9 on luma ~21-26)
# and that noisy region's top read as the "cutoff." FIX: the grain contribution is now
# shape^2 * grain_cut * GRAIN -- shape^2 keeps dither strong in the bright inner glow
# (gradient-masked) and fades it fast with depth, and grain_cut (a gentle smoothstep)
# drives the grain to ZERO by d=GRAIN_CUT_D1, before the glow flattens into the dark
# outer field. So the dark outer glow (d>970) is genuinely SMOOTH (no noise seam), while
# the inner glow keeps visible dither. The grain's fade-out (d 820-970) lands on the
# still-bright glow (luma ~30), where a texture gradient is least visible. The opaque
# bridge (d505-665) keeps its own fade-in (genv, below) matched at the d665 boundary.
GRAIN_CUT_D0 = 1400.0   # grain starts fading here (EDIT-6: rescaled for FALL_E=2000;
                        # still bright inner glow, shape ~0.69, luma ~31)
GRAIN_CUT_D1 = 1900.0   # grain reaches ZERO here -- the dark flat outer glow (d>1900)
                        # is smooth (no noise seam), EDIT-5g lesson preserved
BRIDGE_GRAIN_SCALE = 0.72  # the opaque bridge takes RGB grain scaled to the glow's
                           # composite grain ((LIGHT_luma - bg)/255 ~ 0.72) so the dither
                           # is CONTINUOUS (matched amplitude) across the bridge/glow seam.


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def iso_diffuse(img, zone, passes, blend):
    """Isotropic 4-neighbour diffusion restricted to `zone` (edge-padded, no wrap)."""
    out = img.copy()
    Hh, Ww = zone.shape
    for _ in range(passes):
        zn = np.zeros((Hh, Ww))
        sn = np.zeros(img.shape)
        op = np.pad(out, ((1, 1), (1, 1), (0, 0)), mode="edge")
        zp = np.pad(zone, 1, mode="constant", constant_values=False)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ys, ye = 1 + max(0, -dy), 1 + max(0, -dy) + Hh - 1
            xs_, xe = 1 + max(0, -dx), 1 + max(0, -dx) + Ww - 1
            y0, y1 = (1 + dy, 1 + dy + Hh) if dy != 0 else (0, Hh + 2)
            # neighbour region of the padded arrays corresponding to shift (dy,dx)
            sy0, sy1 = 1 - dy, 1 - dy + Hh
            sx0, sx1 = 1 - dx, 1 - dx + Ww
            z_s = zp[sy0:sy1, sx0:sx1]
            i_s = op[sy0:sy1, sx0:sx1]
            zn += z_s
            sn += i_s * z_s[:, :, None]
        avg = sn / np.maximum(zn[:, :, None], 1.0)
        out = np.where(zone[:, :, None], out * (1.0 - blend) + avg * blend, out)
    return out


def main():
    src = Image.open(ASSET).convert("RGBA")
    W, H = src.size
    a = np.asarray(src)
    rgb = a[:, :, :3].astype(np.float64)
    alpha = a[:, :, 3].astype(np.float64)

    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    d = np.sqrt((xs - CX) ** 2 + (ys - CY) ** 2) - R
    theta = np.arctan2(ys - CY, xs - CX)
    luma0 = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]

    # gate snapshots
    deep = d < -250.0
    pre_deep_rgb = rgb[deep].copy(); pre_deep_a = alpha[deep].copy()
    core = luma0 > TERM_LUMA_HI
    pre_core_rgb = rgb[core].copy()
    low_d = d < BRIDGE_D0          # alpha must not change below the bridge

    # =====================================================================
    # B. TERMINATOR — isotropic diffusion on the radial day/night cliff
    # =====================================================================
    term_zone = (d >= TERM_D_LO) & (d <= TERM_D_HI) & (luma0 <= TERM_LUMA_HI) & (alpha > 0)
    print(f"terminator diffusion: {int(term_zone.sum())} px ({100.0*term_zone.sum()/(W*H):.2f}%)")
    rgb_d = iso_diffuse(rgb, term_zone, TERM_PASSES, TERM_BLEND)
    td = np.abs(rgb_d - rgb).mean(axis=2)
    print(f"  mean |delta| {td[term_zone].mean():.2f} max {td.max():.1f}")
    rgb = rgb_d

    # =====================================================================
    # A. ATMOSPHERE-EDGE BRIDGE — opaque, dark edge lifted to ~BRIDGE_TARGET
    # =====================================================================
    bridge = (d >= BRIDGE_D0) & (d <= BRIDGE_D1)
    pre_bridge_rgb = rgb.copy(); pre_bridge_a = alpha.copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        lift_f = np.clip((BRIDGE_TARGET - luma0) / (LIFT_LUMA - luma0), 0.0, 0.6)
    # only lift pixels darker than the target; never touch (or darken) brighter ones
    lift_f = np.where((luma0 < BRIDGE_TARGET) & (luma0 < LIFT_LUMA), lift_f, 0.0)
    lift_f = np.where(bridge, lift_f, 0.0)[:, :, None]
    rgb = rgb * (1.0 - lift_f) + LIFT_COLOR[None, None, :] * lift_f
    alpha[bridge] = 255.0
    bd = np.abs(rgb - pre_bridge_rgb).mean(axis=2)
    print(f"bridge: {int(bridge.sum())} px -> alpha 255, lift mean |delta| "
          f"{bd[bridge].mean():.2f} max {bd.max():.1f}")

    # =====================================================================
    # GLOW — monotonic from GLOW_D0, + C. grain riding it
    # =====================================================================
    e = d - GLOW_D0
    shape = np.clip(1.0 - smoothstep(e / FALL_E), 0.0, 1.0)
    shape[e <= 0.0] = 0.0
    space = alpha == 0.0
    zone = space & (e > 0.0) & (e <= FALL_E)
    print(f"glow zone {int(zone.sum())} px ({100.0*zone.sum()/(W*H):.1f}%)")

    t_col = np.clip(e / FALL_E, 0.0, 1.0)
    col = DEEP[None, None, :] + (LIGHT - DEEP)[None, None, :] * (1.0 - t_col)[:, :, None]

    rng = np.random.default_rng(20261213)
    gy = (H + NOISE_CELL - 1) // NOISE_CELL
    gx = (W + NOISE_CELL - 1) // NOISE_CELL
    coarse = rng.random((gy, gx))
    n_img = Image.fromarray((coarse * 255.0).astype(np.uint8), "L")
    noise2d = np.asarray(n_img.resize((W, H), Image.Resampling.BILINEAR)).astype(np.float64) / 255.0
    noise2d = (noise2d - noise2d.mean()) / (noise2d.std() + 1e-9)   # unit std
    # BRIDGE grain fade-in (EDIT-5f): 0 at the photo-atmosphere edge (d=BRIDGE_D0),
    # 1 at the glow start (d=BRIDGE_D1). Used ONLY for the opaque bridge's RGB grain,
    # so texture grows from zero (continuous with the grain-free photo) and MEETS the
    # glow's composite grain at the d665 boundary (bgrain=1*GRAIN*0.72=3.6 ~= glow's
    # (LIGHT_luma-bg)*GRAIN/255=3.66). No falling edge -- the bridge ends where the glow
    # begins, and the glow's grain takes over riding shape.
    genv = smoothstep((d - BRIDGE_D0) / (BRIDGE_D1 - BRIDGE_D0))
    # GLOW grain: the grain's contribution to alpha is shape*ggrain = shape^2 *
    # grain_cut * GRAIN * noise. shape^2 keeps the dither strong in the BRIGHT inner glow
    # (where the radial gradient masks it) and fades it fast with depth; grain_cut drives
    # it to ZERO by d=GRAIN_CUT_D1 so the dark FLAT outer glow (d>970) is smooth -- no
    # noise seam out there. (EDIT-5g.)
    grain_cut = 1.0 - smoothstep((d - GRAIN_CUT_D0) / (GRAIN_CUT_D1 - GRAIN_CUT_D0))
    ggrain = shape * grain_cut * GRAIN * noise2d

    alpha_g = np.clip(np.round(shape * (A0 * 255.0 + ggrain)), 0, 255)
    before_a = alpha.copy()
    alpha[zone] = alpha_g[zone]
    rgb[zone] = col[zone]

    # Texture continuity: the bridge is OPAQUE, the glow is semi-transparent. Give the
    # bridge RGB grain on the SAME noise, with the bridge fade-in envelope (genv) above,
    # scaled to the glow's composite grain, so the dither is continuous (matched amplitude,
    # no texture seam) from the atmosphere edge, across the bridge, into the glow -- where
    # the glow's shape-riding grain takes over. (vision 2026-12-13: a grain-free opaque
    # band between grainy neighbors read as a hard-edged artificial stripe.)
    bgrain = genv * GRAIN * BRIDGE_GRAIN_SCALE * noise2d
    bgr = np.clip(rgb + bgrain[:, :, None], 0, 255)
    rgb = np.where(bridge[:, :, None], bgr, rgb)

    # =====================================================================
    # GATES
    # =====================================================================
    deep_rgb = int((np.abs(rgb[deep] - pre_deep_rgb).sum(axis=1) > 0).sum())
    deep_a = int((alpha[deep] != pre_deep_a).sum())
    print(f"gate deep-earth (d<-250): rgb {deep_rgb}, alpha {deep_a} (must be 0)")
    if deep_rgb or deep_a:
        sys.exit("DEEP-EARTH GATE FAILED")
    core_changed = int((np.abs(rgb[core] - pre_core_rgb).sum(axis=1) > 0).sum())
    print(f"gate limb-core (luma>{TERM_LUMA_HI:.0f}): rgb changed {core_changed} (must be 0)")
    if core_changed:
        sys.exit("LIMB-CORE GATE FAILED")
    alpha_low = int(((alpha != before_a) & (d < BRIDGE_D0)).sum())
    print(f"gate alpha below bridge (d<{BRIDGE_D0:.0f}): changed {alpha_low} (must be 0)")
    if alpha_low:
        sys.exit("ALPHA-BELOW-BRIDGE GATE FAILED")
    far = (alpha == 0.0) & (d > GLOW_D0 + FALL_E)
    print(f"gate far space (d>{GLOW_D0+FALL_E:.0f}): {int(far.sum())} px still alpha 0")

    out = np.dstack([rgb.astype(np.uint8), alpha.astype(np.uint8)])
    Image.fromarray(out, "RGBA").save(ASSET, "WEBP", quality=90, method=6)
    data = open(ASSET, "rb").read()
    print(f"saved {ASSET}: {len(data)} B  sha256 {hashlib.sha256(data).hexdigest()[:16]}…")

    # =====================================================================
    # SELF-GATES
    # =====================================================================
    back = np.asarray(Image.open(ASSET).convert("RGBA"))
    ba = back[:, :, 3].astype(np.float64)
    bl = 0.2126*back[:, :, 0] + 0.7152*back[:, :, 1] + 0.0722*back[:, :, 2]
    # bridge present and opaque at the old dip location
    dip = (d >= BRIDGE_D0) & (d <= BRIDGE_D1)
    # KEY INVARIANT: the bridge (and glow) must CONTINUE the photo atmosphere's
    # edge fade, not step off it. Measure the atmosphere edge (d450-500) and
    # require the bridge to sit within a few luma of it -- a bridge brighter than
    # the edge is the "crisp diagonal line" (vision 2026-12-13).
    edge = (d >= 450.0) & (d <= 500.0) & (ba >= 200)
    edge_luma = bl[edge].mean() if edge.sum() else 0.0
    bridge_luma = bl[dip].mean()
    print(f"self-gate: atmosphere-edge luma {edge_luma:.1f}, "
          f"bridge mean alpha {ba[dip].mean():.1f} (want ~255), "
          f"mean luma {bridge_luma:.1f} (want within ~6 of edge)")
    if ba[dip].mean() < 200:
        sys.exit("SELF-GATE FAILED — bridge not opaque")
    if abs(bridge_luma - edge_luma) > 6.0:
        sys.exit(f"SELF-GATE FAILED — bridge {bridge_luma:.1f} does not continue "
                 f"atmosphere edge {edge_luma:.1f} (would band)")
    # glow monotonic from GLOW_D0
    g0 = zone & (e >= 0) & (e <= 120)
    g1 = zone & (e >= FALL_E*0.5) & (e <= FALL_E*0.6)
    a0m = ba[g0].mean() if g0.sum() else 0
    a1m = ba[g1].mean() if g1.sum() else 0
    print(f"self-gate: glow near {a0m:.1f} vs mid {a1m:.1f} (must be near>mid, monotonic)")
    if a1m >= a0m:
        sys.exit("SELF-GATE FAILED — glow not monotonic")
    if g0.sum():
        gs = ba[g0].std()
        print(f"self-gate: grain std at glow start {gs:.2f} (expect >= ~3)")
        if gs < 3:
            sys.exit("SELF-GATE FAILED — grain not visible")
    night = (d < -400) & (alpha >= 8)
    nl = bl[night].mean() if night.sum() else 0
    print(f"self-gate: night-side mean luma {nl:.2f} (expect < ~12)")
    if nl > 12:
        sys.exit("SELF-GATE FAILED — night side not dark")
    print("DONE")


if __name__ == "__main__":
    main()